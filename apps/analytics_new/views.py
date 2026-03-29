"""
Views for the new focused analytics app
"""

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Sum, Count, Q
from django.shortcuts import render, get_object_or_404, redirect
from django.utils import timezone
from django.views.decorators.http import require_http_methods

from .models import (
    GeneratedReport,
    ReportConfiguration,
    PopulationTrend,
)
from apps.common.permissions import permission_required
from .utils.docx_template_handler import DocxTemplateHandler
from django.http import HttpResponse, JsonResponse
from apps.locations.models import Census, CensusObservation, Site
from apps.fauna.models import Species
from datetime import datetime


@login_required
@permission_required('can_access_analytics')
def dashboard_view(request):
    """Main analytics dashboard reading directly from operational data"""
    
    try:
        # Get summary statistics from census observations
        from django.db.models import Sum, Count, Q
        from apps.locations.models import CensusObservation, Census, Site

        # Total birds from all census observations
        total_birds = CensusObservation.objects.aggregate(total=Sum('count'))['total'] or 0

        # Count active sites and species
        total_sites = Site.objects.filter(is_archived=False).count()

        # ✅ FIX: Count species with observations - handle both FK and name
        species_with_fk = CensusObservation.objects.exclude(species__isnull=True).values('species').distinct().count()
        species_without_fk = CensusObservation.objects.filter(species__isnull=True).values('species_name').distinct().count()
        species_with_observations = species_with_fk + species_without_fk

        # Recent census records (last 10 records)
        recent_census = Census.objects.select_related('lead_observer', 'month__year__site').order_by('-census_date')[:10]

        # Species breakdown - get top species by count
        from apps.fauna.models import Species

        # ✅ FIX: Get top species from BOTH FK and name fields
        # Get top species with FK
        top_species_fk = CensusObservation.objects.exclude(species__isnull=True).values(
            'species__name', 'species__scientific_name', 'species__iucn_status'
        ).annotate(
            total_count=Sum('count')
        ).order_by('-total_count')[:15]
        
        # Get top species without FK (by name)
        top_species_name = CensusObservation.objects.filter(species__isnull=True).values(
            'species_name'
        ).annotate(
            total_count=Sum('count')
        ).order_by('-total_count')[:15]
        
        # Combine and merge results
        species_counts_dict = {}
        for item in top_species_fk:
            name = item['species__name']
            if name and name not in species_counts_dict:
                species_counts_dict[name] = {
                    'name': name,
                    'scientific_name': item.get('species__scientific_name', ''),
                    'count': 0,
                    'iucn_status': item.get('species__iucn_status', 'LC')
                }
            if name:
                species_counts_dict[name]['count'] += item['total_count']
        
        for item in top_species_name:
            name = item['species_name']
            if name and name not in species_counts_dict:
                species_counts_dict[name] = {
                    'name': name,
                    'scientific_name': '',
                    'count': 0,
                    'iucn_status': 'LC'
                }
            if name:
                species_counts_dict[name]['count'] += item['total_count']
        
        # Sort by count and take top 10
        top_species_data = sorted(
            species_counts_dict.values(),
            key=lambda x: x['count'],
            reverse=True
        )[:10]

        # ✅ FIX: Convert merged data structure to display format
        species_data = []
        for species_data_item in top_species_data:
            species_data.append({
                'name': species_data_item.get('name', 'Unknown Species'),
                'scientific_name': species_data_item.get('scientific_name', '-'),
                'count': species_data_item.get('count', 0),
                'iucn_status': species_data_item.get('iucn_status', 'LC'),
            })

        # ✅ FIX: Get top sites by bird count - count species by both FK and name
        site_counts = CensusObservation.objects.values('census__month__year__site').annotate(
            total_birds=Sum('count')
        ).order_by('-total_birds')[:5]
        
        # Calculate species count per site (handling NULL FK)
        for site_count in site_counts:
            site_id = site_count['census__month__year__site']
            if site_id:
                site_obs = CensusObservation.objects.filter(census__month__year__site_id=site_id)
                species_with_fk = site_obs.exclude(species__isnull=True).values('species').distinct().count()
                species_without_fk = site_obs.filter(species__isnull=True).values('species_name').distinct().count()
                site_count['species_count'] = species_with_fk + species_without_fk
            else:
                site_count['species_count'] = 0

        # Optimize query: fetch all sites in one query to avoid N+1 problem
        site_ids = [sc['census__month__year__site'] for sc in site_counts if sc['census__month__year__site']]
        # Bug fix: Empty list in id__in returns all objects, so check for empty list first
        if site_ids:
            sites_dict = {site.id: site for site in Site.objects.filter(id__in=site_ids)}
        else:
            sites_dict = {}  # Return empty dict when no sites exist

        top_sites = []
        for site_count in site_counts:
            site_id = site_count['census__month__year__site']
            if site_id and site_id in sites_dict:
                top_sites.append({
                    'site': sites_dict[site_id],
                    'total_birds': site_count['total_birds'],
                    'species_count': site_count['species_count'],
                })

        context = {
            'total_birds': total_birds,
            'total_sites': total_sites,
            'total_species': species_with_observations,
            'recent_census': recent_census,
            'species_data': species_data,
            'top_sites': top_sites,
            'page_title': 'Analytics Dashboard',
        }

        return render(request, 'analytics_new/dashboard.html', context)
    
    except Exception as e:
        import traceback
        error_details = traceback.format_exc()
        print(f"Dashboard Error: {error_details}")
        messages.error(request, f"Error loading dashboard: {str(e)}")
        # Return empty context to prevent template errors
        return render(request, 'analytics_new/dashboard.html', {
            'total_birds': 0,
            'total_sites': 0,
            'total_species': 0,
            'recent_census': [],
            'species_data': [],
            'top_sites': [],
            'page_title': 'Analytics Dashboard',
        })


@login_required
@permission_required('can_access_analytics')
def species_analytics_view(request):
    """Species-specific analytics with filtering support"""

    from apps.fauna.models import Species, BirdFamily
    from apps.locations.models import CensusObservation, Site
    from django.db.models import Sum, Count, Avg, Max, Q
    from django.utils import timezone
    from datetime import datetime

    # Parse filter parameters
    start_date = request.GET.get('start_date')
    end_date = request.GET.get('end_date')
    site_id = request.GET.get('site')
    species_id = request.GET.get('species')
    family_id = request.GET.get('family')

    # Build base observations query with filters
    observations_base = CensusObservation.objects.select_related(
        'species', 'census', 'census__month', 'census__month__year', 'census__month__year__site'
    ).filter(is_archived=False)

    # Apply date filters
    if start_date:
        try:
            start_dt = datetime.strptime(start_date, '%Y-%m-%d').date()
            observations_base = observations_base.filter(census__census_date__gte=start_dt)
        except ValueError:
            pass

    if end_date:
        try:
            end_dt = datetime.strptime(end_date, '%Y-%m-%d').date()
            observations_base = observations_base.filter(census__census_date__lte=end_dt)
        except ValueError:
            pass

    # Apply site filter
    if site_id:
        observations_base = observations_base.filter(census__month__year__site_id=site_id)

    # Apply species filter
    if species_id:
        observations_base = observations_base.filter(
            Q(species_id=species_id) | Q(species_name__iexact=Species.objects.get(id=species_id).name)
        )

    # Apply family filter
    if family_id:
        family = BirdFamily.objects.get(id=family_id)
        family_species = Species.objects.filter(family=family)
        observations_base = observations_base.filter(
            Q(species__in=family_species) | Q(species_name__in=[s.name for s in family_species])
        )

    # Get all unique species from filtered observations
    species_ids = observations_base.exclude(species__isnull=True).values_list('species', flat=True).distinct()
    species_names = observations_base.filter(species__isnull=True).values_list('species_name', flat=True).distinct()

    # Build species queryset (distinct must be applied before any slice)
    if not any([start_date, end_date, site_id, species_id, family_id]):
        # No filters: show all species, limited for performance
        species_qs = Species.objects.all().distinct()[:100]
    else:
        species_qs = Species.objects.filter(id__in=species_ids)
        if species_names:
            species_qs = species_qs | Species.objects.filter(name__in=species_names)
        species_qs = species_qs.distinct()

    # Calculate statistics for each species
    species_stats = []
    total_birds_filtered = 0
    total_species_count = 0

    for species in species_qs:
        # Get observations for this species
        species_obs = observations_base.filter(
            Q(species=species) | Q(species_name__iexact=species.name)
        )

        if not species_obs.exists():
            continue

        # Calculate statistics
        total_count = species_obs.aggregate(total=Sum('count'))['total'] or 0
        sites_present = species_obs.values('census__month__year__site').distinct().count()
        avg_count = species_obs.aggregate(avg=Avg('count'))['avg'] or 0
        last_seen = species_obs.aggregate(last=Max('census__census_date'))['last']

        total_birds_filtered += total_count
        total_species_count += 1

        species_stats.append({
            'display_name': species.name,
            'scientific_name': species.scientific_name,
            'family_name': species.family.name if species.family else 'Unknown',
            'iucn_status': species.iucn_status if hasattr(species, 'iucn_status') else 'LC',
            'total_count': total_count,
            'sites_present': sites_present,
            'average_count': round(avg_count, 1),
            'last_seen': last_seen,
        })

    # Sort by total count descending
    species_stats.sort(key=lambda x: x['total_count'], reverse=True)

    # Prepare filter choices
    site_choices = Site.objects.filter(is_archived=False).order_by('name')
    species_choices = Species.objects.filter(is_archived=False).order_by('name')  # All active species
    family_choices = BirdFamily.objects.all().order_by('name')

    context = {
        'species_stats': species_stats,
        'filters': {
            'start_date': start_date or '',
            'end_date': end_date or '',
            'site': site_id or '',
            'species': species_id or '',
            'family': family_id or '',
        },
        'site_choices': site_choices,
        'species_choices': species_choices,
        'family_choices': family_choices,
        'summary': {
            'total_birds': total_birds_filtered,
            'total_species': total_species_count,
        },
        'page_title': 'Species Analytics',
    }

    return render(request, 'analytics_new/species_analytics.html', context)


@login_required
@permission_required('can_access_analytics')
def site_analytics_view(request):
    """Site-specific analytics reading from operational data"""

    from apps.locations.models import Site, Census, CensusObservation
    from django.db.models import Sum, Count

    # Get active sites with census data
    sites = Site.objects.filter(is_archived=False)

    # Add analytics data for each site
    sites_with_data = []
    for site in sites:
        # Get census records for this site
        census_records = Census.objects.filter(month__year__site=site)

        if census_records.exists():
            # Get all observations for this site
            observations = CensusObservation.objects.filter(census__month__year__site=site)

            # Calculate statistics
            total_birds = observations.aggregate(total=Sum('count'))['total'] or 0
            # ✅ FIX: Count species diversity by both FK and name
            species_with_fk = observations.exclude(species__isnull=True).values('species').distinct().count()
            species_without_fk = observations.filter(species__isnull=True).values('species_name').distinct().count()
            species_diversity = species_with_fk + species_without_fk
            total_census = census_records.count()

            # Get most recent census
            recent_census = census_records.order_by('-census_date').first()

            # Get species composition
            species_data = {}
            for obs in observations:
                species_name = obs.species.name if obs.species else obs.species_name
                species_data[species_name] = species_data.get(species_name, 0) + obs.count

            dominant_species = max(species_data.items(), key=lambda x: x[1])[0] if species_data else "None"

            sites_with_data.append({
                'site': {
                    'site_code': site.name,  # Use site name as code for display
                    'site_name': site.name,
                    'total_birds_recorded': total_birds,
                    'species_diversity': species_diversity,
                    'habitat_type': site.site_type,
                    'area_hectares': None,  # Field not available in current model
                    'target_species_present': list(species_data.keys()) if species_data else [],
                },
                'recent_census': [{
                    'census_date': recent_census.census_date,
                    'total_birds': total_birds,
                    'is_verified': True,  # Mark as verified since it's operational data
                }] if recent_census else [],
            })

    # Sort by total birds descending
    sites_with_data.sort(key=lambda x: x['site']['total_birds_recorded'], reverse=True)

    context = {
        'sites_with_data': sites_with_data,
        'page_title': 'Site Analytics',
    }

    return render(request, 'analytics_new/site_analytics.html', context)


@login_required
@permission_required('can_access_analytics')
def census_records_view(request):
    """View census observations with analytics"""

    from apps.locations.models import Census, CensusObservation, Site

    # Filter options
    site_filter = request.GET.get('site')
    date_from = request.GET.get('date_from')
    date_to = request.GET.get('date_to')
    species_filter = request.GET.get('species')

    # Base query for census records
    records = Census.objects.select_related('lead_observer', 'month__year__site')

    if site_filter:
        records = records.filter(month__year__site_id=site_filter)

    if date_from:
        records = records.filter(census_date__gte=date_from)

    if date_to:
        records = records.filter(census_date__lte=date_to)

    # If no date filters provided, show all records by default
    # (removed 60-day filter to show all data)

    # ✅ FIX: Apply species filter if provided - handle both FK and name
    if species_filter:
        # Filter census records that have observations of the specified species
        # Use Q objects to match both FK and name fields
        from django.db.models import Q
        records = records.filter(
            Q(observations__species__name__icontains=species_filter) |
            Q(observations__species_name__icontains=species_filter)
        ).distinct()

    records = records.order_by('-census_date')

    # Optimize query: prefetch observations for all censuses in one query
    records = records.prefetch_related('observations__species')
    
    # Enhance records with analytics data
    enhanced_records = []
    for census in records:
        # Use prefetched observations (convert to list to ensure prefetch cache is used)
        observations_list = list(census.observations.all())

        # Calculate analytics from prefetched data in Python (not database queries)
        total_birds = sum(obs.count for obs in observations_list)
        
        # Calculate species richness from prefetched data
        species_ids = set()
        species_breakdown = {}
        for obs in observations_list:
            species_name = obs.species.name if obs.species else obs.species_name
            species_breakdown[species_name] = species_breakdown.get(species_name, 0) + obs.count
            # Track distinct species
            if obs.species:
                species_ids.add(obs.species.id)
            elif obs.species_name:
                # Fallback: use species_name as identifier if species FK is None
                species_ids.add(obs.species_name)
        
        species_richness = len(species_ids)

        dominant_species = max(species_breakdown.items(), key=lambda x: x[1])[0] if species_breakdown else "None"

        enhanced_records.append({
            'census': census,
            'total_birds': total_birds,
            'species_richness': species_richness,
            'dominant_species': dominant_species,
            'species_breakdown': species_breakdown,
            'verification_status': 'VERIFIED',  # For now, mark all as verified since they're operational data
        })

    # Get available sites for filter
    sites = Site.objects.filter(is_archived=False)
    
    # Get species for filter dropdown
    from apps.fauna.models import Species
    species_list = Species.objects.filter(is_archived=False).order_by('name')

    context = {
        'records': enhanced_records,
        'sites': sites,
        'species_list': species_list,
        'page_title': 'Census Records',
    }

    return render(request, 'analytics_new/census_records.html', context)


@login_required
@permission_required('can_generate_reports')
def report_generator_view(request):
    """Report generation interface"""

    from apps.fauna.models import Species
    from apps.locations.models import Site
    from django.utils import timezone
    from datetime import timedelta

    configurations = ReportConfiguration.objects.filter(is_active=True).order_by('name')
    sites = Site.objects.filter(is_archived=False).order_by('name')
    species_list = Species.objects.filter(is_archived=False).order_by('name')

    # Default date range (last year)
    default_start_date = timezone.now().date() - timedelta(days=365)
    default_end_date = timezone.now().date()

    if request.method == 'POST':
        config_id = request.POST.get('configuration')
        if config_id:
            config = get_object_or_404(ReportConfiguration, id=config_id, is_active=True)

            # Check if this is a DOCX report (Asian Waterfowl Census)
            if config.report_type == 'ASIAN_WATERFOWL_CENSUS':
                return redirect('analytics_new:docx_template_mapper')

            # Get user-selected parameters (override config if provided)
            from datetime import datetime
            date_range_start = request.POST.get('date_range_start')
            date_range_end = request.POST.get('date_range_end')
            include_species = request.POST.getlist('include_species')
            include_sites = request.POST.getlist('include_sites')

            # Convert string dates to date objects
            if date_range_start:
                try:
                    config.date_range_start = datetime.strptime(date_range_start, '%Y-%m-%d').date()
                except (ValueError, TypeError):
                    config.date_range_start = None
            if date_range_end:
                try:
                    config.date_range_end = datetime.strptime(date_range_end, '%Y-%m-%d').date()
                except (ValueError, TypeError):
                    config.date_range_end = None
            if include_species:
                config.include_species = include_species
            if include_sites:
                config.include_sites = include_sites

            # Generate comprehensive report
            report_data = generate_comprehensive_report(config, request.user)

            # Create the report record
            # Extract species and sites included in the report
            species_included = []
            if 'species_data' in report_data:
                species_included = [species['name'] for species in report_data['species_data']]

            sites_included = []
            if 'sites_data' in report_data:
                sites_included = [site['name'] for site in report_data['sites_data']]

            report = GeneratedReport.objects.create(
                configuration=config,
                title=f"{config.name} - {timezone.now().strftime('%Y-%m-%d')}",
                generated_by=request.user,
                output_format=config.output_format,
                status="COMPLETED",
                species_included=species_included,
                sites_included=sites_included,
                total_records=report_data.get('total_records', 0),
                date_range=report_data.get('date_range', ''),
            )

            # Generate HTML report content
            html_content = generate_html_report(report_data, config)

            # Save the report file (in a real implementation, you'd save to a file)
            # For now, we'll store a summary in the database
            report.file_path = f"reports/report_{report.id}.html"
            report.file_size_bytes = len(html_content.encode('utf-8'))

            # In a real implementation, you'd save the HTML to a file:
            # report_path = os.path.join(settings.MEDIA_ROOT, 'reports', f'report_{report.id}.html')
            # os.makedirs(os.path.dirname(report_path), exist_ok=True)
            # with open(report_path, 'w', encoding='utf-8') as f:
            #     f.write(html_content)

            report.save()

            messages.success(request, f"Report '{config.name}' generated successfully!")
            return redirect('analytics_new:report_detail', report_id=report.id)

    context = {
        'configurations': configurations,
        'sites': sites,
        'species_list': species_list,
        'default_start_date': default_start_date,
        'default_end_date': default_end_date,
        'page_title': 'Report Generator',
    }

    return render(request, 'analytics_new/report_generator.html', context)


def generate_comprehensive_report(config, user):
    """Generate focused report data - each report type shows only relevant information"""
    from apps.fauna.models import Species
    from apps.locations.models import Site, Census, CensusObservation
    from django.db.models import Sum, Count, Avg, Max, Min, Q
    from django.db.models.functions import ExtractYear, ExtractMonth
    from django.utils import timezone
    from collections import defaultdict
    from datetime import timedelta

    report_data = {
        'generated_by': user,
        'generated_at': timezone.now(),
        'configuration': config,
    }

    # Get date range from configuration or default to all available data
    # If no date range specified, use a wide range to get all data
    if config.date_range_start and config.date_range_end:
        start_date = config.date_range_start
        end_date = config.date_range_end
    else:
        # Default to last year if no range specified, or use all data
        start_date = config.date_range_start or (timezone.now().date() - timezone.timedelta(days=365))
        end_date = config.date_range_end or timezone.now().date()
    
    report_data['date_range'] = f"{start_date} to {end_date}"
    report_data['start_date'] = start_date
    report_data['end_date'] = end_date

    # Filter species and sites if specified in config
    species_filter = config.include_species if config.include_species else None
    sites_filter = config.include_sites if config.include_sites else None

    # ========== SPECIES SUMMARY REPORT ==========
    # Focus: Species information only - names, counts, presence, basic stats
    if config.report_type == "SPECIES_SUMMARY":
        species_data = []
        if species_filter:
            target_species = Species.objects.filter(name__in=species_filter, is_archived=False)
        else:
            target_species = Species.objects.filter(is_archived=False)

        for species in target_species:
            # ✅ FIX: Query by BOTH FK and species_name to include all observations
            # This handles cases where FK might be NULL (old data or edge cases)
            observations = CensusObservation.objects.filter(
                Q(species=species) | Q(species_name__iexact=species.name),
                census__census_date__gte=start_date,
                census__census_date__lte=end_date,
                is_archived=False
            )

            if observations.exists():
                total_count = observations.aggregate(total=Sum('count'))['total'] or 0
                observation_count = observations.count()
                avg_count = observations.aggregate(avg=Avg('count'))['avg'] or 0
                max_count = observations.aggregate(max=Max('count'))['max'] or 0
                sites_with_presence = observations.values('census__month__year__site').distinct().count()
                site_list = list(observations.values_list('census__month__year__site__name', flat=True).distinct())

                species_data.append({
                    'name': species.name,
                    'scientific_name': species.scientific_name,
                    'iucn_status': species.iucn_status,
                    'family': species.family.display_name if species.family else 'Unknown',
                    'total_count': total_count,
                    'observation_count': observation_count,
                    'avg_count': round(avg_count, 2),
                    'max_count': max_count,
                    'sites_with_presence': sites_with_presence,
                    'site_list': site_list,
                })

        report_data['species_data'] = sorted(species_data, key=lambda x: x['total_count'], reverse=True)
        report_data['species_count'] = len(species_data)
        if species_data:
            report_data['total_all_species'] = sum(s['total_count'] for s in species_data)

    # ========== SITE COMPARISON REPORT ==========
    # Focus: Site comparison only - site names, bird counts, species diversity, comparisons
    elif config.report_type == "SITE_COMPARISON":
        sites_data = []
        if sites_filter:
            sites = Site.objects.filter(name__in=sites_filter, is_archived=False)
        else:
            sites = Site.objects.filter(is_archived=False)

        for site in sites:
            observations = CensusObservation.objects.filter(
                census__month__year__site=site,
                census__census_date__gte=start_date,
                census__census_date__lte=end_date,
                is_archived=False
            )

            if observations.exists():
                total_birds = observations.aggregate(total=Sum('count'))['total'] or 0
                
                # ✅ FIX: Count distinct species by species_name (always populated)
                # This ensures we count all species, even when FK is NULL
                species_with_fk = observations.exclude(species__isnull=True).values('species').distinct().count()
                species_without_fk = observations.filter(species__isnull=True).values('species_name').distinct().count()
                species_diversity = species_with_fk + species_without_fk
                
                census_count = Census.objects.filter(
                    month__year__site=site,
                    census_date__gte=start_date,
                    census_date__lte=end_date
                ).count()
                avg_birds_per_census = total_birds / census_count if census_count > 0 else 0
                
                # ✅ FIX: Get top species from BOTH FK and name fields
                # Combine results from both queries
                top_species_fk = observations.exclude(species__isnull=True).values(
                    'species__name', 'species__scientific_name'
                ).annotate(
                    species_count=Sum('count')
                ).order_by('-species_count')[:10]
                
                top_species_name = observations.filter(species__isnull=True).values(
                    'species_name'
                ).annotate(
                    species_count=Sum('count')
                ).order_by('-species_count')[:10]
                
                # Combine and merge results
                species_counts_dict = {}
                for item in top_species_fk:
                    name = item['species__name']
                    if name not in species_counts_dict:
                        species_counts_dict[name] = {
                            'species__name': name,
                            'species__scientific_name': item.get('species__scientific_name', ''),
                            'species_count': 0
                        }
                    species_counts_dict[name]['species_count'] += item['species_count']
                
                for item in top_species_name:
                    name = item['species_name']
                    if name not in species_counts_dict:
                        species_counts_dict[name] = {
                            'species__name': name,
                            'species__scientific_name': '',
                            'species_count': 0
                        }
                    species_counts_dict[name]['species_count'] += item['species_count']
                
                # Sort by count and take top 5
                top_species = sorted(
                    species_counts_dict.values(),
                    key=lambda x: x['species_count'],
                    reverse=True
                )[:5]

                sites_data.append({
                    'name': site.name,
                    'site_type': site.site_type,
                    'total_birds': total_birds,
                    'species_diversity': species_diversity,
                    'census_count': census_count,
                    'avg_birds_per_census': round(avg_birds_per_census, 2),
                    'top_species': list(top_species),
                })

        report_data['sites_data'] = sorted(sites_data, key=lambda x: x['total_birds'], reverse=True)
        report_data['sites_count'] = len(sites_data)
        if sites_data:
            report_data['total_all_sites'] = sum(s['total_birds'] for s in sites_data)
            report_data['avg_birds_per_site'] = report_data['total_all_sites'] / len(sites_data)
            report_data['max_species_diversity'] = max(s['species_diversity'] for s in sites_data)

    # ========== POPULATION TRENDS REPORT ==========
    # Focus: Trend analysis only - year-over-year changes, trend directions, statistical trends
    elif config.report_type == "POPULATION_TRENDS":
        trends_data = []
        
        # ✅ FIX: Find species with data by BOTH FK and name matching
        # First, get species with FK set in observations
        species_with_fk = Species.objects.filter(
            census_observations__census__census_date__gte=start_date,
            census_observations__census__census_date__lte=end_date,
            is_archived=False
        ).distinct()
        
        # Also find species names from observations without FK
        species_names_without_fk = CensusObservation.objects.filter(
            species__isnull=True,
            census__census_date__gte=start_date,
            census__census_date__lte=end_date,
            is_archived=False
        ).values_list('species_name', flat=True).distinct()
        
        # Combine: use species with FK, and try to match names to Species objects
        species_with_data = list(species_with_fk)
        if species_filter:
            species_with_data = [s for s in species_with_data if s.name in species_filter]
        
        # Add species found by name matching (if they exist in Species table)
        for name in species_names_without_fk:
            if species_filter and name not in species_filter:
                continue
            try:
                species = Species.objects.get(name__iexact=name, is_archived=False)
                if species not in species_with_data:
                    species_with_data.append(species)
            except Species.DoesNotExist:
                # Species name not in Species table - skip for now
                # Could add to trends_data directly with just name
                pass
        
        for species in species_with_data:
            # ✅ FIX: Query by BOTH FK and species_name
            observations = CensusObservation.objects.filter(
                Q(species=species) | Q(species_name__iexact=species.name),
                census__census_date__gte=start_date,
                census__census_date__lte=end_date,
                is_archived=False
            )
            
            if observations.exists():
                yearly_trends = observations.annotate(
                    year=ExtractYear('census__census_date')
                ).values('year').annotate(
                    total_count=Sum('count'),
                    avg_count=Avg('count'),
                    max_count=Max('count'),
                    min_count=Min('count'),
                    observation_count=Count('id')
                ).order_by('year')
                
                yearly_list = list(yearly_trends)
                trend_direction = "STABLE"
                trend_percentage = 0
                if len(yearly_list) >= 2:
                    first_year = yearly_list[0]['total_count']
                    last_year = yearly_list[-1]['total_count']
                    if first_year > 0:
                        trend_percentage = ((last_year - first_year) / first_year) * 100
                    if last_year > first_year * 1.1:
                        trend_direction = "INCREASING"
                    elif last_year < first_year * 0.9:
                        trend_direction = "DECREASING"
                
                trends_data.append({
                    'species_name': species.name,
                    'scientific_name': species.scientific_name,
                    'trend_direction': trend_direction,
                    'trend_percentage': round(trend_percentage, 2),
                    'yearly_trends': list(yearly_trends),
                })
        
        report_data['trends_data'] = sorted(trends_data, key=lambda x: abs(x.get('trend_percentage', 0)), reverse=True)
        report_data['trends_count'] = len(trends_data)

    # ========== CONSERVATION STATUS REPORT ==========
    # Focus: Conservation information only - IUCN status, threatened species, conservation priorities
    elif config.report_type == "CONSERVATION_STATUS":
        status_groups = defaultdict(list)
        
        # ✅ FIX: Find species with data by BOTH FK and name matching
        species_with_fk = Species.objects.filter(
            census_observations__census__census_date__gte=start_date,
            census_observations__census__census_date__lte=end_date,
            is_archived=False
        ).distinct()
        
        # Also find species names from observations without FK
        species_names_without_fk = CensusObservation.objects.filter(
            species__isnull=True,
            census__census_date__gte=start_date,
            census__census_date__lte=end_date,
            is_archived=False
        ).values_list('species_name', flat=True).distinct()
        
        # Combine species
        species_with_data = list(species_with_fk)
        if species_filter:
            species_with_data = [s for s in species_with_data if s.name in species_filter]
        
        # Add species found by name matching
        for name in species_names_without_fk:
            if species_filter and name not in species_filter:
                continue
            try:
                species = Species.objects.get(name__iexact=name, is_archived=False)
                if species not in species_with_data:
                    species_with_data.append(species)
            except Species.DoesNotExist:
                pass
        
        for species in species_with_data:
            # ✅ FIX: Query by BOTH FK and species_name
            observations = CensusObservation.objects.filter(
                Q(species=species) | Q(species_name__iexact=species.name),
                census__census_date__gte=start_date,
                census__census_date__lte=end_date,
                is_archived=False
            )
            
            if observations.exists():
                total_count = observations.aggregate(total=Sum('count'))['total'] or 0
                sites_count = observations.values('census__month__year__site').distinct().count()
                
                status_groups[species.iucn_status].append({
                    'name': species.name,
                    'scientific_name': species.scientific_name,
                    'total_count': total_count,
                    'sites_count': sites_count,
                })
        
        status_priority = ['CR', 'EN', 'VU', 'NT', 'LC']
        conservation_data = []
        for status in status_priority:
            if status in status_groups:
                species_list = sorted(status_groups[status], key=lambda x: x['total_count'], reverse=True)
                total_for_status = sum(s['total_count'] for s in species_list)
                # Get status display name from choices
                choices_dict: dict[str, str] = dict(Species.IUCNStatus.choices)  # type: ignore
                conservation_data.append({
                    'status': status,
                    'status_display': choices_dict.get(status, status),  # type: ignore
                    'species_count': len(species_list),
                    'total_count': total_for_status,
                    'species_list': species_list,
                })
        
        report_data['conservation_data'] = conservation_data
        report_data['total_status_groups'] = len(conservation_data)  # Count of status categories
        if conservation_data:
            report_data['total_threatened_species'] = sum(
                g['species_count'] for g in conservation_data 
                if g['status'] in ['CR', 'EN', 'VU']
            )
            report_data['total_threatened_count'] = sum(
                g['total_count'] for g in conservation_data 
                if g['status'] in ['CR', 'EN', 'VU']
            )

    # ========== MONTHLY SUMMARY REPORT ==========
    # Focus: Monthly data only - month-by-month breakdowns, monthly statistics
    elif config.report_type == "MONTHLY_SUMMARY":
        monthly_summaries = []
        census_records = Census.objects.filter(
            census_date__gte=start_date,
            census_date__lte=end_date,
            is_archived=False
        )

        if sites_filter:
            census_records = census_records.filter(month__year__site__name__in=sites_filter)
        
        monthly_data = census_records.annotate(
            year=ExtractYear('census_date'),
            month_num=ExtractMonth('census_date')
        ).values('year', 'month_num').annotate(
            census_count=Count('id')
        ).order_by('year', 'month_num')
        
        for month_info in monthly_data:
            year = month_info['year']
            month = month_info['month_num']
            month_censuses = census_records.filter(
                census_date__year=year,
                census_date__month=month
            )
            
            observations = CensusObservation.objects.filter(
                census__in=month_censuses,
                is_archived=False
            )
            total_birds = observations.aggregate(total=Sum('count'))['total'] or 0
            # ✅ FIX: Count species by both FK and name
            species_with_fk = observations.exclude(species__isnull=True).values('species').distinct().count()
            species_without_fk = observations.filter(species__isnull=True).values('species_name').distinct().count()
            species_count = species_with_fk + species_without_fk
            avg_birds_per_census = total_birds / month_info['census_count'] if month_info['census_count'] > 0 else 0
            
            monthly_summaries.append({
                'year': year,
                'month': month,
                'month_name': datetime(year, month, 1).strftime('%B %Y'),
                'census_count': month_info['census_count'],
                'total_birds': total_birds,
                'species_count': species_count,
                'avg_birds_per_census': round(avg_birds_per_census, 2),
            })
        
        report_data['monthly_summaries'] = monthly_summaries
        report_data['total_months'] = len(monthly_summaries)
        if monthly_summaries:
            report_data['total_all_birds'] = sum(m['total_birds'] for m in monthly_summaries)
            report_data['peak_month'] = max(monthly_summaries, key=lambda x: x['total_birds'])
            report_data['avg_birds_per_month'] = report_data['total_all_birds'] / len(monthly_summaries)

    # ========== ANNUAL REVIEW REPORT ==========
    # Focus: Annual data only - year summary, annual comparisons, year highlights
    elif config.report_type == "ANNUAL_REVIEW":
        if start_date.year == end_date.year:
            report_year = start_date.year
        else:
            report_year = end_date.year
        
        yearly_observations = CensusObservation.objects.filter(
            census__census_date__year=report_year,
            is_archived=False
        )
        
        if sites_filter:
            yearly_observations = yearly_observations.filter(
                census__month__year__site__name__in=sites_filter
            )
        
        total_birds = yearly_observations.aggregate(total=Sum('count'))['total'] or 0
        
        # Count distinct species - handle both species FK and species_name fallback
        species_with_fk = yearly_observations.exclude(species__isnull=True).values('species').distinct().count()
        species_without_fk = yearly_observations.filter(species__isnull=True).values('species_name').distinct().count()
        total_species = species_with_fk + species_without_fk
        
        total_census = Census.objects.filter(
            census_date__year=report_year,
            is_archived=False
        ).count()
        
        # Get top species - handle both species FK and species_name
        # First, get species with FK
        top_species_with_fk = yearly_observations.exclude(species__isnull=True).values(
            'species__name', 'species__scientific_name'
        ).annotate(
            total_count=Sum('count')
        )
        
        # Then, get species without FK (using species_name)
        top_species_without_fk = yearly_observations.filter(species__isnull=True).values(
            'species_name'
        ).annotate(
            total_count=Sum('count')
        )
        
        # Combine and get top 10
        all_species = []
        for item in top_species_with_fk:
            all_species.append({
                'species__name': item.get('species__name'),
                'species__scientific_name': item.get('species__scientific_name'),
                'total_count': item.get('total_count', 0)
            })
        for item in top_species_without_fk:
            all_species.append({
                'species__name': item.get('species_name'),
                'species__scientific_name': None,
                'total_count': item.get('total_count', 0)
            })
        
        # Sort by total_count and get top 10
        top_species = sorted(all_species, key=lambda x: x['total_count'], reverse=True)[:10]
        
        # Monthly breakdown - handle both species FK and species_name
        monthly_data = []
        for month_num in range(1, 13):
            month_obs = yearly_observations.filter(census__census_date__month=month_num)
            month_birds = month_obs.aggregate(total=Sum('count'))['total'] or 0
            if month_birds > 0:
                month_species_fk = month_obs.exclude(species__isnull=True).values('species').distinct().count()
                month_species_name = month_obs.filter(species__isnull=True).values('species_name').distinct().count()
                month_species_count = month_species_fk + month_species_name
                monthly_data.append({
                    'month': month_num,
                    'total_birds': month_birds,
                    'species_count': month_species_count
                })
        
        monthly_breakdown = monthly_data
        
        prev_year = report_year - 1
        prev_year_total = CensusObservation.objects.filter(
            census__census_date__year=prev_year,
            is_archived=False
        ).aggregate(total=Sum('count'))['total'] or 0
        year_over_year_change = 0
        if prev_year_total > 0:
            year_over_year_change = ((total_birds - prev_year_total) / prev_year_total) * 100
        
        report_data['report_year'] = report_year
        report_data['total_birds'] = total_birds
        report_data['total_species'] = total_species
        report_data['total_census'] = total_census
        report_data['top_species'] = list(top_species)
        report_data['monthly_breakdown'] = list(monthly_breakdown)
        report_data['prev_year_total'] = prev_year_total
        report_data['year_over_year_change'] = round(year_over_year_change, 2)

    return report_data


def generate_html_report(report_data, config):
    """Generate focused HTML report - each report type shows only relevant information"""
    html = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <title>{config.name} - AVICAST Analytics Report</title>
        <meta charset="utf-8">
        <style>
            body {{ font-family: 'Segoe UI', Arial, sans-serif; margin: 40px; background-color: #f5f5f5; }}
            .container {{ max-width: 1200px; margin: 0 auto; background-color: white; padding: 30px; box-shadow: 0 2px 10px rgba(0,0,0,0.1); }}
            .header {{ text-align: center; margin-bottom: 40px; padding-bottom: 20px; border-bottom: 3px solid #007bff; }}
            .header h1 {{ color: #007bff; margin-bottom: 10px; }}
            .section {{ margin: 40px 0; }}
            .section h2 {{ color: #333; border-bottom: 2px solid #007bff; padding-bottom: 10px; margin-bottom: 20px; }}
            .section h3 {{ color: #555; margin-top: 25px; margin-bottom: 15px; }}
            table {{ width: 100%; border-collapse: collapse; margin: 15px 0; box-shadow: 0 1px 3px rgba(0,0,0,0.1); }}
            th, td {{ border: 1px solid #ddd; padding: 12px; text-align: left; }}
            th {{ background-color: #007bff; color: white; font-weight: bold; }}
            tr:nth-child(even) {{ background-color: #f9f9f9; }}
            tr:hover {{ background-color: #f0f8ff; }}
            .summary {{ background: linear-gradient(135deg, #e7f3ff 0%, #d0e7ff 100%); padding: 20px; border-radius: 8px; margin: 20px 0; border-left: 4px solid #007bff; }}
            .summary-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 15px; margin-top: 15px; }}
            .summary-item {{ background-color: white; padding: 15px; border-radius: 5px; box-shadow: 0 1px 3px rgba(0,0,0,0.1); }}
            .summary-item strong {{ display: block; color: #666; font-size: 0.9em; margin-bottom: 5px; }}
            .count {{ font-size: 1.5em; font-weight: bold; color: #007bff; }}
            .highlight {{ background-color: #fff3cd; padding: 10px; border-left: 4px solid #ffc107; margin: 10px 0; }}
            .trend-up {{ color: #28a745; font-weight: bold; }}
            .trend-down {{ color: #dc3545; font-weight: bold; }}
            .trend-stable {{ color: #6c757d; font-weight: bold; }}
            .sub-table {{ margin-left: 20px; margin-top: 10px; font-size: 0.9em; }}
            .footer {{ margin-top: 40px; padding-top: 20px; border-top: 2px solid #ddd; text-align: center; color: #666; font-size: 0.9em; }}
            .badge {{ display: inline-block; padding: 3px 8px; border-radius: 3px; font-size: 0.85em; font-weight: bold; }}
            .badge-cr {{ background-color: #dc3545; color: white; }}
            .badge-en {{ background-color: #fd7e14; color: white; }}
            .badge-vu {{ background-color: #ffc107; color: #333; }}
            .badge-nt {{ background-color: #17a2b8; color: white; }}
            .badge-lc {{ background-color: #28a745; color: white; }}
        </style>
    </head>
    <body>
        <div class="container">
        <div class="header">
            <h1>{config.name}</h1>
                <p style="font-size: 1.1em; color: #666;">AVICAST Wildlife Monitoring & Analytics Platform</p>
                <p><strong>Generated on:</strong> {report_data['generated_at'].strftime('%B %d, %Y at %I:%M %p')}</p>
                <p><strong>Report Period:</strong> {report_data['date_range']}</p>
        </div>
    """

    # ========== SPECIES SUMMARY REPORT ==========
    if config.report_type == "SPECIES_SUMMARY":
        if 'species_data' not in report_data or not report_data.get('species_data'):
            html += f"""
            <div class="section">
                <h2>Species Summary</h2>
                <div class="summary">
                    <p style="color: #666; font-style: italic;">No species data found for the selected date range ({report_data['date_range']}).</p>
                    <p style="color: #666; font-size: 0.9em;">Please adjust the date range or ensure census observations have been recorded.</p>
                </div>
            </div>
            """
        elif 'species_data' in report_data:
            html += f"""
        <div class="section">
                <h2>Species Summary</h2>
            <div class="summary">
                    <div class="summary-grid">
                        <div class="summary-item">
                            <strong>Total Species</strong>
                            <span class="count">{report_data['species_count']}</span>
            </div>
                        <div class="summary-item">
                            <strong>Total Birds Recorded</strong>
                            <span class="count">{report_data.get('total_all_species', 0):,}</span>
                        </div>
                    </div>
                </div>
            <table>
                <thead>
                    <tr>
                        <th>Species Name</th>
                        <th>Scientific Name</th>
                            <th>Family</th>
                        <th>IUCN Status</th>
                        <th>Total Count</th>
                            <th>Observations</th>
                            <th>Avg per Obs</th>
                            <th>Peak Count</th>
                        <th>Sites Present</th>
                    </tr>
                </thead>
                <tbody>
        """
        for species in report_data['species_data']:
            iucn_badge = f'<span class="badge badge-{species["iucn_status"].lower()}">{species["iucn_status"]}</span>'
            html += f"""
                    <tr>
                            <td><strong>{species['name']}</strong></td>
                            <td><em>{species['scientific_name']}</em></td>
                            <td>{species.get('family', 'Unknown')}</td>
                            <td>{iucn_badge}</td>
                            <td><strong>{species['total_count']:,}</strong></td>
                            <td>{species['observation_count']}</td>
                            <td>{species['avg_count']:.1f}</td>
                            <td>{species['max_count']}</td>
                        <td>{species['sites_with_presence']}</td>
                    </tr>
            """
        html += """
                    </tbody>
                </table>
            </div>
        """

    # ========== SITE COMPARISON REPORT ==========
    elif config.report_type == "SITE_COMPARISON":
        if 'sites_data' not in report_data or not report_data.get('sites_data'):
            html += f"""
            <div class="section">
                <h2>Site Comparison</h2>
                <div class="summary">
                    <p style="color: #666; font-style: italic;">No site data found for the selected date range ({report_data['date_range']}).</p>
                    <p style="color: #666; font-size: 0.9em;">Please adjust the date range or ensure census observations have been recorded.</p>
                </div>
            </div>
            """
        elif 'sites_data' in report_data:
            html += f"""
            <div class="section">
                <h2>Site Comparison Report</h2>
                <div class="summary">
                    <h3 style="margin-top: 0;">Overall Statistics</h3>
                    <div class="summary-grid">
                        <div class="summary-item">
                            <strong>Total Sites Analyzed</strong>
                            <span class="count">{report_data['sites_count']}</span>
        </div>
                        <div class="summary-item">
                            <strong>Total Birds Across All Sites</strong>
                            <span class="count">{report_data.get('total_all_sites', 0):,}</span>
                        </div>
                        <div class="summary-item">
                            <strong>Average Birds per Site</strong>
                            <span class="count">{report_data.get('avg_birds_per_site', 0):.0f}</span>
                        </div>
                        <div class="summary-item">
                            <strong>Maximum Species Diversity</strong>
                            <span class="count">{report_data.get('max_species_diversity', 0)}</span>
                        </div>
                    </div>
                </div>
                
                <h3>Detailed Site Information</h3>
        """
        for site in report_data['sites_data']:
            html += f"""
                <div class="section" style="border: 1px solid #ddd; padding: 20px; margin: 20px 0; border-radius: 5px;">
                    <h3>{site['name']}</h3>
                    <div class="summary-grid">
                        <div class="summary-item">
                            <strong>Site Type</strong>
                            <span class="count">{site['site_type'].title()}</span>
                        </div>
                        <div class="summary-item">
                            <strong>Total Birds</strong>
                            <span class="count">{site['total_birds']:,}</span>
                        </div>
                        <div class="summary-item">
                            <strong>Species Diversity</strong>
                            <span class="count">{site['species_diversity']}</span>
                        </div>
                        <div class="summary-item">
                            <strong>Census Count</strong>
                            <span class="count">{site['census_count']}</span>
                        </div>
                        <div class="summary-item">
                            <strong>Avg Birds per Census</strong>
                            <span class="count">{site['avg_birds_per_census']:.1f}</span>
                        </div>
                    </div>
            """
            if site.get('top_species'):
                html += f"""
                    <p style="margin-top: 15px;">
                        <strong>Top Species:</strong> {', '.join([f"{s.get('species__name', 'Unknown')} ({s.get('species_count', 0):,})" for s in site['top_species'][:3]])}
                    </p>
                """
            html += "</div>"

    # ========== POPULATION TRENDS REPORT ==========
    elif config.report_type == "POPULATION_TRENDS":
        if 'trends_data' not in report_data or not report_data.get('trends_data'):
            html += f"""
            <div class="section">
                <h2>Population Trends</h2>
                <div class="summary">
                    <p style="color: #666; font-style: italic;">No trend data found for the selected date range ({report_data['date_range']}).</p>
                    <p style="color: #666; font-size: 0.9em;">Please adjust the date range or ensure census observations have been recorded.</p>
                </div>
            </div>
            """
        elif 'trends_data' in report_data:
            html += f"""
        <div class="section">
                <h2>Population Trends</h2>
            <div class="summary">
                    <div class="summary-item">
                        <strong>Species Analyzed</strong>
                        <span class="count">{report_data['trends_count']}</span>
                    </div>
                </div>
                <table>
                    <thead>
                        <tr>
                            <th>Species</th>
                            <th>Scientific Name</th>
                            <th>Trend Direction</th>
                            <th>Trend %</th>
                        </tr>
                    </thead>
                    <tbody>
        """
        for trend in report_data['trends_data']:
            trend_class = f"trend-{trend['trend_direction'].lower()}"
            trend_arrow = "↑" if trend['trend_direction'] == "INCREASING" else "↓" if trend['trend_direction'] == "DECREASING" else "→"
            html += f"""
                        <tr>
                            <td><strong>{trend['species_name']}</strong></td>
                            <td><em>{trend['scientific_name']}</em></td>
                            <td><span class="{trend_class}">{trend_arrow} {trend['trend_direction']}</span></td>
                            <td>{trend['trend_percentage']:+.1f}%</td>
                        </tr>
            """
            if trend.get('yearly_trends'):
                html += f"""
                        <tr>
                            <td colspan="4" style="padding-left: 30px; background-color: #f9f9f9;">
                                <strong>Yearly Data:</strong> {', '.join([f"{y['year']}: {y['total_count']:,}" for y in trend['yearly_trends']])}
                            </td>
                        </tr>
                """
        html += """
                    </tbody>
                </table>
            </div>
        """

    # ========== CONSERVATION STATUS REPORT ==========
    elif config.report_type == "CONSERVATION_STATUS":
        if 'conservation_data' not in report_data or not report_data.get('conservation_data'):
            html += f"""
            <div class="section">
                <h2>Conservation Status</h2>
                <div class="summary">
                    <p style="color: #666; font-style: italic;">No conservation data found for the selected date range ({report_data['date_range']}).</p>
                    <p style="color: #666; font-size: 0.9em;">Please adjust the date range or ensure census observations have been recorded.</p>
                </div>
            </div>
            """
        elif 'conservation_data' in report_data:
            html += f"""
            <div class="section">
                <h2>Conservation Status Report</h2>
                <div class="summary">
                    <h3 style="margin-top: 0;">Conservation Overview</h3>
                    <div class="summary-grid">
                        <div class="summary-item">
                            <strong>Threatened Species (CR/EN/VU)</strong>
                            <span class="count">{report_data.get('total_threatened_species', 0)}</span>
                        </div>
                        <div class="summary-item">
                            <strong>Threatened Species Count</strong>
                            <span class="count">{report_data.get('total_threatened_count', 0):,}</span>
                        </div>
                        <div class="summary-item">
                            <strong>Status Categories</strong>
                            <span class="count">{report_data.get('total_status_groups', 0)}</span>
                        </div>
                    </div>
                </div>
        """
        for status_group in report_data['conservation_data']:
            status_badge_class = f"badge-{status_group['status'].lower()}"
            html += f"""
                <div class="section" style="border: 1px solid #ddd; padding: 20px; margin: 20px 0; border-radius: 5px;">
                    <h3>
                        <span class="badge {status_badge_class}">{status_group['status']}</span>
                        {status_group['status_display']}
                    </h3>
                    <div class="summary-grid">
                        <div class="summary-item">
                            <strong>Species Count</strong>
                            <span class="count">{status_group['species_count']}</span>
                        </div>
                        <div class="summary-item">
                            <strong>Total Birds</strong>
                            <span class="count">{status_group['total_count']:,}</span>
                        </div>
                    </div>
                    <h4>Species in this Category</h4>
                    <table>
                        <thead>
                            <tr>
                                <th>Species Name</th>
                                <th>Scientific Name</th>
                                <th>Total Count</th>
                                <th>Sites Present</th>
                            </tr>
                        </thead>
                        <tbody>
            """
            for species in status_group['species_list']:
                html += f"""
                            <tr>
                                <td><strong>{species['name']}</strong></td>
                                <td><em>{species['scientific_name']}</em></td>
                                <td>{species['total_count']:,}</td>
                                <td>{species['sites_count']}</td>
                            </tr>
                """
        html += """
                </tbody>
            </table>
        </div>
        """

    # ========== MONTHLY SUMMARY REPORT ==========
    elif config.report_type == "MONTHLY_SUMMARY":
        if 'monthly_summaries' not in report_data or not report_data.get('monthly_summaries'):
            html += f"""
            <div class="section">
                <h2>Monthly Summary</h2>
                <div class="summary">
                    <p style="color: #666; font-style: italic;">No monthly data found for the selected date range ({report_data['date_range']}).</p>
                    <p style="color: #666; font-size: 0.9em;">Please adjust the date range or ensure census observations have been recorded.</p>
                </div>
            </div>
            """
        elif 'monthly_summaries' in report_data:
            html += f"""
        <div class="section">
                <h2>Monthly Summary Report</h2>
            <div class="summary">
                    <h3 style="margin-top: 0;">Overall Statistics</h3>
                    <div class="summary-grid">
                        <div class="summary-item">
                            <strong>Months Covered</strong>
                            <span class="count">{report_data['total_months']}</span>
            </div>
                        <div class="summary-item">
                            <strong>Total Birds Recorded</strong>
                            <span class="count">{report_data.get('total_all_birds', 0):,}</span>
                        </div>
                        <div class="summary-item">
                            <strong>Average per Month</strong>
                            <span class="count">{report_data.get('avg_birds_per_month', 0):.0f}</span>
                        </div>
                        <div class="summary-item">
                            <strong>Peak Month</strong>
                            <span class="count">{report_data.get('peak_month', {}).get('month_name', 'N/A')}</span>
                        </div>
                    </div>
                </div>
                
                <h3>Monthly Breakdown</h3>
            <table>
                <thead>
                    <tr>
                        <th>Month</th>
                        <th>Census Count</th>
                        <th>Total Birds</th>
                        <th>Species Count</th>
                        <th>Avg Birds per Census</th>
                    </tr>
                </thead>
                <tbody>
        """
        for month_summary in report_data['monthly_summaries']:
            is_peak = month_summary == report_data.get('peak_month', {})
            row_style = 'background-color: #fff3cd; font-weight: bold;' if is_peak else ''
            html += f"""
                        <tr style="{row_style}">
                            <td><strong>{month_summary['month_name']}</strong></td>
                            <td>{month_summary['census_count']}</td>
                            <td>{month_summary['total_birds']:,}</td>
                            <td>{month_summary['species_count']}</td>
                            <td>{month_summary['avg_birds_per_census']:.1f}</td>
                        </tr>
            """
        html += """
                </tbody>
            </table>
        </div>
        """

    # ========== ANNUAL REVIEW REPORT ==========
    elif config.report_type == "ANNUAL_REVIEW":
        year = report_data.get('report_year', 'N/A')
        yoy_change = report_data.get('year_over_year_change', 0)
        yoy_class = 'trend-up' if yoy_change > 0 else 'trend-down' if yoy_change < 0 else 'trend-stable'
        yoy_arrow = "↑" if yoy_change > 0 else "↓" if yoy_change < 0 else "→"
        
        html += f"""
        <div class="section">
                <h2>Annual Review Report - {year}</h2>
            <div class="summary">
                    <h3 style="margin-top: 0;">Year {year} Summary</h3>
                    <div class="summary-grid">
                        <div class="summary-item">
                            <strong>Total Birds Recorded</strong>
                            <span class="count">{report_data.get('total_birds', 0):,}</span>
                        </div>
                        <div class="summary-item">
                            <strong>Total Species</strong>
                            <span class="count">{report_data.get('total_species', 0)}</span>
                        </div>
                        <div class="summary-item">
                            <strong>Total Census Records</strong>
                            <span class="count">{report_data.get('total_census', 0)}</span>
                        </div>
                        <div class="summary-item">
                            <strong>Year-over-Year Change</strong>
                            <span class="count {yoy_class}">{yoy_arrow} {abs(yoy_change):.1f}%</span>
                        </div>
                    </div>
                </div>
                
                <h3>Top 10 Species in {year}</h3>
                <table>
                    <thead>
                        <tr>
                            <th>Rank</th>
                            <th>Species Name</th>
                            <th>Scientific Name</th>
                            <th>Total Count</th>
                        </tr>
                    </thead>
                    <tbody>
        """
        for idx, species in enumerate(report_data.get('top_species', []), 1):
            # Handle both species FK and species_name fallback
            species_name = species.get('species__name') or species.get('species_name') or 'Unknown'
            scientific_name = species.get('species__scientific_name') or '-'
            html += f"""
                        <tr>
                            <td><strong>#{idx}</strong></td>
                            <td><strong>{species_name}</strong></td>
                            <td><em>{scientific_name}</em></td>
                            <td>{species.get('total_count', 0):,}</td>
                        </tr>
            """
        html += """
                    </tbody>
                </table>
                
                <h3>Monthly Breakdown</h3>
                <table>
                    <thead>
                        <tr>
                            <th>Month</th>
                            <th>Total Birds</th>
                            <th>Species Count</th>
                        </tr>
                    </thead>
                    <tbody>
        """
        month_names = ['', 'January', 'February', 'March', 'April', 'May', 'June', 
                      'July', 'August', 'September', 'October', 'November', 'December']
        for month_data in report_data.get('monthly_breakdown', []):
            month_name = month_names[month_data['month']] if month_data['month'] <= 12 else f'Month {month_data["month"]}'
            html += f"""
                        <tr>
                            <td><strong>{month_name}</strong></td>
                            <td>{month_data['total_birds']:,}</td>
                            <td>{month_data['species_count']}</td>
                        </tr>
            """
        html += """
                    </tbody>
                </table>
        """


    html += f"""
            <div class="footer">
                <p><strong>Report Type:</strong> {config.get_report_type_display()}</p>
                <p><strong>Generated By:</strong> {report_data['generated_by'].get_full_name() or report_data['generated_by'].employee_id}</p>
                <p><strong>Generation Date:</strong> {report_data['generated_at'].strftime('%B %d, %Y at %I:%M %p')}</p>
                <p><strong>Output Format:</strong> {config.output_format}</p>
                <p style="margin-top: 20px; color: #999;">AVICAST Wildlife Monitoring & Analytics Platform - Local Deployment</p>
            </div>
        </div>
    </body>
    </html>
    """

    return html


@login_required
def report_detail_view(request, report_id):
    """View generated report details"""

    report = get_object_or_404(GeneratedReport, id=report_id)

    # Generate the report content if not already generated
    if not hasattr(report, '_report_content'):
        report_data = generate_comprehensive_report(report.configuration, report.generated_by)
        report._report_content = generate_html_report(report_data, report.configuration)

    context = {
        'report': report,
        'report_content': report._report_content,
        'page_title': f'Report: {report.title}',
    }

    return render(request, 'analytics_new/report_detail.html', context)


@login_required
@permission_required('can_access_analytics')
def population_trends_view(request):
    """Population trends analysis"""

    trends = PopulationTrend.objects.select_related('analyzed_by').order_by('-analysis_date')[:20]

    context = {
        'trends': trends,
        'page_title': 'Population Trends',
    }

    return render(request, 'analytics_new/population_trends.html', context)


@login_required
@permission_required('can_access_analytics')
def annual_trends_report_view(request):
    """
    Annual Trends & Report Charts View
    
    Provides comprehensive charts for reports including:
    - Top 5 species composition
    - Annual population trends (2020-2022)
    - Top 3 species abundance comparison
    - Species diversity over time
    """
    try:
        from apps.locations.models import CensusObservation, Census, Site
        from apps.fauna.models import Species, BirdFamily
        from django.db.models import Sum, Count, Q
        from django.db.models.functions import ExtractYear
        from datetime import datetime
        import json

        # Parse filters (same as Species Analytics)
        start_date = request.GET.get('start_date')
        end_date = request.GET.get('end_date')
        site_id = request.GET.get('site')
        species_id = request.GET.get('species')
        family_id = request.GET.get('family')

        observations_base = CensusObservation.objects.select_related(
            'species', 'census', 'census__month', 'census__month__year', 'census__month__year__site'
        ).filter(is_archived=False)

        if start_date:
            try:
                start_dt = datetime.strptime(start_date, '%Y-%m-%d').date()
                observations_base = observations_base.filter(census__census_date__gte=start_dt)
            except ValueError:
                pass
        if end_date:
            try:
                end_dt = datetime.strptime(end_date, '%Y-%m-%d').date()
                observations_base = observations_base.filter(census__census_date__lte=end_dt)
            except ValueError:
                pass
        if site_id:
            observations_base = observations_base.filter(census__month__year__site_id=site_id)
        if species_id:
            observations_base = observations_base.filter(
                Q(species_id=species_id) | Q(species_name__iexact=Species.objects.get(id=species_id).name)
            )
        if family_id:
            family = BirdFamily.objects.get(id=family_id)
            family_species = Species.objects.filter(family=family)
            observations_base = observations_base.filter(
                Q(species__in=family_species) | Q(species_name__in=[s.name for s in family_species])
            )

        # ========== 1. TOP 5 SPECIES COMPOSITION ==========
        # ✅ FIX: Get top species from both FK and name fields (using filtered base)
        top_species_fk = observations_base.exclude(species__isnull=True).values(
            'species__name', 
            'species__scientific_name',
            'species__iucn_status'
        ).annotate(
            total_count=Sum('count')
        ).order_by('-total_count')[:10]
        
        top_species_name = observations_base.filter(species__isnull=True).values(
            'species_name'
        ).annotate(
            total_count=Sum('count')
        ).order_by('-total_count')[:10]
        
        # Merge results
        species_counts = {}
        for item in top_species_fk:
            name = item.get('species__name')
            if name:
                if name not in species_counts:
                    species_counts[name] = {
                        'species__name': name,
                        'species__scientific_name': item.get('species__scientific_name', ''),
                        'species__iucn_status': item.get('species__iucn_status', 'LC'),
                        'total_count': 0
                    }
                species_counts[name]['total_count'] += item['total_count']
        
        for item in top_species_name:
            name = item.get('species_name')
            if name:
                if name not in species_counts:
                    species_counts[name] = {
                        'species__name': name,
                        'species__scientific_name': '',
                        'species__iucn_status': 'LC',
                        'total_count': 0
                    }
                species_counts[name]['total_count'] += item['total_count']
        
        # Sort and take top 5
        top_5_species = sorted(
            species_counts.values(),
            key=lambda x: x['total_count'],
            reverse=True
        )[:5]
        
        # ========== 2. YEAR-OVER-YEAR TRENDS ==========
        # Get observations grouped by year (filtered)
        yearly_data_raw = observations_base.annotate(
        year=ExtractYear('census__census_date')
        ).values('year').annotate(
        total_birds=Sum('count'),
        census_count=Count('census', distinct=True)
        ).order_by('year')
        
        # Calculate averages and species count (handling both species FK and species_name)
        yearly_data = []
        for year_item in yearly_data_raw:
            year = year_item['year']
            year_observations = observations_base.filter(
                census__census_date__year=year
            )
            species_with_fk = year_observations.exclude(species__isnull=True).values('species').distinct().count()
            species_without_fk = year_observations.filter(species__isnull=True).values('species_name').distinct().count()
            total_species_count = species_with_fk + species_without_fk
            avg_birds = 0
            if year_item['census_count'] and year_item['census_count'] > 0:
                avg_birds = round(year_item['total_birds'] / year_item['census_count'], 1)
            yearly_data.append({
                'year': year_item['year'],
                'total_birds': year_item['total_birds'],
                'species_count': total_species_count,
                'census_count': year_item['census_count'],
                'avg_birds_per_census': avg_birds
            })

        # ========== 3. TOP 3 SPECIES ABUNDANCE BY YEAR ==========
        # ✅ FIX: Get top 3 species overall - handle both FK and name (filtered)
        top_3_fk = observations_base.exclude(species__isnull=True).values(
        'species__name'
        ).annotate(
        total=Sum('count')
        ).order_by('-total')[:5]
        
        top_3_name = observations_base.filter(species__isnull=True).values(
        'species_name'
        ).annotate(
        total=Sum('count')
        ).order_by('-total')[:5]
        
        # Merge results
        top_species_dict = {}
        for item in top_3_fk:
            name = item.get('species__name')
        if name:
            top_species_dict[name] = top_species_dict.get(name, 0) + item['total']
        
        for item in top_3_name:
            name = item.get('species_name')
        if name:
            top_species_dict[name] = top_species_dict.get(name, 0) + item['total']
        
        # Sort and get top 3
        top_3_species_names = sorted(
        top_species_dict.items(),
        key=lambda x: x[1],
        reverse=True
        )[:3]
        top_3_species_names = [name for name, _ in top_3_species_names]
        
        # Get yearly counts for these top 3 species (filtered)
        top_3_by_year = {}
        for species_name in top_3_species_names:
            yearly_counts = observations_base.filter(
                Q(species__name=species_name) | Q(species_name=species_name)
            ).annotate(
                year=ExtractYear('census__census_date')
            ).values('year').annotate(
                count=Sum('count')
            ).order_by('year')
            
            top_3_by_year[species_name] = {
                item['year']: item['count'] for item in yearly_counts
            }
        
        # ========== 4. SPECIES DIVERSITY TRENDS ==========
        yearly_diversity_raw = observations_base.annotate(
        year=ExtractYear('census__census_date')
        ).values('year').order_by('year').distinct()
        
        diversity_by_year = {}
        for year_item in yearly_diversity_raw:
            year = year_item['year']
            year_obs = observations_base.filter(census__census_date__year=year)
            species_with_fk = year_obs.exclude(species__isnull=True).values('species').distinct().count()
            species_without_fk = year_obs.filter(species__isnull=True).values('species_name').distinct().count()
            diversity_by_year[year] = species_with_fk + species_without_fk
        
        # ========== 5. ENDANGERED & THREATENED SPECIES ==========
        endangered_species_fk = observations_base.filter(
        species__iucn_status__in=['CR', 'EN', 'VU']
        ).values(
        'species__name',
        'species__iucn_status'
        ).annotate(
        total_count=Sum('count')
        ).order_by('-total_count')
        
        # Convert to list format for consistency
        endangered_species = []
        for item in endangered_species_fk:
            endangered_species.append({
            'species__name': item.get('species__name', 'Unknown'),
            'species__iucn_status': item.get('species__iucn_status', 'LC'),
            'total_count': item.get('total_count', 0)
        })
        
        # ========== 6. MIGRATORY SPECIES (If field exists) ==========
        # For now, we'll identify potential migratory species by seasonal patterns
        # This can be enhanced when migratory field is added to Species model
        
        # ========== 7. NEW SPECIES RECORDED PER YEAR ==========
        all_species_observations_fk = observations_base.exclude(species__isnull=True).values(
        'species__name'
        ).annotate(
        first_year=ExtractYear('census__census_date')
        ).order_by('first_year')
        
        all_species_observations_name = observations_base.filter(species__isnull=True).values(
        'species_name'
        ).annotate(
        first_year=ExtractYear('census__census_date')
        ).order_by('first_year')
        
        # Combine results
        all_species_observations = list(all_species_observations_fk) + [
            {'species__name': item.get('species_name'), 'first_year': item.get('first_year')}
            for item in all_species_observations_name
        ]
        
        # Group by year to see new species per year
        new_species_by_year = {}
        for obs in all_species_observations:
            year = obs['first_year']
            if year and obs['species__name']:
                if year not in new_species_by_year:
                    new_species_by_year[year] = []
                if obs['species__name'] not in [s for year_list in new_species_by_year.values() for s in year_list]:
                    new_species_by_year[year].append(obs['species__name'])
        
        # ========== PREPARE DATA FOR CHARTS (match table data exactly) ==========
        
        # Get all unique years for consistent x-axis (same order as yearly_data)
        all_years = sorted(list(set([item['year'] for item in yearly_data if item['year']])))
        # Build annual trends chart data in same order as all_years so chart matches table
        yearly_by_year = {item['year']: item for item in yearly_data if item.get('year')}
        chart_annual_trends_data = [yearly_by_year.get(y, {}).get('total_birds', 0) for y in all_years]
        # Diversity chart: sorted list of {year, count} so template labels/data match
        diversity_chart_data = sorted(
            [{'year': y, 'count': c} for y, c in diversity_by_year.items()],
            key=lambda x: x['year']
        )

        # Top 3 abundance data formatted for Chart.js
        top_3_chart_data = []
        colors = ['#FF6384', '#36A2EB', '#FFCE56']
        for idx, species_name in enumerate(top_3_species_names):
            species_data = []
            for year in all_years:
                count = top_3_by_year.get(species_name, {}).get(year, 0)
                species_data.append(count)
            
            top_3_chart_data.append({
                'label': species_name,
                'data': species_data,
                'color': colors[idx % len(colors)]
            })
        
        # ========== SUMMARY STATISTICS (filtered) ==========
        total_birds_all_time = observations_base.aggregate(total=Sum('count'))['total'] or 0
        species_with_fk_all = observations_base.exclude(species__isnull=True).values('species').distinct().count()
        species_without_fk_all = observations_base.filter(species__isnull=True).values('species_name').distinct().count()
        total_species = species_with_fk_all + species_without_fk_all
        # Census count: only censuses that have at least one observation in the filtered set
        census_ids_in_base = observations_base.values_list('census_id', flat=True).distinct()
        total_census_records = Census.objects.filter(id__in=census_ids_in_base).count()
        
        latest_year = max(all_years) if all_years else None
        latest_year_data = None
        if latest_year:
            latest_year_obs = observations_base.filter(
                census__census_date__year=latest_year
            )
            latest_year_species_fk = latest_year_obs.exclude(species__isnull=True).values('species').distinct().count()
            latest_year_species_name = latest_year_obs.filter(species__isnull=True).values('species_name').distinct().count()
            latest_year_data = latest_year_obs.aggregate(
                total_birds=Sum('count')
            )
            latest_year_data['species_count'] = latest_year_species_fk + latest_year_species_name
        
        # Filter choices for the Filters card (same as Species Analytics)
        site_choices = Site.objects.filter(is_archived=False).order_by('name')
        species_choices = Species.objects.filter(is_archived=False).order_by('name')  # All active species
        family_choices = BirdFamily.objects.all().order_by('name')

        context = {
            'page_title': 'Annual Trends & Report Charts',
            'top_5_species': top_5_species,
            'yearly_data': yearly_data,
            'diversity_by_year': diversity_by_year,
            'diversity_chart_data': diversity_chart_data,
            'chart_annual_trends_data': chart_annual_trends_data,
            'endangered_species': endangered_species,
            'new_species_by_year': new_species_by_year,
            'all_years': all_years,
            'top_3_chart_data': top_3_chart_data,
            'top_3_species_names': top_3_species_names,
            'total_birds_all_time': total_birds_all_time,
            'total_species': total_species,
            'total_census_records': total_census_records,
            'latest_year': latest_year,
            'latest_year_data': latest_year_data,
            'filters': {
                'start_date': start_date or '',
                'end_date': end_date or '',
                'site': site_id or '',
                'species': species_id or '',
                'family': family_id or '',
            },
            'site_choices': site_choices,
            'species_choices': species_choices,
            'family_choices': family_choices,
        }

        return render(request, 'analytics_new/annual_trends_report.html', context)
    
    except Exception as e:
        import traceback
        error_details = traceback.format_exc()
        print(f"Annual Trends Report Error: {error_details}")
        messages.error(request, f"Error generating annual trends report: {str(e)}")
        from apps.locations.models import Site
        from apps.fauna.models import Species, BirdFamily
        return render(request, 'analytics_new/annual_trends_report.html', {
            'page_title': 'Annual Trends & Report Charts',
            'top_5_species': [],
            'yearly_data': [],
            'diversity_by_year': {},
            'endangered_species': [],
            'new_species_by_year': {},
            'all_years': [],
            'top_3_chart_data': [],
            'top_3_species_names': [],
            'total_birds_all_time': 0,
            'total_species': 0,
            'total_census_records': 0,
            'latest_year': None,
            'latest_year_data': None,
            'filters': {'start_date': '', 'end_date': '', 'site': '', 'species': '', 'family': ''},
            'site_choices': Site.objects.filter(is_archived=False).order_by('name'),
            'species_choices': Species.objects.all().order_by('name')[:500],
            'family_choices': BirdFamily.objects.all().order_by('name'),
        })


@login_required
@require_http_methods(["POST"])
def verify_census_record(request, record_id):
    """Verify a census record"""

    if request.user.role not in ['SUPERADMIN', 'ADMIN']:
        messages.error(request, "Only administrators can verify records.")
        return redirect('analytics_new:census_records')

    from apps.locations.models import Census
    census = get_object_or_404(Census, id=record_id)

    # Update verification status (you could add a verification field to Census if needed)
    # For now, we'll just show a success message since the operational data is already "verified"
    messages.success(request, f"Census record for {census.month.year.site.name} on {census.census_date} has been verified.")
    return redirect('analytics_new:census_records')


@login_required
@permission_required('can_generate_reports')
def docx_template_mapper_view(request):
    """Template field mapper for Asian Waterfowl Census Form (like the image shown)"""
    
    # Get available censuses
    censuses = Census.objects.select_related('month__year__site').order_by('-census_date')[:50]
    
    # Get selected census if provided
    census_id = request.GET.get('census_id')
    selected_census = None
    field_data = []
    
    if census_id:
        try:
            selected_census = get_object_or_404(Census, id=census_id)
            site = selected_census.month.year.site
            
            # Build site data
            site_data = {
                'site_name': site.name or '',
                'province': getattr(site, 'province', '') or '',
                'nearest_town': getattr(site, 'nearest_town', '') or '',
                'coordinates': f"{site.latitude}, {site.longitude}" if hasattr(site, 'latitude') and site.latitude is not None else '',
                'altitude': getattr(site, 'altitude', '') or '',
                'area': getattr(site, 'area_hectares', '') or '',
                'site_code': getattr(site, 'site_code', '') or '',
                'time_started': '',  # DateField has no time component - leave blank or enter manually
                'time_ended': '',  # Can be calculated or left blank
            }
            
            # Get bird counts once and reuse for both totals and field data
            observations = CensusObservation.objects.filter(census=selected_census).select_related('species')
            # Convert to list to ensure consistency (query is evaluated once)
            observations_list = list(observations)
            
            # Calculate totals from the same query
            total_birds_count = 0
            species_set = set()
            
            for obs in observations_list:
                total_birds_count += obs.count
                species_name = obs.species.name if obs.species else obs.species_name
                if species_name:
                    species_set.add(species_name)
            
            # Add totals to site_data
            site_data['total_species'] = len(species_set)
            site_data['total_birds'] = total_birds_count
            
            # Build field data for mapper UI
            for key, value in site_data.items():
                field_data.append({
                    'name': key.replace('_', ' ').title(),
                    'value': str(value) if value else '-',
                    'field_key': key,
                    'type': 'site_detail',
                })
            
            # Build bird count field data using the same observations query
            for obs in observations_list:
                species_name = obs.species.name if obs.species else obs.species_name
                scientific_name = obs.species.scientific_name if obs.species and obs.species.scientific_name else ''
                count = obs.count
                
                field_data.append({
                    'name': species_name,
                    'value': str(count),
                    'field_key': f'bird_count_{obs.id}',  # Fixed: match generate_docx_report field key format
                    'type': 'bird_count',
                    'scientific_name': scientific_name,
                })
            
        except Exception as e:
            messages.error(request, f"Error loading census data: {str(e)}")
    
    # Separate bird counts for preview display
    bird_counts_data = [f for f in field_data if f.get('type') == 'bird_count']
    site_details_data = [f for f in field_data if f.get('type') == 'site_detail']
    
    context = {
        'censuses': censuses,
        'selected_census': selected_census,
        'field_data': field_data,
        'bird_counts_data': bird_counts_data,
        'site_details_data': site_details_data,
        'page_title': 'Asian Waterfowl Census Form - Template Mapper',
    }
    
    return render(request, 'analytics_new/docx_template_mapper.html', context)


@login_required
@permission_required('can_generate_reports')
@require_http_methods(["POST"])
def generate_docx_report(request):
    """Generate and download filled DOCX form"""
    
    census_id = request.POST.get('census_id')
    if not census_id:
        messages.error(request, "Please select a census record.")
        return redirect('analytics_new:docx_template_mapper')
    
    try:
        census = get_object_or_404(Census, id=census_id)
        site = census.month.year.site
        
        # Build site data - auto-fill from selected site
        # Site model stores coordinates as CharField "lat, lon" format
        coordinates_str = ''
        if site.coordinates:
            # Use the coordinates field directly (already in "lat, lon" format)
            coordinates_str = site.coordinates.strip()
        elif hasattr(site, 'parse_coordinates'):
            # Fallback: parse if needed
            try:
                lat, lon = site.parse_coordinates()
                if lat is not None and lon is not None:
                    coordinates_str = f"{lat}, {lon}"
            except:
                pass
        
        site_data = {
            'site_name': site.name or '',
            'province': getattr(site, 'province', '') or '',
            'nearest_town': getattr(site, 'nearest_town', '') or '',
            'coordinates': coordinates_str,  # Auto-filled from site.coordinates
            'altitude': str(getattr(site, 'altitude', '')) if getattr(site, 'altitude', None) else '',
            'area': str(getattr(site, 'area_hectares', '')) if getattr(site, 'area_hectares', None) else '',
            'site_code': getattr(site, 'site_code', '') or '',
            'time_started': '',  # DateField has no time component - leave blank or enter manually
            'time_ended': '',  # Can be left blank or calculated
        }
        
        # Allow override from POST data for site fields
        for key in site_data.keys():
            if key in request.POST:
                site_data[key] = request.POST.get(key)
        
        # ✅ FIX: Allow override of totals from POST (in case user edited them)
        if 'total_species' in request.POST:
            try:
                site_data['total_species'] = int(request.POST.get('total_species'))
            except (ValueError, TypeError):
                pass  # Use calculated value below
        
        if 'total_birds' in request.POST:
            try:
                site_data['total_birds'] = int(request.POST.get('total_birds'))
            except (ValueError, TypeError):
                pass  # Use calculated value below
        
        # Get bird counts
        observations = CensusObservation.objects.filter(census=census).select_related('species')
        bird_counts_by_key = {}
        total_birds_count = 0
        species_set = set()
        
        for obs in observations:
            species_name = obs.species.name if obs.species else obs.species_name
            scientific_name = obs.species.scientific_name if obs.species and obs.species.scientific_name else ''
            family = getattr(obs, 'family', '') or ''  # Get family from observation if available
            
            # ✅ FIX: Allow override from POST data - use exact field key format
            count_key = f'bird_count_{obs.id}'
            try:
                # Try to get edited value from POST, fallback to database value
                post_count = request.POST.get(count_key)
                if post_count is not None and post_count != '':
                    count = int(post_count)
                    print(f"DEBUG: Using edited count for {species_name}: {count} (was {obs.count})")
                else:
                    count = obs.count
            except (ValueError, TypeError) as e:
                print(f"WARNING: Invalid count value for {species_name}: {request.POST.get(count_key)} - using database value {obs.count}")
                count = obs.count
            
            total_birds_count += count
            if species_name:
                species_set.add(species_name)
            
            # IMPORTANT: Aggregate by species label to avoid duplicate rows filling wrong cells
            # (UI can show duplicates; DOCX template generally expects one row per species)
            key = (species_name or "").strip().lower()
            if not key:
                continue

            if key not in bird_counts_by_key:
                bird_counts_by_key[key] = {
                    'species_name': species_name,
                    'scientific_name': scientific_name,
                    'count': 0,
                    'family': family,  # Include family for family-aware search
                }
            else:
                # Prefer keeping first non-empty metadata
                if not bird_counts_by_key[key].get("scientific_name") and scientific_name:
                    bird_counts_by_key[key]["scientific_name"] = scientific_name
                if not bird_counts_by_key[key].get("family") and family:
                    bird_counts_by_key[key]["family"] = family

            bird_counts_by_key[key]["count"] += count

        bird_counts = list(bird_counts_by_key.values())
        
        # Calculate totals (use POST values if provided, otherwise calculate)
        if 'total_species' not in site_data or site_data.get('total_species') is None:
            total_species_count = len(species_set)
            site_data['total_species'] = total_species_count
        else:
            total_species_count = site_data['total_species']
        
        if 'total_birds' not in site_data or site_data.get('total_birds') is None:
            site_data['total_birds'] = total_birds_count
        else:
            total_birds_count = site_data['total_birds']
        
        print(f"DEBUG: DOCX Generation - Total Species: {site_data['total_species']}, Total Birds: {site_data['total_birds']}")
        
        # Generate DOCX (template-based, with safe fallback if template is missing)
        try:
            handler = DocxTemplateHandler()
            docx_bytes = handler.generate_filled_docx(site_data, bird_counts)
        except FileNotFoundError:
            docx_bytes = DocxTemplateHandler.generate_basic_docx(site_data, bird_counts)
            messages.warning(
                request,
                "Official DOCX template is missing; generated a simplified DOCX instead. "
                "To use the full form layout, add 'ASIAN-WATERFOWL-CENSUS-FORM-NEW.docx' to the project root.",
            )
        
        # Create response: safe filename for download (no path chars, no empty parts)
        import re
        site_part = (site.name or "Site").strip()
        site_part = re.sub(r'[<>:"/\\|?*]', "_", site_part)[:80] or "Site"
        date_part = census.census_date.strftime("%Y%m%d") if census.census_date else "nodate"
        filename = f"Asian_Waterfowl_Census_{site_part}_{date_part}.docx"
        response = HttpResponse(docx_bytes, content_type='application/vnd.openxmlformats-officedocument.wordprocessingml.document')
        response['Content-Disposition'] = f'attachment; filename="{filename}"'
        
        # Get or create default configuration for DOCX reports
        config, created = ReportConfiguration.objects.get_or_create(
            report_type='ASIAN_WATERFOWL_CENSUS',
            is_active=True,
            defaults={
                'name': 'Asian Waterfowl Census Form',
                'description': 'Generate filled Asian Waterfowl Census Form (DOCX) from census data',
                'output_format': 'DOCX',
                'include_charts': False,
                'include_maps': False,
                'created_by': request.user,
            }
        )
        
        # Create report record
        report = GeneratedReport.objects.create(
            configuration=config,
            title=f"Asian Waterfowl Census - {site.name} - {census.census_date}",
            generated_by=request.user,
            output_format="DOCX",
            status="COMPLETED",
            species_included=[bc['species_name'] for bc in bird_counts],
            sites_included=[site.name],
            total_records=len(bird_counts),
            date_range=str(census.census_date),
        )
        
        messages.success(request, f"DOCX form generated successfully: {filename}")
        return response
        
    except FileNotFoundError as e:
        messages.error(
            request,
            "Template file not found. Please ensure ASIAN-WATERFOWL-CENSUS-FORM-NEW.docx is in the project root.",
        )
        return redirect("analytics_new:docx_template_mapper")
    except Exception as e:
        import traceback
        error_details = traceback.format_exc()
        messages.error(request, f"Error generating DOCX: {str(e)}")
        # Log full error for debugging
        print(f"DOCX Generation Error: {error_details}")
        return redirect('analytics_new:docx_template_mapper')

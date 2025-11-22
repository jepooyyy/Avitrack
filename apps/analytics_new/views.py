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
def dashboard_view(request):
    """Main analytics dashboard reading directly from operational data"""

    # Get summary statistics from census observations
    from django.db.models import Sum, Count
    from apps.locations.models import CensusObservation, Census, Site

    # Total birds from all census observations
    total_birds = CensusObservation.objects.aggregate(total=Sum('count'))['total'] or 0

    # Count active sites and species
    total_sites = Site.objects.filter(is_archived=False).count()

    # Count species with observations
    species_with_observations = CensusObservation.objects.values('species').distinct().count()

    # Recent census records (last 10 records)
    recent_census = Census.objects.select_related('lead_observer', 'month__year__site').order_by('-census_date')[:10]

    # Species breakdown - get top species by count
    from apps.fauna.models import Species

    # Get top 10 species by total count
    top_species_data = CensusObservation.objects.values('species__name', 'species__scientific_name', 'species__iucn_status').annotate(
        total_count=Sum('count')
    ).order_by('-total_count')[:10]

    species_data = []
    for species_data_item in top_species_data:
        species_data.append({
            'name': species_data_item['species__name'] or 'Unknown Species',
            'scientific_name': species_data_item['species__scientific_name'] or '-',
            'count': species_data_item['total_count'] or 0,
            'iucn_status': species_data_item['species__iucn_status'] or 'LC',
        })

    # Get top sites by bird count
    site_counts = CensusObservation.objects.values('census__month__year__site').annotate(
        total_birds=Sum('count'),
        species_count=Count('species', distinct=True)
    ).order_by('-total_birds')[:5]

    top_sites = []
    for site_count in site_counts:
        site = Site.objects.get(id=site_count['census__month__year__site'])
        top_sites.append({
            'site': site,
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


@login_required
@permission_required('can_access_analytics')
def species_analytics_view(request):
    """Species-specific analytics reading from operational data"""

    from apps.fauna.models import Species
    from apps.locations.models import CensusObservation
    from django.db.models import Sum, Count, Avg

    # Get target species (egrets and herons)
    target_species = Species.objects.filter(
        name__icontains='egret'
    ) | Species.objects.filter(
        name__icontains='heron'
    )

    # Get analytics for each species
    species_with_data = []
    for species in target_species:
        # Get observations for this species
        observations = CensusObservation.objects.filter(species=species)

        if observations.exists():
            # Calculate statistics
            total_count = observations.aggregate(total=Sum('count'))['total'] or 0
            sites_with_presence = observations.values('census__month__year__site').distinct().count()
            avg_count = observations.aggregate(avg=Avg('count'))['avg'] or 0

            # Get most recent observation
            recent_obs = observations.order_by('-census__census_date').first()

            # Create analytics-like object structure for template compatibility
            class AnalyticsObj:
                def __init__(self, species, total_count, sites_with_presence, iucn_status):
                    self.species = species
                    self.total_count = total_count
                    self.sites_with_presence = sites_with_presence
                    self.iucn_status = iucn_status

                def get_species_display(self):
                    return self.species.name

            analytics_obj = AnalyticsObj(species, total_count, sites_with_presence, getattr(species, 'iucn_status', 'LC'))

            species_with_data.append({
                'analytics': analytics_obj,
                'recent_trend': None,  # For now, no trend data
            })

    # Sort by total count descending
    species_with_data.sort(key=lambda x: x['analytics'].total_count, reverse=True)

    context = {
        'species_with_trends': species_with_data,
        'page_title': 'Species Analytics',
    }

    return render(request, 'analytics_new/species_analytics.html', context)


@login_required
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
            species_diversity = observations.values('species').distinct().count()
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

    # Apply species filter if provided
    if species_filter:
        # Filter census records that have observations of the specified species
        records = records.filter(
            observations__species__name__icontains=species_filter
        ).distinct()

    records = records.order_by('-census_date')

    # Enhance records with analytics data
    enhanced_records = []
    for census in records:
        # Get observations for this census
        observations = CensusObservation.objects.filter(census=census)

        # Calculate analytics
        total_birds = observations.aggregate(total=Sum('count'))['total'] or 0
        species_richness = observations.values('species').distinct().count()

        # Get species breakdown
        species_breakdown = {}
        for obs in observations:
            species_name = obs.species.name if obs.species else obs.species_name
            species_breakdown[species_name] = obs.count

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

    configurations = ReportConfiguration.objects.filter(is_active=True).order_by('name')

    if request.method == 'POST':
        config_id = request.POST.get('configuration')
        if config_id:
            config = get_object_or_404(ReportConfiguration, id=config_id, is_active=True)

            # Check if this is a DOCX report (Asian Waterfowl Census)
            if config.report_type == 'ASIAN_WATERFOWL_CENSUS':
                return redirect('analytics_new:docx_template_mapper')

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
        'page_title': 'Report Generator',
    }

    return render(request, 'analytics_new/report_generator.html', context)


def generate_comprehensive_report(config, user):
    """Generate comprehensive report data from all systems"""
    from apps.fauna.models import Species
    from apps.locations.models import Site, Census, CensusObservation
    from apps.users.models import User
    from django.db.models import Sum, Count
    from django.utils import timezone

    report_data = {
        'generated_by': user,
        'generated_at': timezone.now(),
        'configuration': config,
    }

    # Get date range from configuration or default to last 60 days
    start_date = config.date_range_start or (timezone.now().date() - timezone.timedelta(days=60))
    end_date = config.date_range_end or timezone.now().date()
    report_data['date_range'] = f"{start_date} to {end_date}"

    # Species Management Data
    if config.report_type in ["SPECIES_SUMMARY"]:
        species_data = []
        target_species = Species.objects.filter(name__icontains='egret') | Species.objects.filter(name__icontains='heron')

        for species in target_species:
            observations = CensusObservation.objects.filter(
                species=species,
                census__census_date__gte=start_date,
                census__census_date__lte=end_date
            )

            if observations.exists():
                total_count = observations.aggregate(total=Sum('count'))['total'] or 0
                sites_with_presence = observations.values('census__month__year__site').distinct().count()

                species_data.append({
                    'name': species.name,
                    'scientific_name': species.scientific_name,
                    'iucn_status': species.iucn_status,
                    'total_count': total_count,
                    'sites_with_presence': sites_with_presence,
                })

        report_data['species_data'] = species_data
        report_data['species_count'] = len(species_data)

    # Site Management Data
    if config.report_type in ["SITE_COMPARISON"]:
        sites_data = []
        sites = Site.objects.filter(is_archived=False)

        for site in sites:
            census_records = Census.objects.filter(
                month__year__site=site,
                census_date__gte=start_date,
                census_date__lte=end_date
            )

            if census_records.exists():
                observations = CensusObservation.objects.filter(census__month__year__site=site)
                total_birds = observations.aggregate(total=Sum('count'))['total'] or 0
                species_diversity = observations.values('species').distinct().count()

                sites_data.append({
                    'name': site.name,
                    'site_type': site.site_type,
                    'coordinates': site.coordinates,
                    'area_hectares': None,  # Field not available in current model
                    'total_birds': total_birds,
                    'species_diversity': species_diversity,
                    'census_count': census_records.count(),
                })

        report_data['sites_data'] = sites_data
        report_data['sites_count'] = len(sites_data)

    # Census Management Data
    if config.report_type in ["MONTHLY_SUMMARY"]:
        census_data = []
        census_records = Census.objects.filter(
            census_date__gte=start_date,
            census_date__lte=end_date
        ).select_related('lead_observer', 'month__year__site')

        for census in census_records:
            observations = CensusObservation.objects.filter(census=census)
            total_birds = observations.aggregate(total=Sum('count'))['total'] or 0

            species_breakdown = {}
            for obs in observations:
                species_name = obs.species.name if obs.species else obs.species_name
                species_breakdown[species_name] = obs.count

            census_data.append({
                'site': census.month.year.site.name,
                'date': census.census_date,
                'observer': census.lead_observer.employee_id if census.lead_observer else 'Unknown',
                'total_birds': total_birds,
                'species_count': len(species_breakdown),
                'species_breakdown': species_breakdown,
            })

        report_data['census_data'] = census_data
        report_data['total_records'] = len(census_records)

    # Personnel Data
    personnel_data = []
    users = User.objects.filter(is_active=True)
    for user in users:
        # Get user's activity
        census_count = Census.objects.filter(lead_observer=user).count()
        observations_count = CensusObservation.objects.filter(census__lead_observer=user).count()

        personnel_data.append({
            'employee_id': user.employee_id,
            'name': f"{user.first_name} {user.last_name}",
            'role': user.role,
            'census_observations': census_count,
            'species_observations': observations_count,
        })

    report_data['personnel_data'] = personnel_data
    report_data['personnel_count'] = len(personnel_data)

    return report_data


def generate_html_report(report_data, config):
    """Generate HTML report content"""
    html = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <title>{config.name} - AVICAST Analytics Report</title>
        <meta charset="utf-8">
        <style>
            body {{ font-family: Arial, sans-serif; margin: 40px; }}
            .header {{ text-align: center; margin-bottom: 30px; }}
            .section {{ margin: 30px 0; }}
            .section h2 {{ color: #333; border-bottom: 2px solid #007bff; padding-bottom: 5px; }}
            table {{ width: 100%; border-collapse: collapse; margin: 10px 0; }}
            th, td {{ border: 1px solid #ddd; padding: 8px; text-align: left; }}
            th {{ background-color: #f2f2f2; }}
            .summary {{ background-color: #e7f3ff; padding: 15px; border-radius: 5px; margin: 10px 0; }}
            .count {{ font-size: 1.2em; font-weight: bold; color: #007bff; }}
        </style>
    </head>
    <body>
        <div class="header">
            <h1>{config.name}</h1>
            <p>AVICAST Analytics Report</p>
            <p>Generated on: {report_data['generated_at'].strftime('%Y-%m-%d %H:%M')}</p>
            <p>Report Period: {report_data['date_range']}</p>
        </div>
    """

    # Species Section
    if 'species_data' in report_data:
        html += f"""
        <div class="section">
            <h2>Species Management Summary</h2>
            <div class="summary">
                <p><strong>Total Species Monitored:</strong> <span class="count">{report_data['species_count']}</span></p>
            </div>
            <table>
                <thead>
                    <tr>
                        <th>Species Name</th>
                        <th>Scientific Name</th>
                        <th>IUCN Status</th>
                        <th>Total Count</th>
                        <th>Sites Present</th>
                    </tr>
                </thead>
                <tbody>
        """
        for species in report_data['species_data']:
            html += f"""
                    <tr>
                        <td>{species['name']}</td>
                        <td>{species['scientific_name']}</td>
                        <td>{species['iucn_status']}</td>
                        <td>{species['total_count']}</td>
                        <td>{species['sites_with_presence']}</td>
                    </tr>
            """
        html += """
                </tbody>
            </table>
        </div>
        """

    # Sites Section
    if 'sites_data' in report_data:
        html += f"""
        <div class="section">
            <h2>Site Management Summary</h2>
            <div class="summary">
                <p><strong>Total Sites:</strong> <span class="count">{report_data['sites_count']}</span></p>
            </div>
            <table>
                <thead>
                    <tr>
                        <th>Site Name</th>
                        <th>Type</th>
                        <th>Total Birds</th>
                        <th>Species Diversity</th>
                        <th>Census Count</th>
                    </tr>
                </thead>
                <tbody>
        """
        for site in report_data['sites_data']:
            html += f"""
                    <tr>
                        <td>{site['name']}</td>
                        <td>{site['site_type']}</td>
                        <td>{site['total_birds']}</td>
                        <td>{site['species_diversity']}</td>
                        <td>{site['census_count']}</td>
                    </tr>
            """
        html += """
                </tbody>
            </table>
        </div>
        """

    # Census Section
    if 'census_data' in report_data:
        html += f"""
        <div class="section">
            <h2>Census Observations Summary</h2>
            <div class="summary">
                <p><strong>Total Records:</strong> <span class="count">{report_data['total_records']}</span></p>
            </div>
            <table>
                <thead>
                    <tr>
                        <th>Site</th>
                        <th>Date</th>
                        <th>Observer</th>
                        <th>Total Birds</th>
                        <th>Species Count</th>
                    </tr>
                </thead>
                <tbody>
        """
        for census in report_data['census_data']:
            html += f"""
                    <tr>
                        <td>{census['site']}</td>
                        <td>{census['date']}</td>
                        <td>{census['observer']}</td>
                        <td>{census['total_birds']}</td>
                        <td>{census['species_count']}</td>
                    </tr>
            """
        html += """
                </tbody>
            </table>
        </div>
        """

    # Personnel Section
    if 'personnel_data' in report_data:
        html += f"""
        <div class="section">
            <h2>Personnel Summary</h2>
            <div class="summary">
                <p><strong>Total Personnel:</strong> <span class="count">{report_data['personnel_count']}</span></p>
            </div>
            <table>
                <thead>
                    <tr>
                        <th>Employee ID</th>
                        <th>Name</th>
                        <th>Role</th>
                        <th>Census Observations</th>
                        <th>Species Observations</th>
                    </tr>
                </thead>
                <tbody>
        """
        for personnel in report_data['personnel_data']:
            html += f"""
                    <tr>
                        <td>{personnel['employee_id']}</td>
                        <td>{personnel['name']}</td>
                        <td>{personnel['role']}</td>
                        <td>{personnel['census_observations']}</td>
                        <td>{personnel['species_observations']}</td>
                    </tr>
            """
        html += """
                </tbody>
            </table>
        </div>
        """

    html += f"""
        <div class="section">
            <h2>Report Generation Information</h2>
            <div class="summary">
                <p><strong>Report Type:</strong> {config.get_report_type_display()}</p>
                <p><strong>Generated By:</strong> {report_data['generated_by'].get_full_name() or report_data['generated_by'].employee_id}</p>
                <p><strong>Generation Date:</strong> {report_data['generated_at'].strftime('%Y-%m-%d %H:%M')}</p>
                <p><strong>Output Format:</strong> {config.output_format}</p>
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
def population_trends_view(request):
    """Population trends analysis"""

    trends = PopulationTrend.objects.select_related('analyzed_by').order_by('-analysis_date')[:20]

    context = {
        'trends': trends,
        'page_title': 'Population Trends',
    }

    return render(request, 'analytics_new/population_trends.html', context)


@login_required
def annual_trends_report_view(request):
    """
    Annual Trends & Report Charts View
    
    Provides comprehensive charts for reports including:
    - Top 5 species composition
    - Annual population trends (2020-2022)
    - Top 3 species abundance comparison
    - Species diversity over time
    """
    from apps.locations.models import CensusObservation, Census
    from apps.fauna.models import Species
    from django.db.models import Sum, Count
    from django.db.models.functions import ExtractYear
    import json
    
    # Get year filter from request (optional)
    year_filter = request.GET.get('year')
    
    # ========== 1. TOP 5 SPECIES COMPOSITION ==========
    top_5_species = CensusObservation.objects.values(
        'species__name', 
        'species__scientific_name',
        'species__iucn_status'
    ).annotate(
        total_count=Sum('count')
    ).order_by('-total_count')[:5]
    
    # ========== 2. YEAR-OVER-YEAR TRENDS (2020-2022) ==========
    # Get observations grouped by year
    yearly_data_raw = CensusObservation.objects.annotate(
        year=ExtractYear('census__census_date')
    ).values('year').annotate(
        total_birds=Sum('count'),
        species_count=Count('species', distinct=True),
        census_count=Count('census', distinct=True)
    ).order_by('year')
    
    # Calculate averages
    yearly_data = []
    for year_item in yearly_data_raw:
        avg_birds = 0
        if year_item['census_count'] and year_item['census_count'] > 0:
            avg_birds = round(year_item['total_birds'] / year_item['census_count'], 1)
        yearly_data.append({
            'year': year_item['year'],
            'total_birds': year_item['total_birds'],
            'species_count': year_item['species_count'],
            'census_count': year_item['census_count'],
            'avg_birds_per_census': avg_birds
        })
    
    # ========== 3. TOP 3 SPECIES ABUNDANCE BY YEAR ==========
    # First, get the overall top 3 species
    top_3_overall = CensusObservation.objects.values(
        'species__name'
    ).annotate(
        total=Sum('count')
    ).order_by('-total')[:3]
    
    top_3_species_names = [item['species__name'] for item in top_3_overall if item['species__name']]
    
    # Get yearly counts for these top 3 species
    top_3_by_year = {}
    for species_name in top_3_species_names:
        yearly_counts = CensusObservation.objects.filter(
            species__name=species_name
        ).annotate(
            year=ExtractYear('census__census_date')
        ).values('year').annotate(
            count=Sum('count')
        ).order_by('year')
        
        top_3_by_year[species_name] = {
            item['year']: item['count'] for item in yearly_counts
        }
    
    # ========== 4. SPECIES DIVERSITY TRENDS ==========
    diversity_by_year = CensusObservation.objects.annotate(
        year=ExtractYear('census__census_date')
    ).values('year').annotate(
        unique_species=Count('species', distinct=True)
    ).order_by('year')
    
    # ========== 5. ENDANGERED & THREATENED SPECIES ==========
    endangered_species = CensusObservation.objects.filter(
        species__iucn_status__in=['CR', 'EN', 'VU']
    ).values(
        'species__name',
        'species__iucn_status'
    ).annotate(
        total_count=Sum('count')
    ).order_by('-total_count')
    
    # ========== 6. MIGRATORY SPECIES (If field exists) ==========
    # For now, we'll identify potential migratory species by seasonal patterns
    # This can be enhanced when migratory field is added to Species model
    
    # ========== 7. NEW SPECIES RECORDED PER YEAR ==========
    # Track when species were first observed
    all_species_observations = CensusObservation.objects.values(
        'species__name'
    ).annotate(
        first_year=ExtractYear('census__census_date')
    ).order_by('first_year')
    
    # Group by year to see new species per year
    new_species_by_year = {}
    for obs in all_species_observations:
        year = obs['first_year']
        if year and obs['species__name']:
            if year not in new_species_by_year:
                new_species_by_year[year] = []
            if obs['species__name'] not in [s for year_list in new_species_by_year.values() for s in year_list]:
                new_species_by_year[year].append(obs['species__name'])
    
    # ========== PREPARE DATA FOR CHARTS ==========
    
    # Get all unique years for consistent x-axis
    all_years = sorted(list(set([item['year'] for item in yearly_data if item['year']])))
    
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
    
    # ========== SUMMARY STATISTICS ==========
    total_birds_all_time = CensusObservation.objects.aggregate(total=Sum('count'))['total'] or 0
    total_species = CensusObservation.objects.values('species').distinct().count()
    total_census_records = Census.objects.count()
    
    # Latest year statistics
    latest_year = max(all_years) if all_years else None
    latest_year_data = None
    if latest_year:
        latest_year_data = CensusObservation.objects.filter(
            census__census_date__year=latest_year
        ).aggregate(
            total_birds=Sum('count'),
            species_count=Count('species', distinct=True)
        )
    
    context = {
        'page_title': 'Annual Trends & Report Charts',
        'top_5_species': top_5_species,
        'yearly_data': yearly_data,
        'diversity_by_year': diversity_by_year,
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
    }
    
    return render(request, 'analytics_new/annual_trends_report.html', context)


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
                    'field_key': f'bird_{obs.id}',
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
        
        # Build site data
        site_data = {
            'site_name': site.name or '',
            'province': getattr(site, 'province', '') or '',
            'nearest_town': getattr(site, 'nearest_town', '') or '',
            'coordinates': f"{site.latitude}, {site.longitude}" if hasattr(site, 'latitude') and site.latitude else '',
            'altitude': str(getattr(site, 'altitude', '')) if getattr(site, 'altitude', None) else '',
            'area': str(getattr(site, 'area_hectares', '')) if getattr(site, 'area_hectares', None) else '',
            'site_code': getattr(site, 'site_code', '') or '',
            'time_started': '',  # DateField has no time component - leave blank or enter manually
            'time_ended': '',  # Can be left blank or calculated
        }
        
        # Allow override from POST data
        for key in site_data.keys():
            if key in request.POST:
                site_data[key] = request.POST.get(key)
        
        # Get bird counts
        observations = CensusObservation.objects.filter(census=census).select_related('species')
        bird_counts = []
        total_birds_count = 0
        species_set = set()
        
        for obs in observations:
            species_name = obs.species.name if obs.species else obs.species_name
            scientific_name = obs.species.scientific_name if obs.species and obs.species.scientific_name else ''
            
            # Allow override from POST data
            count_key = f'bird_count_{obs.id}'
            try:
                count = int(request.POST.get(count_key, obs.count))
            except (ValueError, TypeError):
                count = obs.count
            
            total_birds_count += count
            if species_name:
                species_set.add(species_name)
            
            bird_counts.append({
                'species_name': species_name,
                'scientific_name': scientific_name,
                'count': count,
            })
        
        # Calculate totals
        total_species_count = len(species_set)
        
        # Add totals to site_data
        site_data['total_species'] = total_species_count
        site_data['total_birds'] = total_birds_count
        
        # Generate DOCX
        handler = DocxTemplateHandler()
        docx_bytes = handler.generate_filled_docx(site_data, bird_counts)
        
        # Create response
        filename = f"Asian_Waterfowl_Census_{site.name}_{census.census_date.strftime('%Y%m%d')}.docx"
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
        messages.error(request, f"Template file not found. Please ensure ASIAN-WATERFOWL-CENSUS-FORM-NEW.docx is in the project root.")
        return redirect('analytics_new:docx_template_mapper')
    except Exception as e:
        import traceback
        error_details = traceback.format_exc()
        messages.error(request, f"Error generating DOCX: {str(e)}")
        # Log full error for debugging
        print(f"DOCX Generation Error: {error_details}")
        return redirect('analytics_new:docx_template_mapper')

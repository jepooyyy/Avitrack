"""
Import/Export Views for Census Data
AGENTS.md §3 File Organization - Separate views file to keep under 500 lines
AGENTS.md §6.1 Security - Role-based access control for data import
"""

from datetime import datetime
from io import BytesIO

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse, JsonResponse
from django.shortcuts import render, redirect
from django.urls import reverse
from django.views.decorators.http import require_http_methods
from django.db.models import Sum, Count, Q
from django.core.paginator import Paginator

from .models import Site, CensusYear, CensusMonth, Census, CensusObservation
from .utils.excel_handler import CensusExcelHandler, ExcelImportError
from apps.fauna.models import Species


@login_required
def census_import_export_hub(request):
    """
    Main hub for import/export operations
    Shows current data statistics and access to import/export functions
    """
    # Get statistics
    # ✅ FIX: Filter out archived items in statistics
    total_sites = Site.objects.filter(status='active', is_archived=False).count()
    total_census = Census.objects.filter(is_archived=False).count()
    total_observations = CensusObservation.objects.filter(is_archived=False).count()
    # ✅ FIX: Use hybrid query for species count
    from django.db.models import Q
    species_with_fk = CensusObservation.objects.filter(is_archived=False).exclude(species__isnull=True).values('species').distinct().count()
    species_without_fk = CensusObservation.objects.filter(is_archived=False, species__isnull=True).values('species_name').distinct().count()
    total_species = species_with_fk + species_without_fk
    
    # Get recent imports (from user activity logs if available)
    recent_activity = []
    
    context = {
        'total_sites': total_sites,
        'total_census': total_census,
        'total_observations': total_observations,
        'total_species': total_species,
        'recent_activity': recent_activity,
    }
    
    return render(request, 'locations/import_export_hub.html', context)


@login_required
def download_import_template(request):
    """
    Download Excel template for census data import
    Generates a formatted Excel file with instructions
    """
    try:
        wb = CensusExcelHandler.generate_template()
        
        # Save to BytesIO
        output = BytesIO()
        wb.save(output)
        output.seek(0)
        
        # Create response
        response = HttpResponse(
            output.read(),
            content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        )
        response['Content-Disposition'] = 'attachment; filename="census_import_template.xlsx"'
        
        return response
        
    except Exception as e:
        messages.error(request, f"Error generating template: {str(e)}")
        return redirect('locations:import_export_hub')


@login_required
@require_http_methods(["GET", "POST"])
def import_census_data(request):
    """
    Import census data from Excel file
    Validates and bulk imports historical census records
    """
    if request.method == 'POST':
        # Check if file was uploaded
        if 'excel_file' not in request.FILES:
            messages.error(request, "Please select an Excel file to upload")
            return redirect('locations:import_census_data')
        
        excel_file = request.FILES['excel_file']
        
        # Validate file extension
        if not excel_file.name.endswith(('.xlsx', '.xls')):
            messages.error(request, "Please upload a valid Excel file (.xlsx or .xls)")
            return redirect('locations:import_census_data')
        
        try:
            # Detect Excel structure first
            structure = CensusExcelHandler.detect_excel_structure(excel_file)
            
            # Preview data first (don't import yet)
            preview_results = CensusExcelHandler.preview_import(excel_file, request.user)
            
            # Store file content as base64 string for session storage
            import base64
            excel_file.seek(0)  # Reset file pointer
            file_content = excel_file.read()
            file_content_b64 = base64.b64encode(file_content).decode('utf-8')
            
            # Store preview results in session (without file object)
            preview_results['file_content_b64'] = file_content_b64
            preview_results['detected_structure'] = structure  # Store detected structure
            preview_results.pop('file_data', None)  # Remove the file object
            
            request.session['import_preview'] = preview_results
            request.session['import_filename'] = excel_file.name
            
            return redirect('locations:import_preview')
            
        except ExcelImportError as e:
            messages.error(request, f"Import failed: {str(e)}")
            return redirect('locations:import_census_data')
        except Exception as e:
            messages.error(request, f"Unexpected error during import: {str(e)}")
            return redirect('locations:import_census_data')
    
    # GET request - show upload form
    from .utils.ai_census_helper import get_ai_helper

    ai = get_ai_helper()
    ai_available = ai.is_available()

    context = {
        'sites_count': Site.objects.filter(status='active', is_archived=False).count(),
        'ai_available': ai_available,
        'species_count': Species.objects.count(),
    }
    return render(request, 'locations/import_census_data.html', context)


@login_required
def import_preview(request):
    """
    Step 2: Show preview of what will be imported
    Allow user to confirm before actually importing
    """
    preview_data = request.session.get('import_preview')
    filename = request.session.get('import_filename', 'Unknown file')
    
    if not preview_data:
        messages.error(request, "No import preview found. Please upload a file first.")
        return redirect('locations:import_census_data')
    
    # Check which sites already exist
    from apps.locations.models import Site
    from datetime import date
    existing_sites = Site.objects.filter(name__in=preview_data.get('sites', [])).values_list('name', flat=True)
    # Data year options: 2021 through current year (2021–present)
    current_year = date.today().year
    import_year_choices = list(range(2021, current_year + 1))
    default_import_year = current_year if current_year >= 2021 else 2021

    context = {
        'preview_data': preview_data,
        'filename': filename,
        'has_errors': len(preview_data.get('errors', [])) > 0,
        'has_warnings': len(preview_data.get('warnings', [])) > 0,
        'existing_sites': existing_sites,
        'import_year_choices': import_year_choices,
        'default_import_year': default_import_year,
    }

    return render(request, 'locations/import_preview.html', context)


@login_required
def confirm_import(request):
    """
    Step 3: Actually import the data after user confirmation
    """
    if request.method != 'POST':
        return redirect('locations:import_census_data')
    
    preview_data = request.session.get('import_preview')
    filename = request.session.get('import_filename', 'Unknown file')
    
    if not preview_data:
        messages.error(request, "No import preview found. Please upload a file first.")
        return redirect('locations:import_census_data')
    
    # Get form data
    import_year = request.POST.get('import_year')
    if not import_year:
        messages.error(request, "Please select a year for the data.")
        return redirect('locations:import_preview')
    
    # Collect site coordinates
    site_coordinates = {}
    for key, value in request.POST.items():
        if key.startswith('site_') and key.endswith('_latitude'):
            site_name = key.replace('site_', '').replace('_latitude', '')
            lat = request.POST.get(f'site_{site_name}_latitude')
            lng = request.POST.get(f'site_{site_name}_longitude')
            if lat and lng:
                site_coordinates[site_name] = f"{lat}, {lng}"
    
    try:
        # Recreate file object from stored base64 content
        import base64
        from django.core.files.uploadedfile import InMemoryUploadedFile
        from io import BytesIO
        
        file_content_b64 = preview_data['file_content_b64']
        file_content = base64.b64decode(file_content_b64.encode('utf-8'))
        file_buffer = BytesIO(file_content)
        
        # Create a new InMemoryUploadedFile object
        recreated_file = InMemoryUploadedFile(
            file_buffer,
            None,
            filename,
            'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
            len(file_content),
            None
        )
        
        # Re-import with actual data creation (pass year and coordinates)
        results = CensusExcelHandler.import_from_excel(recreated_file, request.user, import_year, site_coordinates)
        
        # Show results
        if results['successful'] > 0:
            messages.success(
                request,
                f"Successfully imported {results['successful']} observations! "
                f"Created {results['created_census']} census records and "
                f"{results['created_observations']} observations."
            )
        
        if results['skipped'] > 0:
            messages.warning(
                request,
                f"{results['skipped']} rows were skipped due to errors. "
                f"See details below."
            )
        
        # Store results in session for display
        if results['errors']:
            request.session['import_errors'] = results['errors']
        if results.get('info_messages'):
            request.session['import_info_messages'] = results['info_messages']
        request.session['import_ai_matches'] = results.get('ai_matches', 0)
        request.session['import_created_species'] = results.get('created_species', 0)
        request.session['import_matched_species'] = results.get('matched_species', 0)
        # Store created census IDs for optional revert (only newly created census records)
        request.session['import_created_census_ids'] = [
            str(pk) for pk in results.get('created_census_ids', [])
        ]
        
        # Clear preview data
        request.session.pop('import_preview', None)
        request.session.pop('import_filename', None)

        return redirect('locations:import_results')
        
    except ExcelImportError as e:
        messages.error(request, f"Import failed: {str(e)}")
        return redirect('locations:import_preview')
    except Exception as e:
        messages.error(request, f"Unexpected error during import: {str(e)}")
        return redirect('locations:import_preview')


@login_required
def import_results(request):
    """Display import results with errors if any"""
    errors = request.session.pop('import_errors', [])
    info_messages = request.session.pop('import_info_messages', [])
    ai_matches = request.session.pop('import_ai_matches', 0)
    created_species = request.session.pop('import_created_species', 0)
    matched_species = request.session.pop('import_matched_species', 0)
    # Keep import_created_census_ids in session for revert (read but don't pop)
    created_census_ids = request.session.get('import_created_census_ids', [])
    can_revert = len(created_census_ids) > 0
    revert_census_count = len(created_census_ids)
    revert_url = None
    if can_revert:
        try:
            revert_url = reverse("locations:revert_import")
        except Exception:
            pass

    context = {
        'errors': errors,
        'info_messages': info_messages,
        'has_errors': len(errors) > 0,
        'ai_matches': ai_matches,
        'created_species': created_species,
        'matched_species': matched_species,
        'can_revert': can_revert and revert_url,
        'revert_census_count': revert_census_count,
        'revert_url': revert_url,
    }

    return render(request, 'locations/import_results.html', context)


@login_required
@require_http_methods(["POST"])
def revert_import(request):
    """
    Revert the last import by deleting the census records (and their observations)
    that were created in that import. Only census records created in the session
    are removed; existing censuses that received new observations are not modified.
    """
    created_census_ids = request.session.get('import_created_census_ids', [])
    if not created_census_ids:
        messages.info(request, "No import to revert, or revert was already used.")
        return redirect('locations:import_export_hub')
    try:
        deleted_count, _ = Census.objects.filter(id__in=created_census_ids).delete()
        request.session.pop('import_created_census_ids', None)
        messages.success(
            request,
            f"Import reverted: {deleted_count} census record(s) and their observations were removed."
        )
    except Exception as e:
        messages.error(request, f"Revert failed: {str(e)}")
    return redirect('locations:import_results')


@login_required
def export_census_data(request):
    """
    Export census data to Excel with filters
    Allows filtering by site, year, month, date range
    """
    if request.method == 'POST':
        # Get filter parameters
        filters = {}
        
        if request.POST.get('site_id'):
            filters['site_id'] = request.POST.get('site_id')
        
        if request.POST.get('year'):
            filters['year'] = int(request.POST.get('year'))
        
        if request.POST.get('month'):
            filters['month'] = int(request.POST.get('month'))
        
        if request.POST.get('start_date'):
            filters['start_date'] = datetime.strptime(
                request.POST.get('start_date'), '%Y-%m-%d'
            ).date()
        
        if request.POST.get('end_date'):
            filters['end_date'] = datetime.strptime(
                request.POST.get('end_date'), '%Y-%m-%d'
            ).date()
        
        try:
            # Generate export
            wb = CensusExcelHandler.export_to_excel(filters)
            
            # Save to BytesIO
            output = BytesIO()
            wb.save(output)
            output.seek(0)
            
            # Generate filename
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            filename = f"census_data_export_{timestamp}.xlsx"
            
            # Create response
            response = HttpResponse(
                output.read(),
                content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
            )
            response['Content-Disposition'] = f'attachment; filename="{filename}"'
            
            return response
            
        except Exception as e:
            messages.error(request, f"Error generating export: {str(e)}")
            return redirect('locations:export_census_data')
    
    # GET request - show filter form
    # ✅ FIX: Filter out archived items
    sites = Site.objects.filter(status='active', is_archived=False).order_by('name')
    years = CensusYear.objects.filter(is_archived=False).values_list('year', flat=True).distinct().order_by('-year')
    
    context = {
        'sites': sites,
        'years': years,
        'months': range(1, 13),
    }
    
    return render(request, 'locations/export_census_data.html', context)


@login_required
def census_totals_view(request):
    """
    Aggregated view showing total birds by site, year, and month
    This is the main view for seeing "total number of birds within the site
    that are picked within their respective year and month"
    """
    # Get filter parameters
    selected_site = request.GET.get('site')
    selected_year = request.GET.get('year')
    selected_month = request.GET.get('month')
    
    # ✅ FIX: Build base query - exclude archived items
    observations = CensusObservation.objects.select_related(
        'census__month__year__site',
        'species'
    ).filter(
        is_archived=False,
        census__is_archived=False,
        census__month__is_archived=False,
        census__month__year__is_archived=False,
        census__month__year__site__is_archived=False
    )
    
    # Apply filters
    filters_applied = {}
    if selected_site:
        observations = observations.filter(census__month__year__site_id=selected_site)
        filters_applied['site'] = Site.objects.get(id=selected_site)
    
    if selected_year:
        observations = observations.filter(census__month__year__year=int(selected_year))
        filters_applied['year'] = int(selected_year)
    
    if selected_month:
        observations = observations.filter(census__month__month=int(selected_month))
        filters_applied['month'] = int(selected_month)
    
    # Aggregate totals by site, year, month
    totals = observations.values(
        'census__month__year__site__name',
        'census__month__year__site__id',
        'census__month__year__year',
        'census__month__month'
    ).annotate(
        total_birds=Sum('count'),
        census_count=Count('census', distinct=True)
    ).order_by(
        'census__month__year__site__name',
        '-census__month__year__year',
        'census__month__month'
    )
    
    # ✅ FIX: Calculate species count separately using hybrid query (handles NULL FK)
    from django.db.models import Q
    for total in totals:
        # Get observations for this group
        group_obs = observations.filter(
            census__month__year__site__id=total['census__month__year__site__id'],
            census__month__year__year=total['census__month__year__year'],
            census__month__month=total['census__month__month']
        )
        # Count distinct species by both FK and name
        species_with_fk = group_obs.exclude(species__isnull=True).values('species').distinct().count()
        species_without_fk = group_obs.filter(species__isnull=True).values('species_name').distinct().count()
        total['total_species'] = species_with_fk + species_without_fk
    
    # Pagination
    paginator = Paginator(totals, 25)  # Show 25 records per page
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    # ✅ FIX: Calculate grand totals with hybrid query
    grand_total_birds = observations.aggregate(total=Sum('count'))['total'] or 0
    grand_species_with_fk = observations.exclude(species__isnull=True).values('species').distinct().count()
    grand_species_without_fk = observations.filter(species__isnull=True).values('species_name').distinct().count()
    grand_total_species = grand_species_with_fk + grand_species_without_fk
    grand_total_census = observations.values('census').distinct().count()
    
    # ✅ FIX: Get available filters - exclude archived
    sites = Site.objects.filter(status='active', is_archived=False).order_by('name')
    years = CensusYear.objects.filter(is_archived=False).values_list('year', flat=True).distinct().order_by('-year')
    
    context = {
        'page_obj': page_obj,
        'totals': page_obj,
        'filters_applied': filters_applied,
        'grand_total_birds': grand_total_birds,
        'grand_total_species': grand_total_species,
        'grand_total_census': grand_total_census,
        'sites': sites,
        'years': years,
        'months': [
            {'num': 1, 'name': 'January'},
            {'num': 2, 'name': 'February'},
            {'num': 3, 'name': 'March'},
            {'num': 4, 'name': 'April'},
            {'num': 5, 'name': 'May'},
            {'num': 6, 'name': 'June'},
            {'num': 7, 'name': 'July'},
            {'num': 8, 'name': 'August'},
            {'num': 9, 'name': 'September'},
            {'num': 10, 'name': 'October'},
            {'num': 11, 'name': 'November'},
            {'num': 12, 'name': 'December'},
        ],
        'selected_site': selected_site,
        'selected_year': selected_year,
        'selected_month': selected_month,
    }
    
    return render(request, 'locations/census_totals.html', context)


@login_required
def census_species_breakdown(request):
    """
    Detailed breakdown showing counts per species for selected site/year/month
    """
    # Get filter parameters (required)
    site_id = request.GET.get('site')
    year = request.GET.get('year')
    month = request.GET.get('month')
    
    if not all([site_id, year, month]):
        messages.warning(request, "Please select site, year, and month to view breakdown")
        return redirect('locations:census_totals')
    
    # ✅ FIX: Get observations - filter archived and use hybrid query
    from django.db.models import Q
    
    observations = CensusObservation.objects.filter(
        census__month__year__site_id=site_id,
        census__month__year__year=int(year),
        census__month__month=int(month),
        is_archived=False
    ).select_related('species', 'census')
    
    # ✅ FIX: Aggregate by species - handle both FK and name
    # Get species with FK
    species_totals_fk = observations.exclude(species__isnull=True).values(
        'species__name',
        'species__scientific_name',
        'species__iucn_status'
    ).annotate(
        total_count=Sum('count'),
        observation_count=Count('id')
    )
    
    # Get species without FK (by name)
    species_totals_name = observations.filter(species__isnull=True).values(
        'species_name'
    ).annotate(
        total_count=Sum('count'),
        observation_count=Count('id')
    )
    
    # Merge results
    species_totals_dict = {}
    for item in species_totals_fk:
        name = item.get('species__name')
        if name:
            if name not in species_totals_dict:
                species_totals_dict[name] = {
                    'species__name': name,
                    'species__scientific_name': item.get('species__scientific_name', ''),
                    'species__iucn_status': item.get('species__iucn_status', 'LC'),
                    'total_count': 0,
                    'observation_count': 0
                }
            species_totals_dict[name]['total_count'] += item.get('total_count', 0)
            species_totals_dict[name]['observation_count'] += item.get('observation_count', 0)
    
    for item in species_totals_name:
        name = item.get('species_name')
        if name:
            if name not in species_totals_dict:
                species_totals_dict[name] = {
                    'species__name': name,
                    'species__scientific_name': '',
                    'species__iucn_status': 'LC',
                    'total_count': 0,
                    'observation_count': 0
                }
            species_totals_dict[name]['total_count'] += item.get('total_count', 0)
            species_totals_dict[name]['observation_count'] += item.get('observation_count', 0)
    
    # Sort by total_count descending
    species_totals = sorted(
        species_totals_dict.values(),
        key=lambda x: x['total_count'],
        reverse=True
    )
    
    # Get context info
    site = Site.objects.get(id=site_id)
    month_name = [
        '', 'January', 'February', 'March', 'April', 'May', 'June',
        'July', 'August', 'September', 'October', 'November', 'December'
    ][int(month)]
    
    context = {
        'species_totals': species_totals,
        'site': site,
        'year': year,
        'month': month,
        'month_name': month_name,
        'total_birds': observations.aggregate(total=Sum('count'))['total'] or 0,
        'total_species': len(species_totals),
    }
    
    return render(request, 'locations/census_species_breakdown.html', context)


"""
Dashboard views for weather app
"""

from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.shortcuts import render
from django.utils import timezone

# Removed Django admin dependency - using custom role-based permissions
from apps.locations.models import Site
from .models import FieldWorkSchedule, WeatherAlert, WeatherAPI, WeatherForecast
from apps.common.permissions import permission_required


@permission_required('can_access_weather')
def dashboard(request):
    """Weather dashboard with forecasts and optimization"""
    # Get all active sites
    sites = Site.objects.filter(status="active").order_by("name")

    # Get recent forecasts with pagination
    recent_forecasts_query = WeatherForecast.objects.select_related("site").filter(
        forecast_date__gte=timezone.now().date()
    ).order_by("forecast_date", "forecast_time")
    
    recent_paginator = Paginator(recent_forecasts_query, 5)
    recent_page = request.GET.get('recent_page', 1)
    recent_forecasts = recent_paginator.get_page(recent_page)

    # Get historical forecasts with pagination
    historical_forecasts_query = WeatherForecast.objects.select_related("site").filter(
        forecast_date__lt=timezone.now().date()
    ).order_by("-forecast_date", "-forecast_time")
    
    historical_paginator = Paginator(historical_forecasts_query, 5)
    historical_page = request.GET.get('historical_page', 1)
    historical_forecasts = historical_paginator.get_page(historical_page)

    # Get active alerts condensed by day
    from django.db.models import Count, Min, Max
    from collections import defaultdict
    
    active_alerts_raw = WeatherAlert.objects.filter(
        valid_from__lte=timezone.now(), valid_until__gte=timezone.now()
    ).prefetch_related("sites").order_by("-severity", "-issued_at")
    
    # Group alerts by date and create daily summaries
    alerts_by_date = defaultdict(lambda: {
        'date': None,
        'alerts': [],
        'severity_counts': {'CRITICAL': 0, 'HIGH': 0, 'MEDIUM': 0, 'LOW': 0},
        'sites': set(),
        'alert_types': set(),
        'earliest_time': None,
        'latest_time': None
    })
    
    for alert in active_alerts_raw:
        alert_date = alert.valid_from.date()
        alerts_by_date[alert_date]['date'] = alert_date
        alerts_by_date[alert_date]['alerts'].append(alert)
        alerts_by_date[alert_date]['severity_counts'][alert.severity] += 1
        alerts_by_date[alert_date]['sites'].update(alert.sites.all())
        alerts_by_date[alert_date]['alert_types'].add(alert.get_alert_type_display())
        
        if alerts_by_date[alert_date]['earliest_time'] is None or alert.valid_from.time() < alerts_by_date[alert_date]['earliest_time']:
            alerts_by_date[alert_date]['earliest_time'] = alert.valid_from.time()
        if alerts_by_date[alert_date]['latest_time'] is None or alert.valid_until.time() > alerts_by_date[alert_date]['latest_time']:
            alerts_by_date[alert_date]['latest_time'] = alert.valid_until.time()
    
    # Convert to list and sort by date
    active_alerts_summary = []
    for date_key in sorted(alerts_by_date.keys()):
        summary = alerts_by_date[date_key]
        summary['sites'] = list(summary['sites'])
        summary['alert_types'] = list(summary['alert_types'])
        active_alerts_summary.append(summary)
    
    # Paginate the daily summaries
    active_alerts_paginator = Paginator(active_alerts_summary, 1)  # Show 1 day per page
    active_alerts_page = request.GET.get('alerts_page', 1)
    active_alerts = active_alerts_paginator.get_page(active_alerts_page)

    # Get upcoming field work schedules
    upcoming_schedules = (
        FieldWorkSchedule.objects.select_related("site", "supervisor", "created_by")
        .filter(planned_date__gte=timezone.now().date())
        .order_by("planned_date", "planned_start_time")[:5]
    )

    context = {
        "sites": sites,
        "recent_forecasts": recent_forecasts,
        "historical_forecasts": historical_forecasts,
        "active_alerts": active_alerts,
        "upcoming_schedules": upcoming_schedules,
        "weather_apis": WeatherAPI.choices,
    }

    return render(request, "weather/dashboard.html", context)

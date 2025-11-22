"""
URL configuration for the new focused analytics app
"""

from django.urls import path

from . import views

app_name = "analytics_new"

urlpatterns = [
    # Main dashboard
    path("", views.dashboard_view, name="dashboard"),
    path("dashboard/", views.dashboard_view, name="dashboard"),

    # Species analytics
    path("species/", views.species_analytics_view, name="species_analytics"),

    # Site analytics
    path("sites/", views.site_analytics_view, name="site_analytics"),

    # Census records
    path("census/", views.census_records_view, name="census_records"),
    path("census/verify/<uuid:record_id>/", views.verify_census_record, name="verify_census_record"),

    # Population trends
    path("trends/", views.population_trends_view, name="population_trends"),
    
    # Annual trends & report charts
    path("annual-trends/", views.annual_trends_report_view, name="annual_trends_report"),

    # Report generation
    path("reports/", views.report_generator_view, name="report_generator"),
    
    # DOCX template mapper (more specific patterns must come before generic UUID pattern)
    path("reports/docx-template/", views.docx_template_mapper_view, name="docx_template_mapper"),
    path("reports/docx-template/generate/", views.generate_docx_report, name="generate_docx_report"),
    
    # Generic report detail pattern (must come after specific patterns)
    path("reports/<uuid:report_id>/", views.report_detail_view, name="report_detail"),
]


















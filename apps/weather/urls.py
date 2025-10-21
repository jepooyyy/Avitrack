from django.urls import path

from . import views, api_views

app_name = "weather"

urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path("fetch/", api_views.fetch_weather, name="fetch_weather"),
    path("cached/", api_views.get_cached_weather, name="get_cached_weather"),
    path("optimize/", api_views.optimize_field_work, name="optimize_field_work"),
    path("best-days/", api_views.best_days, name="best_days"),
    path("daily-summary/", api_views.daily_summary, name="daily_summary"),
    path("forecast/", views.forecast_view, name="forecast"),
    path("forecast/<uuid:site_id>/", views.forecast_view, name="site_forecast"),
    path("schedule/", views.schedule_view, name="schedule"),
    path("schedule/create/", views.create_schedule, name="create_schedule"),
    path("alerts/", views.alerts_view, name="alerts"),
]

"""
URL configuration for avicast_project project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/4.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""

from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.contrib.auth import views as auth_views
from django.shortcuts import redirect
from django.urls import include, path
from django.views.generic import TemplateView, RedirectView
from apps.common.views.simple_qr import SimpleQRCodeView, ServerStatusView
# from django_ratelimit.decorators import ratelimit  # Temporarily disabled
# from apps.users.admin_index import custom_admin_index  # REMOVED - No longer using Django admin




# @ratelimit(key='ip', rate='5/m', method='POST', block=True)  # Temporarily disabled
def custom_login_redirect(request):
    """Custom login view that redirects to Analytics Dashboard (system home)"""
    if request.user.is_authenticated:
        # Analytics Dashboard is the system homepage for all authenticated users
        return redirect("analytics_new:dashboard")
    return auth_views.LoginView.as_view(template_name="registration/login.html")(request)


def home_redirect(request):
    """
    Dedicated home endpoint for breadcrumbs/navigation.

    Requirements:
    - Logged-in users should land on the analytics dashboard.
    - Anonymous users should go to the main login page.
    """
    if request.user.is_authenticated:
        return redirect("analytics_new:dashboard")
    return redirect("main_login")


urlpatterns = [
    # Main entry point - login form
    path("", custom_login_redirect, name="main_login"),
    # QR code solution - optional access
    path("qr/", SimpleQRCodeView.as_view(), name="simple_qr"),
    # Home breadcrumb should land on analytics dashboard
    path("home/", home_redirect, name="home"),
    # Server status endpoint
    path("status/", ServerStatusView.as_view(), name="server_status"),
    # Admin and authentication
    path("admin/", RedirectView.as_view(url='/admin-system/', permanent=False)),  # Redirect old admin to custom admin
    path("login/", custom_login_redirect, name="login"),
    path("logout/", auth_views.LogoutView.as_view(next_page="main_login"), name="logout"),
    # App URLs
    path("users/", include("apps.users.urls", namespace="users")),
    path("fauna/", include("apps.fauna.urls", namespace="fauna")),
    path("admin-system/", include("apps.admin_system.urls", namespace="admin_system")),
    path("locations/", include("apps.locations.urls", namespace="locations")),
    # Analytics URLs
    path("analytics/", include("apps.analytics_new.urls", namespace="analytics_new")),
    path("image-processing/", include("apps.image_processing.urls", namespace="image_processing")),
    path("weather/", include("apps.weather.urls", namespace="weather")),
    path("system-logs/", include("apps.users.urls", namespace="system_logs")),
]

# Serve media files in development
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

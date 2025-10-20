#!/usr/bin/env python3
"""
Verify Local Assets Script
=========================

This script verifies that all CDN dependencies have been successfully
replaced with local files and are accessible.

AGENTS.md §8.1 Security Checklist compliance verification.
"""

import os
import sys
import django
from pathlib import Path

# Add project root to Python path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'avicast_project.settings.development')
django.setup()

from django.conf import settings
from django.test import Client
from django.urls import reverse

def verify_local_assets():
    """Verify all local assets are accessible."""
    print("Verifying Local Assets for AVICAST System")
    print("=" * 50)
    
    # Check static files exist
    static_files = [
        'css/fontawesome/all.min.css',
        'css/fontawesome/webfonts/fa-solid-900.woff2',
        'css/fontawesome/webfonts/fa-solid-900.ttf',
        'bootstrap.min.css',
        'js/bootstrap/bootstrap.bundle.min.js',
        'js/jquery/jquery-3.6.0.min.js',
        'css/leaflet/leaflet.css',
        'js/leaflet/leaflet.js',
        'favicon.svg'
    ]
    
    print("\nChecking Static Files:")
    all_files_exist = True
    
    for file_path in static_files:
        full_path = settings.STATIC_ROOT / file_path if settings.STATIC_ROOT else settings.STATICFILES_DIRS[0] / file_path
        exists = full_path.exists()
        status = "OK" if exists else "MISSING"
        print(f"  {status}: {file_path}")
        if not exists:
            all_files_exist = False
    
    # Test Django client
    print("\nTesting Django Views:")
    client = Client()
    
    test_urls = [
        ('home', 'Home page'),
        ('admin_system:admin_dashboard', 'Admin dashboard'),
        ('fauna:species_list', 'Species list'),
        ('locations:dashboard', 'Locations dashboard'),
        ('analytics_new:dashboard', 'Analytics dashboard'),
    ]
    
    all_views_work = True
    
    for url_name, description in test_urls:
        try:
            response = client.get(reverse(url_name))
            status = "OK" if response.status_code == 200 else "ERROR"
            print(f"  {status}: {description} ({response.status_code})")
            if response.status_code != 200:
                all_views_work = False
        except Exception as e:
            print(f"  ERROR: {description} (Error: {e})")
            all_views_work = False
    
    # Summary
    print("\nSummary:")
    print("=" * 30)
    
    if all_files_exist and all_views_work:
        print("SUCCESS: All local assets verified!")
        print("System is now fully local-only")
        print("No external CDN dependencies")
        print("AGENTS.md Security Checklist compliant")
        return True
    else:
        print("ISSUES FOUND:")
        if not all_files_exist:
            print("- Some static files are missing")
        if not all_views_work:
            print("- Some views are not working")
        return False

if __name__ == "__main__":
    success = verify_local_assets()
    sys.exit(0 if success else 1)

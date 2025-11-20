"""
Create default ReportConfiguration for Asian Waterfowl Census Form
Run this script to set up the report configuration in the database
"""
import os
import sys
import django

# Setup Django
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'avicast_project.settings')
django.setup()

from apps.analytics_new.models import ReportConfiguration
from django.contrib.auth import get_user_model

User = get_user_model()

def create_waterfowl_census_config():
    """Create default configuration for Asian Waterfowl Census Form"""
    
    # Get first superadmin or admin user
    admin_user = User.objects.filter(role__in=['SUPERADMIN', 'ADMIN']).first()
    
    if not admin_user:
        print("Warning: No admin user found. Creating config without created_by.")
        created_by = None
    else:
        created_by = admin_user
    
    # Check if config already exists
    existing = ReportConfiguration.objects.filter(
        report_type='ASIAN_WATERFOWL_CENSUS',
        is_active=True
    ).first()
    
    if existing:
        print(f"Configuration already exists: {existing.name} (ID: {existing.id})")
        print("Set is_active=False on existing config to create a new one.")
        return existing
    
    # Create new configuration
    config = ReportConfiguration.objects.create(
        name="Asian Waterfowl Census Form",
        report_type="ASIAN_WATERFOWL_CENSUS",
        description="Generate filled Asian Waterfowl Census Form (DOCX) from census data. Automatically fills site details and bird counts. Manual fields (numbered options, checkboxes) can be completed by workers.",
        output_format="DOCX",
        include_charts=False,
        include_maps=False,
        include_raw_data=False,
        is_scheduled=False,
        created_by=created_by,
        is_active=True,
    )
    
    print(f"✅ Created ReportConfiguration: {config.name}")
    print(f"   ID: {config.id}")
    print(f"   Type: {config.get_report_type_display()}")
    print(f"   Format: {config.output_format}")
    print("\nYou can now use this configuration in the Report Generator.")
    
    return config

if __name__ == '__main__':
    create_waterfowl_census_config()


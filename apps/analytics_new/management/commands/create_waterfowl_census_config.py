"""
Django management command to create default ReportConfiguration for Asian Waterfowl Census Form
Usage: python manage.py create_waterfowl_census_config
"""
from django.core.management.base import BaseCommand
from apps.analytics_new.models import ReportConfiguration
from django.contrib.auth import get_user_model

User = get_user_model()


class Command(BaseCommand):
    help = 'Create default ReportConfiguration for Asian Waterfowl Census Form'

    def handle(self, *args, **options):
        # Get first superadmin or admin user
        admin_user = User.objects.filter(role__in=['SUPERADMIN', 'ADMIN']).first()
        
        if not admin_user:
            self.stdout.write(self.style.WARNING('No admin user found. Creating config without created_by.'))
            created_by = None
        else:
            created_by = admin_user
        
        # Check if config already exists
        existing = ReportConfiguration.objects.filter(
            report_type='ASIAN_WATERFOWL_CENSUS',
            is_active=True
        ).first()
        
        if existing:
            self.stdout.write(
                self.style.WARNING(
                    f'Configuration already exists: {existing.name} (ID: {existing.id})\n'
                    'Set is_active=False on existing config to create a new one.'
                )
            )
            return
        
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
        
        self.stdout.write(
            self.style.SUCCESS(
                f'Created ReportConfiguration: {config.name}\n'
                f'   ID: {config.id}\n'
                f'   Type: {config.get_report_type_display()}\n'
                f'   Format: {config.output_format}\n\n'
                'You can now use this configuration in the Report Generator.'
            )
        )


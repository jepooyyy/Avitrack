"""
Django management command to display timezone information
"""

from django.core.management.base import BaseCommand
from django.conf import settings
from django.utils import timezone
from apps.common.timezone_detection import get_timezone_info
from datetime import datetime


class Command(BaseCommand):
    help = 'Display current timezone configuration and information'

    def handle(self, *args, **options):
        self.stdout.write(self.style.SUCCESS("=" * 60))
        self.stdout.write(self.style.SUCCESS("AVITRACK TIMEZONE INFORMATION"))
        self.stdout.write(self.style.SUCCESS("=" * 60))
        
        # Django settings
        self.stdout.write(f"\nDjango Configuration:")
        self.stdout.write(f"  TIME_ZONE setting: {settings.TIME_ZONE}")
        self.stdout.write(f"  USE_TZ setting: {settings.USE_TZ}")
        
        # Current Django timezone
        self.stdout.write(f"\nCurrent Django Timezone:")
        self.stdout.write(f"  Active timezone: {timezone.get_current_timezone()}")
        self.stdout.write(f"  Current time: {timezone.now()}")
        self.stdout.write(f"  UTC time: {timezone.now().utcnow()}")
        
        # System detection
        self.stdout.write(f"\nSystem Detection:")
        info = get_timezone_info()
        for key, value in info.items():
            self.stdout.write(f"  {key.replace('_', ' ').title()}: {value}")
        
        # Test timezone conversion
        self.stdout.write(f"\nTimezone Conversion Test:")
        now = timezone.now()
        self.stdout.write(f"  Django now(): {now}")
        self.stdout.write(f"  Local format: {now.strftime('%Y-%m-%d %H:%M:%S %Z')}")
        self.stdout.write(f"  ISO format: {now.isoformat()}")
        
        self.stdout.write(self.style.SUCCESS("\n" + "=" * 60))

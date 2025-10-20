"""
Template tags for timezone-aware time display
"""

from django import template
from django.utils import timezone
from datetime import datetime

register = template.Library()


@register.filter
def local_time(value):
    """
    Convert a datetime to local timezone and format it nicely
    Usage: {{ some_datetime|local_time }}
    """
    if not value:
        return ""
    
    try:
        # Convert to local timezone
        local_dt = timezone.localtime(value)
        return local_dt.strftime('%Y-%m-%d %H:%M:%S %Z')
    except Exception:
        return str(value)


@register.filter
def local_date(value):
    """
    Convert a datetime to local timezone and format as date only
    Usage: {{ some_datetime|local_date }}
    """
    if not value:
        return ""
    
    try:
        local_dt = timezone.localtime(value)
        return local_dt.strftime('%Y-%m-%d')
    except Exception:
        return str(value)


@register.filter
def local_time_only(value):
    """
    Convert a datetime to local timezone and format as time only
    Usage: {{ some_datetime|local_time_only }}
    """
    if not value:
        return ""
    
    try:
        local_dt = timezone.localtime(value)
        return local_dt.strftime('%H:%M:%S')
    except Exception:
        return str(value)


@register.simple_tag
def current_timezone():
    """
    Get the current timezone name
    Usage: {% current_timezone %}
    """
    return timezone.get_current_timezone()


@register.simple_tag
def current_local_time():
    """
    Get current local time
    Usage: {% current_local_time %}
    """
    return timezone.localtime(timezone.now()).strftime('%Y-%m-%d %H:%M:%S %Z')

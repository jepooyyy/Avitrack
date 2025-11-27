import logging
from datetime import datetime, timedelta
from typing import List, Dict, Any

import pytz
from django.utils import timezone

from apps.locations.models import Site
from .models import WeatherAlert, WeatherForecast

logger = logging.getLogger(__name__)


class FieldworkWeatherAlertService:
    """Service for creating practical weather alerts focused on fieldwork safety and planning."""
    
    # Fieldwork hours (5:30 AM to 5:30 PM) - alerts only generated during these hours
    FIELDWORK_START_HOUR = 5
    FIELDWORK_START_MINUTE = 30
    FIELDWORK_END_HOUR = 17
    FIELDWORK_END_MINUTE = 30
    
    # Fieldwork-focused thresholds
    FIELDWORK_THRESHOLDS = {
        'temperature': {
            'extreme_high': 35.0,  # Dangerous heat
            'high': 32.0,         # Uncomfortable heat
            'low': 15.0,          # Cold conditions
            'extreme_low': 10.0,  # Dangerous cold
        },
        'wind': {
            'moderate': 20.0,     # Noticeable wind
            'high': 30.0,         # Equipment concerns
            'dangerous': 40.0,    # Safety risk
        },
        'precipitation': {
            'light': 1.0,         # Light rain
            'moderate': 5.0,      # Moderate rain
            'heavy': 10.0,        # Heavy rain
            'extreme': 20.0,      # Extreme rain
        },
        'visibility': {
            'reduced': 8.0,       # Reduced visibility
            'poor': 5.0,          # Poor visibility
            'dangerous': 2.0,     # Dangerous visibility
        },
        'humidity': {
            'high': 85,           # High humidity
            'extreme': 95,        # Extreme humidity
        }
    }
    
    # Weather condition priorities for fieldwork
    WEATHER_CONDITION_PRIORITY = {
        'STORMY': {'severity': 'CRITICAL', 'fieldwork_impact': 'AVOID - Dangerous conditions'},
        'RAINY': {'severity': 'HIGH', 'fieldwork_impact': 'POSTPONE - Equipment damage risk'},
        'FOGGY': {'severity': 'HIGH', 'fieldwork_impact': 'CAUTION - Navigation hazards'},
        'WINDY': {'severity': 'MEDIUM', 'fieldwork_impact': 'SECURE EQUIPMENT - Wind damage risk'},
        'CLOUDY': {'severity': 'LOW', 'fieldwork_impact': 'GOOD CONDITIONS - Comfortable working conditions'},
        'CLEAR': {'severity': 'LOW', 'fieldwork_impact': 'EXCELLENT CONDITIONS - Full visibility'},
    }

    def _is_fieldwork_time(self, dt_obj: datetime) -> bool:
        """
        Check if datetime is within fieldwork hours (5:30 AM - 5:30 PM) in LOCAL time.
        Returns False for nighttime hours when fieldwork doesn't occur.
        """
        # Convert to timezone-aware datetime if naive
        if timezone.is_naive(dt_obj):
            dt_obj = timezone.make_aware(dt_obj)
        
        # Convert to local timezone before checking hour
        local_dt = timezone.localtime(dt_obj)
        
        hour = local_dt.hour
        minute = local_dt.minute
        
        # Calculate time in minutes since midnight for easier comparison
        time_minutes = hour * 60 + minute
        start_minutes = self.FIELDWORK_START_HOUR * 60 + self.FIELDWORK_START_MINUTE  # 5:30 AM
        end_minutes = self.FIELDWORK_END_HOUR * 60 + self.FIELDWORK_END_MINUTE  # 5:30 PM
        
        # Fieldwork hours: 5:30 AM (330 minutes) to 5:30 PM (1050 minutes) LOCAL TIME
        return start_minutes <= time_minutes < end_minutes

    def create_fieldwork_alerts(self, site: Site, forecast_data: List[dict]) -> List[WeatherAlert]:
        """
        Create practical fieldwork-focused weather alerts
        Only generates alerts during fieldwork hours (5:30 AM - 5:30 PM)
        """
        alerts = []
        
        for item in forecast_data:
            try:
                # Parse datetime
                dt_str = item.get('datetime', '')
                if 'T' in dt_str:
                    # Handle ISO format with timezone
                    dt_str_clean = dt_str.replace('Z', '+00:00')
                    try:
                        dt_obj = datetime.fromisoformat(dt_str_clean)
                    except ValueError:
                        dt_obj = datetime.fromisoformat(dt_str_clean.replace('+00:00', ''))
                        dt_obj = timezone.make_aware(dt_obj, pytz.UTC)
                else:
                    # Handle date-only or date-time format
                    dt_obj = datetime.fromisoformat(dt_str)
                
                # Ensure timezone-aware (assume UTC if naive)
                if timezone.is_naive(dt_obj):
                    dt_obj = timezone.make_aware(dt_obj, pytz.UTC)
                
                # Skip nighttime hours (5:30 PM - 5:30 AM) - no fieldwork during darkness
                # Check uses LOCAL timezone
                if not self._is_fieldwork_time(dt_obj):
                    local_dt = timezone.localtime(dt_obj)
                    logger.info(f"⏰ Skipping alert creation for {local_dt.strftime('%Y-%m-%d %H:%M')} (local time) - outside fieldwork hours (5:30 AM - 5:30 PM)")
                    continue
                
                # Extract weather data
                temperature = item.get('temperature')
                wind_speed = item.get('wind_speed')
                precipitation = item.get('precipitation', 0)
                visibility = item.get('visibility')
                humidity = item.get('humidity')
                weather_condition = item.get('weather_condition', 'UNKNOWN')
                
                # Create alerts based on fieldwork priorities
                alerts.extend(self._analyze_fieldwork_conditions(
                    site, dt_obj, temperature, wind_speed, precipitation, 
                    visibility, humidity, weather_condition
                ))
                
            except (ValueError, TypeError) as e:
                logger.warning(f"Error processing forecast item: {e}")
                continue
        
        return alerts

    def _analyze_fieldwork_conditions(self, site: Site, dt_obj: datetime, 
                                    temperature: float, wind_speed: float, 
                                    precipitation: float, visibility: float, 
                                    humidity: float, weather_condition: str) -> List[WeatherAlert]:
        """Analyze weather conditions for fieldwork impact"""
        alerts = []
        
        # Priority 1: Weather condition alerts (most important for fieldwork)
        if weather_condition in self.WEATHER_CONDITION_PRIORITY:
            condition_info = self.WEATHER_CONDITION_PRIORITY[weather_condition]
            alerts.append(self._create_fieldwork_condition_alert(
                site, dt_obj, weather_condition, condition_info
            ))
        
        # Priority 2: Temperature alerts
        if temperature is not None:
            temp_alerts = self._analyze_temperature_impact(site, dt_obj, temperature)
            alerts.extend(temp_alerts)
        
        # Priority 3: Wind alerts
        if wind_speed is not None:
            wind_alerts = self._analyze_wind_impact(site, dt_obj, wind_speed)
            alerts.extend(wind_alerts)
        
        # Priority 4: Precipitation alerts
        if precipitation > 0:
            precip_alerts = self._analyze_precipitation_impact(site, dt_obj, precipitation)
            alerts.extend(precip_alerts)
        
        # Priority 5: Visibility alerts
        if visibility is not None:
            vis_alerts = self._analyze_visibility_impact(site, dt_obj, visibility)
            alerts.extend(vis_alerts)
        
        return alerts

    def _create_fieldwork_condition_alert(self, site: Site, dt_obj: datetime, 
                                        weather_condition: str, condition_info: dict) -> WeatherAlert:
        """Create weather condition alert with fieldwork focus"""
        
        # Get site location info
        location_info = self._get_location_info(site)
        
        # Create detailed title
        title = f"{weather_condition.title()} Weather Alert - {site.name}"
        
        # Create detailed description with fieldwork advice
        description = self._create_fieldwork_description(
            weather_condition, condition_info, dt_obj, location_info
        )
        
        alert = WeatherAlert.objects.create(
            title=title,
            description=description,
            alert_type=WeatherAlert.AlertType.WEATHER,
            severity=getattr(WeatherAlert.AlertSeverity, condition_info['severity']),
            valid_from=dt_obj - timedelta(hours=1),
            valid_until=dt_obj + timedelta(hours=8),  # Longer validity for fieldwork planning
            source="AVICAST Fieldwork Safety System"
        )
        # Link alert to site
        alert.sites.add(site)
        return alert

    def _create_fieldwork_description(self, weather_condition: str, condition_info: dict, 
                                    dt_obj: datetime, location_info: str) -> str:
        """Create detailed fieldwork-focused description"""
        
        date_str = dt_obj.strftime('%B %d, %Y')
        time_str = dt_obj.strftime('%I:%M %p')
        
        # Check if it's nighttime (6 PM - 6 AM, approximately)
        hour = dt_obj.hour
        is_nighttime = hour >= 18 or hour < 6
        
        description = f"FIELDWORK ALERT for {date_str} at {time_str} in {location_info}.\n\n"
        description += f"WEATHER CONDITION: {weather_condition.title()}\n"
        description += f"FIELDWORK IMPACT: {condition_info['fieldwork_impact']}\n\n"
        
        # Add specific fieldwork advice based on condition
        if weather_condition == 'STORMY':
            description += "SAFETY RECOMMENDATIONS:\n"
            description += "• AVOID all fieldwork activities\n"
            description += "• Secure all equipment and materials\n"
            description += "• Monitor weather updates closely\n"
            description += "• Consider postponing until conditions improve\n"
        elif weather_condition == 'RAINY':
            description += "FIELDWORK RECOMMENDATIONS:\n"
            description += "• Postpone fieldwork if possible\n"
            description += "• Use waterproof equipment covers\n"
            description += "• Avoid electrical equipment in wet conditions\n"
            description += "• Ensure proper rain gear for team members\n"
        elif weather_condition == 'FOGGY':
            description += "NAVIGATION SAFETY:\n"
            description += "• Use GPS and compass for navigation\n"
            description += "• Travel in pairs or groups\n"
            description += "• Mark survey points clearly\n"
            description += "• Exercise extreme caution with equipment\n"
            if is_nighttime:
                description += "• Extra caution needed: Nighttime visibility reduced\n"
        elif weather_condition == 'WINDY':
            description += "EQUIPMENT SAFETY:\n"
            description += "• Secure all lightweight equipment\n"
            description += "• Use wind-resistant camera mounts\n"
            description += "• Be cautious with tall equipment\n"
            description += "• Monitor wind speed changes\n"
        elif weather_condition == 'CLOUDY':
            if is_nighttime:
                description += "OPTIMAL CONDITIONS (Nighttime):\n"
                description += "• Comfortable working conditions\n"
                description += "• Good visibility for observations\n"
                description += "• Suitable for nighttime fieldwork activities\n"
            else:
                description += "OPTIMAL CONDITIONS:\n"
                description += "• Excellent lighting for photography\n"
                description += "• Reduced sun exposure risk\n"
                description += "• Comfortable working conditions\n"
                description += "• Good visibility for observations\n"
        elif weather_condition == 'CLEAR':
            if is_nighttime:
                description += "OPTIMAL CONDITIONS (Nighttime):\n"
                description += "• Clear skies - excellent for stargazing/astronomical observations\n"
                description += "• Good visibility for nighttime fieldwork\n"
                description += "• Comfortable working conditions\n"
            else:
                description += "OPTIMAL CONDITIONS:\n"
                description += "• Excellent visibility for observations\n"
                description += "• Full daylight for photography\n"
                description += "• Ideal conditions for fieldwork\n"
                description += "• Monitor sun protection needs\n"
        
        description += f"\nAlert valid until: {(dt_obj + timedelta(hours=8)).strftime('%B %d, %Y at %I:%M %p')}"
        
        return description

    def _analyze_temperature_impact(self, site: Site, dt_obj: datetime, temperature: float) -> List[WeatherAlert]:
        """Analyze temperature impact on fieldwork"""
        alerts = []
        thresholds = self.FIELDWORK_THRESHOLDS['temperature']
        
        if temperature >= thresholds['extreme_high']:
            alerts.append(self._create_temperature_alert(
                site, dt_obj, temperature, 'extreme_high', 'CRITICAL',
                'HEAT DANGER - Avoid fieldwork, risk of heat stroke'
            ))
        elif temperature >= thresholds['high']:
            alerts.append(self._create_temperature_alert(
                site, dt_obj, temperature, 'high', 'HIGH',
                'HIGH TEMPERATURE - Frequent breaks, extra hydration needed'
            ))
        elif temperature <= thresholds['extreme_low']:
            alerts.append(self._create_temperature_alert(
                site, dt_obj, temperature, 'extreme_low', 'HIGH',
                'COLD DANGER - Warm clothing essential, monitor for hypothermia'
            ))
        elif temperature <= thresholds['low']:
            alerts.append(self._create_temperature_alert(
                site, dt_obj, temperature, 'low', 'MEDIUM',
                'COLD CONDITIONS - Dress warmly, consider shorter work periods'
            ))
        
        return alerts

    def _analyze_wind_impact(self, site: Site, dt_obj: datetime, wind_speed: float) -> List[WeatherAlert]:
        """Analyze wind impact on fieldwork"""
        alerts = []
        thresholds = self.FIELDWORK_THRESHOLDS['wind']
        
        if wind_speed >= thresholds['dangerous']:
            alerts.append(self._create_wind_alert(
                site, dt_obj, wind_speed, 'CRITICAL',
                'DANGEROUS WINDS - Avoid fieldwork, equipment damage risk'
            ))
        elif wind_speed >= thresholds['high']:
            alerts.append(self._create_wind_alert(
                site, dt_obj, wind_speed, 'HIGH',
                'HIGH WINDS - Secure all equipment, use wind-resistant gear'
            ))
        elif wind_speed >= thresholds['moderate']:
            alerts.append(self._create_wind_alert(
                site, dt_obj, wind_speed, 'MEDIUM',
                'MODERATE WINDS - Monitor equipment, consider wind direction'
            ))
        
        return alerts

    def _analyze_precipitation_impact(self, site: Site, dt_obj: datetime, precipitation: float) -> List[WeatherAlert]:
        """Analyze precipitation impact on fieldwork"""
        alerts = []
        thresholds = self.FIELDWORK_THRESHOLDS['precipitation']
        
        if precipitation >= thresholds['extreme']:
            alerts.append(self._create_precipitation_alert(
                site, dt_obj, precipitation, 'CRITICAL',
                'EXTREME RAIN - AVOID fieldwork, flooding risk'
            ))
        elif precipitation >= thresholds['heavy']:
            alerts.append(self._create_precipitation_alert(
                site, dt_obj, precipitation, 'HIGH',
                'HEAVY RAIN - Postpone fieldwork, equipment damage risk'
            ))
        elif precipitation >= thresholds['moderate']:
            alerts.append(self._create_precipitation_alert(
                site, dt_obj, precipitation, 'MEDIUM',
                'MODERATE RAIN - Use waterproof gear, consider postponing'
            ))
        elif precipitation >= thresholds['light']:
            alerts.append(self._create_precipitation_alert(
                site, dt_obj, precipitation, 'LOW',
                'LIGHT RAIN - Bring rain gear, monitor conditions'
            ))
        
        return alerts

    def _analyze_visibility_impact(self, site: Site, dt_obj: datetime, visibility: float) -> List[WeatherAlert]:
        """Analyze visibility impact on fieldwork"""
        alerts = []
        thresholds = self.FIELDWORK_THRESHOLDS['visibility']
        
        if visibility <= thresholds['dangerous']:
            alerts.append(self._create_visibility_alert(
                site, dt_obj, visibility, 'CRITICAL',
                'DANGEROUS VISIBILITY - Avoid fieldwork, navigation hazard'
            ))
        elif visibility <= thresholds['poor']:
            alerts.append(self._create_visibility_alert(
                site, dt_obj, visibility, 'HIGH',
                'POOR VISIBILITY - Use GPS navigation, travel in groups'
            ))
        elif visibility <= thresholds['reduced']:
            alerts.append(self._create_visibility_alert(
                site, dt_obj, visibility, 'MEDIUM',
                'REDUCED VISIBILITY - Exercise caution, mark survey points clearly'
            ))
        
        return alerts

    def _get_location_info(self, site: Site) -> str:
        """Get detailed location information for the site"""
        location_parts = []
        
        if site.name:
            location_parts.append(site.name)
        
        # Add more location details if available
        if hasattr(site, 'region') and site.region:
            location_parts.append(site.region)
        elif hasattr(site, 'province') and site.province:
            location_parts.append(site.province)
        
        if hasattr(site, 'country') and site.country:
            location_parts.append(site.country)
        
        return ', '.join(location_parts) if location_parts else 'Monitoring Site'

    def _create_temperature_alert(self, site: Site, dt_obj: datetime, temperature: float, 
                                 temp_type: str, severity: str, impact: str) -> WeatherAlert:
        """Create temperature alert"""
        location_info = self._get_location_info(site)
        date_str = dt_obj.strftime('%B %d, %Y')
        time_str = dt_obj.strftime('%I:%M %p')
        
        title = f"Temperature Alert - {site.name} ({temperature}°C)"
        description = f"FIELDWORK TEMPERATURE ALERT for {date_str} at {time_str} in {location_info}.\n\n"
        description += f"TEMPERATURE: {temperature}°C\n"
        description += f"FIELDWORK IMPACT: {impact}\n\n"
        description += f"Alert valid until: {(dt_obj + timedelta(hours=6)).strftime('%B %d, %Y at %I:%M %p')}"
        
        alert = WeatherAlert.objects.create(
            title=title,
            description=description,
            alert_type=WeatherAlert.AlertType.WEATHER,
            severity=getattr(WeatherAlert.AlertSeverity, severity),
            valid_from=dt_obj - timedelta(hours=1),
            valid_until=dt_obj + timedelta(hours=6),
            source="AVICAST Fieldwork Safety System"
        )
        alert.sites.add(site)
        return alert

    def _create_wind_alert(self, site: Site, dt_obj: datetime, wind_speed: float, 
                          severity: str, impact: str) -> WeatherAlert:
        """Create wind alert"""
        location_info = self._get_location_info(site)
        date_str = dt_obj.strftime('%B %d, %Y')
        time_str = dt_obj.strftime('%I:%M %p')
        
        title = f"Wind Alert - {site.name} ({wind_speed} km/h)"
        description = f"FIELDWORK WIND ALERT for {date_str} at {time_str} in {location_info}.\n\n"
        description += f"WIND SPEED: {wind_speed} km/h\n"
        description += f"FIELDWORK IMPACT: {impact}\n\n"
        description += f"Alert valid until: {(dt_obj + timedelta(hours=6)).strftime('%B %d, %Y at %I:%M %p')}"
        
        alert = WeatherAlert.objects.create(
            title=title,
            description=description,
            alert_type=WeatherAlert.AlertType.WIND,
            severity=getattr(WeatherAlert.AlertSeverity, severity),
            valid_from=dt_obj - timedelta(hours=1),
            valid_until=dt_obj + timedelta(hours=6),
            source="AVICAST Fieldwork Safety System"
        )
        alert.sites.add(site)
        return alert

    def _create_precipitation_alert(self, site: Site, dt_obj: datetime, precipitation: float, 
                                   severity: str, impact: str) -> WeatherAlert:
        """Create precipitation alert"""
        location_info = self._get_location_info(site)
        date_str = dt_obj.strftime('%B %d, %Y')
        time_str = dt_obj.strftime('%I:%M %p')
        
        title = f"Rain Alert - {site.name} ({precipitation}mm)"
        description = f"FIELDWORK RAIN ALERT for {date_str} at {time_str} in {location_info}.\n\n"
        description += f"PRECIPITATION: {precipitation}mm\n"
        description += f"FIELDWORK IMPACT: {impact}\n\n"
        description += f"Alert valid until: {(dt_obj + timedelta(hours=6)).strftime('%B %d, %Y at %I:%M %p')}"
        
        alert = WeatherAlert.objects.create(
            title=title,
            description=description,
            alert_type=WeatherAlert.AlertType.WEATHER,
            severity=getattr(WeatherAlert.AlertSeverity, severity),
            valid_from=dt_obj - timedelta(hours=1),
            valid_until=dt_obj + timedelta(hours=6),
            source="AVICAST Fieldwork Safety System"
        )
        alert.sites.add(site)
        return alert

    def _create_visibility_alert(self, site: Site, dt_obj: datetime, visibility: float, 
                               severity: str, impact: str) -> WeatherAlert:
        """Create visibility alert"""
        location_info = self._get_location_info(site)
        date_str = dt_obj.strftime('%B %d, %Y')
        time_str = dt_obj.strftime('%I:%M %p')
        
        title = f"Visibility Alert - {site.name} ({visibility}km)"
        description = f"FIELDWORK VISIBILITY ALERT for {date_str} at {time_str} in {location_info}.\n\n"
        description += f"VISIBILITY: {visibility}km\n"
        description += f"FIELDWORK IMPACT: {impact}\n\n"
        description += f"Alert valid until: {(dt_obj + timedelta(hours=6)).strftime('%B %d, %Y at %I:%M %p')}"
        
        alert = WeatherAlert.objects.create(
            title=title,
            description=description,
            alert_type=WeatherAlert.AlertType.VISIBILITY,
            severity=getattr(WeatherAlert.AlertSeverity, severity),
            valid_from=dt_obj - timedelta(hours=1),
            valid_until=dt_obj + timedelta(hours=6),
            source="AVICAST Fieldwork Safety System"
        )
        alert.sites.add(site)
        return alert

    def cleanup_expired_alerts(self) -> int:
        """Clean up expired alerts"""
        now = timezone.now()
        expired_alerts = WeatherAlert.objects.filter(valid_until__lt=now)
        count = expired_alerts.count()
        expired_alerts.delete()
        if count > 0:
            logger.info(f"Cleaned up {count} expired weather alerts")
        return count
    
    def cleanup_nighttime_alerts(self) -> int:
        """Clean up alerts created for nighttime hours (5:30 PM - 5:30 AM)"""
        alerts = WeatherAlert.objects.select_related().prefetch_related('sites')
        deleted_count = 0
        alert_ids_to_delete = []
        
        for alert in alerts:
            # Check if alert's valid_from is during nighttime
            try:
                # Convert to local timezone for checking
                if timezone.is_aware(alert.valid_from):
                    local_valid_from = timezone.localtime(alert.valid_from)
                else:
                    local_valid_from = alert.valid_from
                
                # If not within fieldwork hours, mark for deletion
                if not self._is_fieldwork_time(local_valid_from):
                    logger.info(f"Marking nighttime alert for deletion: {alert.title} (valid_from: {local_valid_from.strftime('%Y-%m-%d %H:%M')})")
                    alert_ids_to_delete.append(alert.id)
                    deleted_count += 1
            except Exception as e:
                logger.warning(f"Error checking alert {alert.id}: {e}")
                continue
        
        # Delete all nighttime alerts in one query
        if alert_ids_to_delete:
            deleted = WeatherAlert.objects.filter(id__in=alert_ids_to_delete).delete()
            logger.info(f"Cleaned up {deleted_count} nighttime weather alerts")
        
        return deleted_count


# Global instance
_fieldwork_alert_service = FieldworkWeatherAlertService()

def get_fieldwork_alert_service() -> FieldworkWeatherAlertService:
    """Get the global fieldwork alert service instance"""
    return _fieldwork_alert_service

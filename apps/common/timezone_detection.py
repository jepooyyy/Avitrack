"""
Dynamic Timezone Detection for AVITRACK
Automatically detects and configures timezone based on system settings
"""

import os
import platform
import subprocess
from datetime import datetime
import pytz


def detect_system_timezone():
    """
    Detect the system timezone automatically
    Returns timezone string compatible with Django
    """
    try:
        if platform.system() == "Windows":
            # Windows timezone detection
            try:
                # Try to get timezone from Windows registry
                import winreg
                key = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, 
                                   r"SYSTEM\CurrentControlSet\Control\TimeZoneInformation")
                timezone_name = winreg.QueryValueEx(key, "TimeZoneKeyName")[0]
                winreg.CloseKey(key)
                
                # Convert Windows timezone to standard timezone
                windows_to_standard = {
                    'Singapore Standard Time': 'Asia/Singapore',
                    'Malay Peninsula Standard Time': 'Asia/Kuala_Lumpur',
                    'China Standard Time': 'Asia/Shanghai',
                    'Taipei Standard Time': 'Asia/Taipei',
                    'Hong Kong Standard Time': 'Asia/Hong_Kong',
                    'Philippine Standard Time': 'Asia/Manila',
                    'Tokyo Standard Time': 'Asia/Tokyo',
                    'Korea Standard Time': 'Asia/Seoul',
                    'India Standard Time': 'Asia/Kolkata',
                    'Arabian Standard Time': 'Asia/Dubai',
                    'Central European Standard Time': 'Europe/Berlin',
                    'Eastern Standard Time': 'America/New_York',
                    'Pacific Standard Time': 'America/Los_Angeles',
                    'GMT Standard Time': 'Europe/London',
                    'UTC': 'UTC',
                }
                
                detected_tz = windows_to_standard.get(timezone_name, 'UTC')
                print(f"Detected Windows timezone: {timezone_name} -> {detected_tz}")
                return detected_tz
                
            except Exception as e:
                print(f"Windows registry detection failed: {e}")
                
        else:
            # Linux/macOS timezone detection
            try:
                # Try to read from /etc/timezone
                with open('/etc/timezone', 'r') as f:
                    timezone = f.read().strip()
                    if timezone:
                        print(f"Detected Linux timezone: {timezone}")
                        return timezone
            except:
                pass
                
            try:
                # Try to read from /etc/localtime symlink
                result = subprocess.run(['readlink', '/etc/localtime'], 
                                      capture_output=True, text=True)
                if result.returncode == 0:
                    timezone_path = result.stdout.strip()
                    # Extract timezone from path like /usr/share/zoneinfo/Asia/Singapore
                    if '/zoneinfo/' in timezone_path:
                        timezone = timezone_path.split('/zoneinfo/')[1]
                        print(f"Detected Linux timezone from symlink: {timezone}")
                        return timezone
            except:
                pass
                
            try:
                # Try timedatectl command
                result = subprocess.run(['timedatectl', 'show', '--property=Timezone', '--value'], 
                                      capture_output=True, text=True)
                if result.returncode == 0:
                    timezone = result.stdout.strip()
                    if timezone:
                        print(f"Detected Linux timezone from timedatectl: {timezone}")
                        return timezone
            except:
                pass
        
        # Fallback: Try to detect from system time offset
        try:
            now = datetime.now()
            utc_now = datetime.utcnow()
            offset = now - utc_now
            
            # Convert offset to timezone
            offset_hours = offset.total_seconds() / 3600
            
            # Common timezone mappings based on offset
            offset_to_timezone = {
                8: 'Asia/Singapore',    # GMT+8
                9: 'Asia/Tokyo',        # GMT+9
                5.5: 'Asia/Kolkata',    # GMT+5:30
                0: 'UTC',               # GMT+0
                -5: 'America/New_York', # GMT-5
                -8: 'America/Los_Angeles', # GMT-8
            }
            
            # Find closest offset
            closest_offset = min(offset_to_timezone.keys(), 
                               key=lambda x: abs(x - offset_hours))
            
            detected_tz = offset_to_timezone[closest_offset]
            print(f"Detected timezone from offset {offset_hours}h: {detected_tz}")
            return detected_tz
            
        except Exception as e:
            print(f"Offset detection failed: {e}")
    
    except Exception as e:
        print(f"Timezone detection failed: {e}")
    
    # Ultimate fallback
    print("Using fallback timezone: UTC")
    return "UTC"


def get_timezone_info():
    """
    Get comprehensive timezone information
    """
    detected_tz = detect_system_timezone()
    
    try:
        tz = pytz.timezone(detected_tz)
        now = datetime.now(tz)
        utc_now = datetime.now(pytz.UTC)
        
        info = {
            'timezone': detected_tz,
            'local_time': now.strftime('%Y-%m-%d %H:%M:%S %Z'),
            'utc_time': utc_now.strftime('%Y-%m-%d %H:%M:%S UTC'),
            'offset': now.strftime('%z'),
            'offset_hours': now.utcoffset().total_seconds() / 3600,
        }
        
        return info
    except Exception as e:
        print(f"Error getting timezone info: {e}")
        return {
            'timezone': 'UTC',
            'local_time': datetime.now(pytz.UTC).strftime('%Y-%m-%d %H:%M:%S UTC'),
            'utc_time': datetime.now(pytz.UTC).strftime('%Y-%m-%d %H:%M:%S UTC'),
            'offset': '+0000',
            'offset_hours': 0,
        }


if __name__ == "__main__":
    print("=" * 60)
    print("AVITRACK TIMEZONE DETECTION")
    print("=" * 60)
    
    info = get_timezone_info()
    for key, value in info.items():
        print(f"{key.replace('_', ' ').title()}: {value}")
    
    print("=" * 60)

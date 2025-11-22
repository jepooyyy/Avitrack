#!/usr/bin/env python3
"""
AVICAST Backup Script
Creates comprehensive backups of database, media files, and configuration
"""

import os
import sys
import json
import shutil
import zipfile
from datetime import datetime, timedelta
from pathlib import Path

# Add project root to path
sys.path.append(str(Path(__file__).parent.parent.parent))

import django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'avicast_project.settings.development')
django.setup()

from django.core.management import call_command
from django.conf import settings


class AVICASTBackup:
    def __init__(self):
        self.backup_dir = Path("backups")
        self.backup_dir.mkdir(exist_ok=True)
        self.timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
    def create_database_backup(self):
        """Create database backup"""
        print("[DB] Creating database backup...")
        
        db_backup_file = self.backup_dir / f"database_{self.timestamp}.json"
        
        try:
            with open(db_backup_file, 'w', encoding='utf-8') as f:
                # Try to backup all apps, skip problematic ones
                try:
                    call_command('dumpdata', 
                               natural_foreign=True, 
                               natural_primary=True, 
                               stdout=f)
                except Exception as dump_error:
                    # If full dump fails, try individual apps
                    print(f"[WARN] Full dump failed: {dump_error}")
                    print("[INFO] Trying individual app backups...")
                    
                    # List of apps to backup (excluding problematic ones)
                    apps_to_backup = [
                        'users',
                        'admin_system', 
                        'fauna',
                        'locations',
                        'analytics_new',
                        'image_processing',
                        'auth',
                        'contenttypes',
                        'sessions',
                        'axes'
                    ]
                    
                    for app in apps_to_backup:
                        try:
                            call_command('dumpdata', app, natural_foreign=True, natural_primary=True, stdout=f)
                            print(f"[OK] Backed up {app}")
                        except Exception as app_error:
                            print(f"[WARN] Skipped {app}: {app_error}")
                            continue
            
            print(f"[OK] Database backup created: {db_backup_file}")
            return db_backup_file
            
        except Exception as e:
            print(f"[ERROR] Database backup failed: {e}")
            return None
    
    def create_media_backup(self):
        """Create media files backup"""
        print("[MEDIA] Creating media files backup...")
        
        media_backup_file = self.backup_dir / f"media_{self.timestamp}.zip"
        media_dir = Path(settings.MEDIA_ROOT)
        
        if not media_dir.exists():
            print("[WARN] Media directory not found, skipping media backup")
            return None
        
        try:
            with zipfile.ZipFile(media_backup_file, 'w', zipfile.ZIP_DEFLATED) as zipf:
                for file_path in media_dir.rglob('*'):
                    if file_path.is_file():
                        arcname = file_path.relative_to(media_dir)
                        zipf.write(file_path, arcname)
            
            print(f"[OK] Media backup created: {media_backup_file}")
            return media_backup_file
            
        except Exception as e:
            print(f"[ERROR] Media backup failed: {e}")
            return None
    
    def create_config_backup(self):
        """Create configuration backup"""
        print("[CONFIG] Creating configuration backup...")
        
        config_backup_file = self.backup_dir / f"config_{self.timestamp}.zip"
        config_files = [
            'avicast_project/settings/',
            'requirements.txt',
            'requirements-processing.txt',
            'pyproject.toml',
            '.env',
        ]
        
        try:
            with zipfile.ZipFile(config_backup_file, 'w', zipfile.ZIP_DEFLATED) as zipf:
                for config_path in config_files:
                    path = Path(config_path)
                    if path.exists():
                        if path.is_file():
                            zipf.write(path, path.name)
                        else:
                            for file_path in path.rglob('*'):
                                if file_path.is_file():
                                    arcname = file_path.relative_to(Path('.'))
                                    zipf.write(file_path, arcname)
            
            print(f"[OK] Configuration backup created: {config_backup_file}")
            return config_backup_file
            
        except Exception as e:
            print(f"[ERROR] Configuration backup failed: {e}")
            return None
    
    def create_full_backup(self):
        """Create complete system backup"""
        print("[FULL] Creating full system backup...")
        
        full_backup_file = self.backup_dir / f"avicast_full_{self.timestamp}.zip"
        
        # Create all backups
        db_backup = self.create_database_backup()
        media_backup = self.create_media_backup()
        config_backup = self.create_config_backup()
        
        try:
            with zipfile.ZipFile(full_backup_file, 'w', zipfile.ZIP_DEFLATED) as zipf:
                # Add database backup
                if db_backup:
                    zipf.write(db_backup, db_backup.name)
                
                # Add media backup
                if media_backup:
                    zipf.write(media_backup, media_backup.name)
                
                # Add config backup
                if config_backup:
                    zipf.write(config_backup, config_backup.name)
                
                # Add backup metadata
                metadata = {
                    'timestamp': self.timestamp,
                    'backup_type': 'full',
                    'database_backup': db_backup.name if db_backup else None,
                    'media_backup': media_backup.name if media_backup else None,
                    'config_backup': config_backup.name if config_backup else None,
                    'created_by': 'AVICAST Backup System'
                }
                
                zipf.writestr('backup_metadata.json', json.dumps(metadata, indent=2))
            
            print(f"[OK] Full backup created: {full_backup_file}")
            
            # Clean up individual backup files
            for backup_file in [db_backup, media_backup, config_backup]:
                if backup_file and backup_file.exists():
                    backup_file.unlink()
            
            return full_backup_file
            
        except Exception as e:
            print(f"[ERROR] Full backup failed: {e}")
            return None
    
    def cleanup_old_backups(self, keep_days=30):
        """Clean up old backup files"""
        print(f"[CLEANUP] Cleaning up backups older than {keep_days} days...")
        
        cutoff_date = datetime.now() - timedelta(days=keep_days)
        deleted_count = 0
        
        for backup_file in self.backup_dir.glob('*.zip'):
            if backup_file.stat().st_mtime < cutoff_date.timestamp():
                backup_file.unlink()
                deleted_count += 1
        
        print(f"[OK] Cleaned up {deleted_count} old backup files")
    
    def list_backups(self):
        """List all available backups"""
        print("[LIST] Available backups:")
        
        backups = list(self.backup_dir.glob('*.zip'))
        if not backups:
            print("   No backups found")
            return
        
        for backup in sorted(backups, key=lambda x: x.stat().st_mtime, reverse=True):
            size_mb = backup.stat().st_size / (1024 * 1024)
            mod_time = datetime.fromtimestamp(backup.stat().st_mtime)
            print(f"   {backup.name} ({size_mb:.1f} MB) - {mod_time.strftime('%Y-%m-%d %H:%M:%S')}")


def main():
    backup = AVICASTBackup()
    
    if len(sys.argv) > 1:
        command = sys.argv[1]
        
        if command == 'database':
            backup.create_database_backup()
        elif command == 'media':
            backup.create_media_backup()
        elif command == 'config':
            backup.create_config_backup()
        elif command == 'full':
            backup.create_full_backup()
        elif command == 'cleanup':
            backup.cleanup_old_backups()
        elif command == 'list':
            backup.list_backups()
        else:
            print("Usage: python create_backup.py [database|media|config|full|cleanup|list]")
    else:
        # Default: create full backup
        backup.create_full_backup()
        backup.cleanup_old_backups()


if __name__ == "__main__":
    main()

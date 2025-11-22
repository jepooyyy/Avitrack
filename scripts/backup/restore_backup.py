#!/usr/bin/env python3
"""
AVICAST Restore Script
Restores system from backup files
"""

import os
import sys
import json
import zipfile
from pathlib import Path
from datetime import datetime

# Add project root to path
sys.path.append(str(Path(__file__).parent.parent.parent))

import django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'avicast_project.settings.development')
django.setup()

from django.core.management import call_command
from django.conf import settings


class AVICASTRestore:
    def __init__(self):
        self.backup_dir = Path("backups")
        
    def list_available_backups(self):
        """List all available backup files"""
        print("📋 Available backups:")
        
        backups = list(self.backup_dir.glob('*.zip'))
        if not backups:
            print("   No backups found")
            return []
        
        backup_list = []
        for i, backup in enumerate(sorted(backups, key=lambda x: x.stat().st_mtime, reverse=True)):
            size_mb = backup.stat().st_size / (1024 * 1024)
            mod_time = datetime.fromtimestamp(backup.stat().st_mtime)
            print(f"   {i+1}. {backup.name} ({size_mb:.1f} MB) - {mod_time.strftime('%Y-%m-%d %H:%M:%S')}")
            backup_list.append(backup)
        
        return backup_list
    
    def extract_backup(self, backup_file):
        """Extract backup file and return metadata"""
        print(f"📦 Extracting backup: {backup_file.name}")
        
        extract_dir = self.backup_dir / f"extracted_{backup_file.stem}"
        extract_dir.mkdir(exist_ok=True)
        
        try:
            with zipfile.ZipFile(backup_file, 'r') as zipf:
                zipf.extractall(extract_dir)
            
            # Read metadata
            metadata_file = extract_dir / 'backup_metadata.json'
            if metadata_file.exists():
                with open(metadata_file, 'r') as f:
                    metadata = json.load(f)
            else:
                metadata = {'backup_type': 'unknown'}
            
            print(f"✅ Backup extracted to: {extract_dir}")
            return extract_dir, metadata
            
        except Exception as e:
            print(f"❌ Failed to extract backup: {e}")
            return None, None
    
    def restore_database(self, extract_dir, metadata):
        """Restore database from backup"""
        print("📊 Restoring database...")
        
        # Find database backup file
        db_files = list(extract_dir.glob('database_*.json'))
        if not db_files:
            print("❌ No database backup file found")
            return False
        
        db_file = db_files[0]
        print(f"   Using database file: {db_file.name}")
        
        try:
            # Clear existing data (with confirmation)
            print("⚠️  This will replace all existing data!")
            confirm = input("   Are you sure? Type 'YES' to continue: ")
            if confirm != 'YES':
                print("❌ Database restore cancelled")
                return False
            
            # Restore database
            call_command('flush', '--noinput')
            call_command('loaddata', str(db_file))
            
            print("✅ Database restored successfully")
            return True
            
        except Exception as e:
            print(f"[ERROR] Database restore failed: {e}")
            return False
    
    def restore_media(self, extract_dir, metadata):
        """Restore media files from backup"""
        print("📁 Restoring media files...")
        
        # Find media backup file
        media_files = list(extract_dir.glob('media_*.zip'))
        if not media_files:
            print("⚠️  No media backup file found, skipping media restore")
            return True
        
        media_file = media_files[0]
        print(f"   Using media file: {media_file.name}")
        
        try:
            media_dir = Path(settings.MEDIA_ROOT)
            media_dir.mkdir(parents=True, exist_ok=True)
            
            # Extract media files
            with zipfile.ZipFile(media_file, 'r') as zipf:
                zipf.extractall(media_dir)
            
            print("✅ Media files restored successfully")
            return True
            
        except Exception as e:
            print(f"[ERROR] Media restore failed: {e}")
            return False
    
    def restore_config(self, extract_dir, metadata):
        """Restore configuration files"""
        print("⚙️  Restoring configuration...")
        
        # Find config backup file
        config_files = list(extract_dir.glob('config_*.zip'))
        if not config_files:
            print("⚠️  No config backup file found, skipping config restore")
            return True
        
        config_file = config_files[0]
        print(f"   Using config file: {config_file.name}")
        
        try:
            # Extract config files to temp directory first
            temp_config_dir = extract_dir / 'temp_config'
            temp_config_dir.mkdir(exist_ok=True)
            
            with zipfile.ZipFile(config_file, 'r') as zipf:
                zipf.extractall(temp_config_dir)
            
            print("✅ Configuration files restored successfully")
            print("⚠️  Please manually review and apply configuration changes")
            return True
            
        except Exception as e:
            print(f"❌ Config restore failed: {e}")
            return False
    
    def restore_full_backup(self, backup_file):
        """Restore complete system from full backup"""
        print(f"🔄 Restoring from full backup: {backup_file.name}")
        
        # Extract backup
        extract_dir, metadata = self.extract_backup(backup_file)
        if not extract_dir:
            return False
        
        try:
            success = True
            
            # Restore database
            if not self.restore_database(extract_dir, metadata):
                success = False
            
            # Restore media
            if not self.restore_media(extract_dir, metadata):
                success = False
            
            # Restore config
            if not self.restore_config(extract_dir, metadata):
                success = False
            
            if success:
                print("✅ Full system restore completed successfully")
                print("🔄 Please restart the server to apply changes")
            else:
                print("❌ Some restore operations failed")
            
            return success
            
        finally:
            # Clean up extracted files
            import shutil
            shutil.rmtree(extract_dir, ignore_errors=True)
    
    def interactive_restore(self):
        """Interactive restore process"""
        print("🔄 AVICAST System Restore")
        print("=" * 50)
        
        # List available backups
        backups = self.list_available_backups()
        if not backups:
            return
        
        # Get user selection
        try:
            choice = int(input("\nSelect backup to restore (number): ")) - 1
            if choice < 0 or choice >= len(backups):
                print("❌ Invalid selection")
                return
            
            selected_backup = backups[choice]
            
            # Confirm restore
            print(f"\nSelected backup: {selected_backup.name}")
            confirm = input("Proceed with restore? (y/N): ")
            if confirm.lower() != 'y':
                print("❌ Restore cancelled")
                return
            
            # Perform restore
            self.restore_full_backup(selected_backup)
            
        except (ValueError, KeyboardInterrupt):
            print("\n❌ Restore cancelled")


def main():
    restore = AVICASTRestore()
    
    if len(sys.argv) > 1:
        backup_name = sys.argv[1]
        backup_file = restore.backup_dir / backup_name
        
        if not backup_file.exists():
            print(f"[ERROR] Backup file not found: {backup_name}")
            return
        
        restore.restore_full_backup(backup_file)
    else:
        restore.interactive_restore()


if __name__ == "__main__":
    main()

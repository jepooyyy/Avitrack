@echo off
REM AVICAST Automated Backup Setup for Windows
REM This script sets up automated daily backups using Windows Task Scheduler

echo ========================================
echo AVICAST Automated Backup Setup
echo ========================================
echo.

REM Check if running as administrator
net session >nul 2>&1
if %errorLevel% == 0 (
    echo [OK] Running with administrator privileges
) else (
    echo [ERROR] This script requires administrator privileges
    echo Please run as administrator
    pause
    exit /b 1
)

REM Get current directory
set CURRENT_DIR=%~dp0
set PROJECT_DIR=%CURRENT_DIR%..\..

echo Setting up automated backup...
echo Project directory: %PROJECT_DIR%
echo.

REM Create backup directory
if not exist "%PROJECT_DIR%\backups" (
    mkdir "%PROJECT_DIR%\backups"
    echo [OK] Created backups directory
)

REM Create daily backup script
echo @echo off > "%PROJECT_DIR%\backups\daily_backup.bat"
echo REM Daily backup script >> "%PROJECT_DIR%\backups\daily_backup.bat"
echo cd /d "%PROJECT_DIR%" >> "%PROJECT_DIR%\backups\daily_backup.bat"
echo python scripts\backup\create_backup.py full >> "%PROJECT_DIR%\backups\daily_backup.bat"
echo echo Backup completed at %%date%% %%time%% >> "%PROJECT_DIR%\backups\daily_backup.bat"
echo echo Backup completed at %%date%% %%time%% >> "%PROJECT_DIR%\backups\backup_log.txt"

echo [OK] Created daily backup script

REM Create weekly cleanup script
echo @echo off > "%PROJECT_DIR%\backups\weekly_cleanup.bat"
echo REM Weekly cleanup script >> "%PROJECT_DIR%\backups\weekly_cleanup.bat"
echo cd /d "%PROJECT_DIR%" >> "%PROJECT_DIR%\backups\weekly_cleanup.bat"
echo python scripts\backup\create_backup.py cleanup >> "%PROJECT_DIR%\backups\weekly_cleanup.bat"
echo echo Cleanup completed at %%date%% %%time%% >> "%PROJECT_DIR%\backups\backup_log.txt"

echo [OK] Created weekly cleanup script

REM Create Task Scheduler tasks
echo.
echo Creating Windows Task Scheduler tasks...

REM Daily backup task (runs at 2 AM)
schtasks /create /tn "AVICAST Daily Backup" /tr "%PROJECT_DIR%\backups\daily_backup.bat" /sc daily /st 02:00 /ru SYSTEM /f
if %errorLevel% == 0 (
    echo [OK] Created daily backup task (runs at 2:00 AM)
) else (
    echo [ERROR] Failed to create daily backup task
)

REM Weekly cleanup task (runs every Sunday at 3 AM)
schtasks /create /tn "AVICAST Weekly Cleanup" /tr "%PROJECT_DIR%\backups\weekly_cleanup.bat" /sc weekly /d SUN /st 03:00 /ru SYSTEM /f
if %errorLevel% == 0 (
    echo [OK] Created weekly cleanup task (runs every Sunday at 3:00 AM)
) else (
    echo [ERROR] Failed to create weekly cleanup task
)

echo.
echo ========================================
echo Backup Setup Complete!
echo ========================================
echo.
echo Automated backups are now configured:
echo - Daily backup: 2:00 AM every day
echo - Weekly cleanup: 3:00 AM every Sunday
echo.
echo Backup files will be stored in: %PROJECT_DIR%\backups
echo.
echo To test the backup system:
echo 1. Run: python scripts\backup\create_backup.py full
echo 2. Check: %PROJECT_DIR%\backups
echo.
echo To restore from backup:
echo 1. Run: python scripts\backup\restore_backup.py
echo 2. Follow the interactive prompts
echo.
pause

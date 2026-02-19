# Fixing Import Errors and Migration Issues

## ✅ Issue 1: IDE Import Errors - FIXED

### Problem
VS Code/basedpyright showing 17 "Import could not be resolved" errors for Django modules in `apps/analytics_new/views.py`.

### Root Cause
The IDE's Python language server wasn't configured to use the virtual environment's Python interpreter.

### Solution Applied
Created two configuration files:

1. **`.vscode/settings.json`** - Configures VS Code to use the venv Python interpreter
2. **`pyrightconfig.json`** - Configures basedpyright/Pyright to find Django in the venv

### How to Apply
1. **Restart VS Code** - The settings will be picked up automatically
2. **Reload Window** - Press `Ctrl+Shift+P` → "Developer: Reload Window"
3. **Select Python Interpreter** - Press `Ctrl+Shift+P` → "Python: Select Interpreter" → Choose `.\venv\Scripts\python.exe`

### Verification
The import errors should disappear after restarting VS Code. If they persist:
- Check that `.vscode/settings.json` exists and points to the correct venv path
- Verify `pyrightconfig.json` has correct `venvPath` and `venv` settings
- Try restarting the Python language server: `Ctrl+Shift+P` → "Python: Restart Language Server"

---

## ⚠️ Issue 2: Database Migration Issues

### Problem
- 52 unapplied migrations
- Missing `fauna_species` table (now created)
- Missing core Django tables (`django_content_type`, etc.)
- Migration dependency inconsistencies

### Root Cause
Database is in an inconsistent state - some migrations are marked as applied but tables are missing.

### Solutions

#### Option A: Reset Database (Recommended for Development)
**Use this if you don't have important data:**

```bash
# 1. Backup current database (optional)
copy db.sqlite3 db.sqlite3.backup

# 2. Delete database
del db.sqlite3

# 3. Run all migrations from scratch
python manage.py migrate

# 4. Create superuser
python create_default_user.py
```

#### Option B: Fix Existing Database
**Use this if you need to preserve data:**

```bash
# 1. Backup database first!
copy db.sqlite3 db.sqlite3.backup

# 2. Run migrations with fake options where needed
python manage.py migrate --fake-initial

# 3. If that fails, manually fix migration state
# (May require SQL-level intervention)
```

#### Option C: Manual Table Creation (Advanced)
If you need to preserve specific data, you can:
1. Export important data
2. Reset database
3. Re-import data

### Current Status
- ✅ `fauna_species` table created manually
- ✅ `fauna_birdfamily` table exists
- ❌ Core Django tables missing
- ❌ Locations tables missing

### Recommended Action
**For development**: Use Option A (reset database) - it's the cleanest solution.

---

## 📋 Summary

### ✅ Fixed
- IDE import errors (configuration files created)
- `fauna_species` table created

### ⚠️ Needs Action
- Database migration state (choose Option A, B, or C above)
- Apply remaining 52 migrations

### 🎯 Next Steps
1. **Restart VS Code** to clear import errors
2. **Reset database** (Option A) if no important data
3. **Run migrations**: `python manage.py migrate`
4. **Verify**: `python manage.py check` and `python manage.py runserver 127.0.0.1:8000`

---

## Quick Commands Reference

```bash
# Check migration status
python manage.py showmigrations

# Apply all migrations
python manage.py migrate

# Check for issues
python manage.py check

# Start server
python manage.py runserver 127.0.0.1:8000

# Reset database (⚠️ deletes all data)
del db.sqlite3
python manage.py migrate
python create_default_user.py
```

# How to Run the Django Server

## Quick Start

### 1. Activate Virtual Environment
```bash
# Windows
venv\Scripts\activate.bat

# Or if using PowerShell
.\venv\Scripts\Activate.ps1
```

### 2. Run the Server

**For local-only access (recommended):**
```bash
python manage.py runserver 127.0.0.1:8000
```

**For local network access (if needed):**
```bash
python manage.py runserver 0.0.0.0:8000
```

### 3. Access the Application

Once the server starts, you'll see:
```
Starting development server at http://127.0.0.1:8000/
Quit the server with CTRL-BREAK.
```

Open your browser and navigate to:
- **Main site**: http://127.0.0.1:8000/
- **Admin panel**: http://127.0.0.1:8000/admin/

## Full Command Reference

```bash
# Activate venv (Windows)
venv\Scripts\activate.bat

# Run server (local only - default)
python manage.py runserver 127.0.0.1:8000

# Run server (local network)
python manage.py runserver 0.0.0.0:8000

# Run server on different port
python manage.py runserver 127.0.0.1:8001

# Run with specific settings
python manage.py runserver 127.0.0.1:8000 --settings=avicast_project.settings.development

# Stop server
# Press CTRL+C or CTRL+BREAK in the terminal
```

## Troubleshooting

### Port Already in Use
If port 8000 is already in use:
```bash
python manage.py runserver 127.0.0.1:8001
```

### Virtual Environment Not Activated
Make sure you see `(venv)` in your terminal prompt before running the server.

### Module Not Found Errors
If you see import errors, make sure:
1. Virtual environment is activated
2. Dependencies are installed: `pip install -r requirements.txt`

### Database Issues
If you see database errors:
```bash
python manage.py migrate
python manage.py check
```

## Verify Server is Running

After starting the server, you should see:
```
Django version 4.2.23, using settings 'avicast_project.settings.development'
Starting development server at http://127.0.0.1:8000/
Quit the server with CTRL-BREAK.
```

If you see errors, check:
- Virtual environment is activated
- Database migrations are applied
- No port conflicts

"""
Template tags package - imports from module files

Django templatetags should be defined in separate module files (like timezone_tags.py),
not directly in __init__.py. This __init__.py imports the tags to make them available
when the package is imported.
"""

# Import all template tags from their respective modules
from . import timezone_tags

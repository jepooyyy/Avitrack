"""
Format filters: IUCN badge colors (per official diagram), title case, thousands.
"""
from django import template
from django.contrib.humanize.templatetags.humanize import intcomma

register = template.Library()


# IUCN Red List colors per official categories diagram
# EX=black, EW=dark purple, CR=red, EN=orange, VU=yellow, NT=light green, LC=dark green, DD=gray, NE=white border
IUCN_BADGE_CLASSES = {
    "EX": "bg-dark text-white",           # Extinct - black
    "EW": "bg-secondary text-white",       # Extinct in the Wild - dark purple/maroon (Bootstrap secondary)
    "CR": "bg-danger text-white",          # Critically Endangered - red
    "EN": "bg-warning text-dark",          # Endangered - orange
    "VU": "bg-warning text-dark",          # Vulnerable - yellow (same as EN for visibility; use style if needed)
    "NT": "bg-info text-white",            # Near Threatened - light green (info)
    "LC": "bg-success text-white",         # Least Concern - dark green
    "DD": "bg-secondary text-white",      # Data Deficient - gray
    "NE": "bg-light text-dark border border-dark",  # Not Evaluated - white with border
}

IUCN_LABELS = {
    "EX": "Extinct",
    "EW": "Extinct in the Wild",
    "CR": "Critically Endangered",
    "EN": "Endangered",
    "VU": "Vulnerable",
    "NT": "Near Threatened",
    "LC": "Least Concern",
    "DD": "Data Deficient",
    "NE": "Not Evaluated",
}


@register.filter
def iucn_badge_class(status):
    """Return Bootstrap badge class for IUCN status (per official color diagram)."""
    if not status:
        return "bg-secondary text-white"
    return IUCN_BADGE_CLASSES.get(str(status).upper(), "bg-secondary text-white")


@register.filter
def iucn_label(status):
    """Return display label for IUCN status."""
    if not status:
        return "—"
    return IUCN_LABELS.get(str(status).upper(), str(status))


@register.filter
def titlecase(value):
    """Only first word capitalized, rest lowercase (bird/common names)."""
    if not value:
        return value
    words = str(value).strip().split()
    if not words:
        return value
    # First word: capitalize first letter, rest lowercase
    first_word = words[0].strip()
    if len(first_word) > 0:
        first_word = first_word[0].upper() + first_word[1:].lower()
    # Remaining words: all lowercase
    rest_words = [w.strip().lower() for w in words[1:] if w.strip()]
    return " ".join([first_word] + rest_words)


@register.filter
def intcomma_thousands(value):
    """Format number with thousands separators (e.g. 131464 -> 131,464)."""
    if value is None or value == "":
        return "0"
    try:
        return intcomma(int(float(value)))
    except (TypeError, ValueError):
        return str(value)

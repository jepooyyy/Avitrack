"""
Fauna app utilities.
AGENTS.md §3 File Organization - Shared helpers for species/family logic.
"""


def normalize_scientific_name(value: str) -> str:
    """
    Normalize a scientific name to all lowercase for display and storage.

    Examples:
        "BOTAURUS STELLARIS" -> "botaurus stellaris"
        "Egretta EULOPHOTES" -> "egretta eulophotes"

    Used when user enters/edits scientific name (form + model).
    """
    if not value or not value.strip():
        return value.strip() if value else ""
    return " ".join(value.strip().split()).lower()

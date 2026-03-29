"""
Fauna app utilities.
AGENTS.md §3 File Organization - Shared helpers for species/family logic.
"""


def normalize_scientific_name(value: str) -> str:
    """
    Normalize scientific name: Only first word capitalized, rest lowercase.

    Examples:
        "BOTAURUS STELLARIS" -> "Botaurus stellaris"
        "Egretta EULOPHOTES" -> "Egretta eulophotes"
        "chidonias hybridus" -> "Chidonias hybridus"
    """
    if not value or not value.strip():
        return value.strip() if value else ""
    words = value.strip().split()
    if not words:
        return ""
    # First word: capitalize first letter, rest lowercase
    first_word = words[0].strip()
    if len(first_word) > 0:
        first_word = first_word[0].upper() + first_word[1:].lower()
    # Remaining words: all lowercase
    rest_words = [w.strip().lower() for w in words[1:] if w.strip()]
    return " ".join([first_word] + rest_words)


def normalize_common_name(value: str) -> str:
    """
    Normalize common (bird) name: Only first word capitalized, rest lowercase.

    Examples:
        "WHISKERED TERN" -> "Whiskered tern"
        "great crested grebe" -> "Great crested grebe"
        "BLACK-WINGED STILT" -> "Black-winged stilt"
    """
    if not value or not value.strip():
        return value.strip() if value else ""
    words = value.strip().split()
    if not words:
        return ""
    # First word: capitalize first letter, rest lowercase
    first_word = words[0].strip()
    if len(first_word) > 0:
        first_word = first_word[0].upper() + first_word[1:].lower()
    # Remaining words: all lowercase
    rest_words = [w.strip().lower() for w in words[1:] if w.strip()]
    return " ".join([first_word] + rest_words)

"""
Excel Import/Export Utilities for Census Data
AGENTS.md §3 File Organization - Utility module for Excel operations
AGENTS.md §6.1 Security - Input validation for bulk imports
"""

from datetime import datetime
from decimal import Decimal
from io import BytesIO
from typing import Dict, List, Tuple

from django.db import transaction, IntegrityError
from django.db.models import Q
from openpyxl import Workbook, load_workbook
from openpyxl.styles import Font, PatternFill, Alignment

try:
    from openpyxl.cell.rich_text import CellRichText, TextBlock
except ImportError:
    CellRichText = None  # type: ignore
    TextBlock = None  # type: ignore

from apps.fauna.models import Species, BirdFamily
from apps.fauna.services import SpeciesMatcher
from apps.locations.models import Site, CensusYear, CensusMonth, Census, CensusObservation
from apps.locations.utils.iucn_status_mapping import get_iucn_status
import re


class ExcelImportError(Exception):
    """Custom exception for Excel import errors"""
    pass


def extract_species_info(species_string: str) -> Dict[str, str]:
    """
    Parse species string: optional parenthetical content treated as scientific name.
    - "COMMON NAME ( --- )" or "COMMON NAME ( Genus species )" -> common_name + scientific_name from ( ... ).
    - No parentheses -> full string as common_name, scientific_name ''.
    """
    if not species_string:
        return {"common_name": "", "scientific_name": ""}

    raw = " ".join(str(species_string).split())
    # Single parenthetical (e.g. "COMMON NAME ( --- )" or "Name (Genus species)")
    match = re.search(r"^(.+?)\s*\(([^)]*)\)\s*$", raw)
    if match:
        common_name = match.group(1).strip()
        scientific_name = match.group(2).strip()
        # If content inside parens is empty or only dashes/spaces, still use it (e.g. "---" placeholder)
        if not common_name:
            common_name = raw  # fallback: use full string as common
            scientific_name = ""
        return {"common_name": common_name, "scientific_name": scientific_name}
    return {"common_name": raw, "scientific_name": ""}


def extract_species_info_from_cell(cell) -> Dict[str, str]:
    """
    Parse species from an Excel cell, using italic formatting to separate common vs scientific name.
    - Non-italic (or plain string) -> common name.
    - Italic text -> scientific name (stored in scientific_name; keep common and scientific paired).
    - If the cell has no italic text, scientific_name is left blank.
    """
    if cell is None:
        return {"common_name": "", "scientific_name": ""}
    val = getattr(cell, "value", None)
    if val is None:
        return {"common_name": "", "scientific_name": ""}
    # Rich text: split by italic
    if CellRichText is not None and TextBlock is not None and isinstance(val, CellRichText):
        common_parts = []
        scientific_parts = []
        for item in val:
            if isinstance(item, TextBlock):
                font = getattr(item, "font", None)
                is_italic = font is not None and getattr(font, "i", False)
                text = (getattr(item, "text", None) or "").strip()
                if not text:
                    continue
                if is_italic:
                    scientific_parts.append(text)
                else:
                    common_parts.append(text)
            else:
                # Plain string in rich text
                text = (str(item) if item is not None else "").strip()
                if text:
                    common_parts.append(text)
        common_name = " ".join(common_parts).strip()
        scientific_name = " ".join(scientific_parts).strip()
        # If no italic but we have one block (e.g. "Name ( --- )"), parse parentheses
        if not scientific_name and common_name:
            parsed = extract_species_info(common_name)
            if parsed.get("scientific_name"):
                return parsed
        return {"common_name": common_name, "scientific_name": scientific_name}
    # Plain string cell (no formatting) — also parses "( ... )" as scientific name
    return extract_species_info(str(val))


def find_or_create_species(species_string: str, family_name: str, row_num: int, results: Dict, scientific_name_override: str = None) -> Species:
    """
    Find existing species or create new one using intelligent matching.
    
    Args:
        species_string: Raw species string from Excel (or common name if scientific_name_override is set)
        family_name: Detected family name
        row_num: Row number for error reporting
        results: Results dict to update with info/errors
        scientific_name_override: If provided (e.g. from italic text in Excel), use as scientific_name.
        
    Returns:
        Species object (existing or newly created)
    """
    # Use override from italic parsing when provided; otherwise parse from string
    if scientific_name_override is not None and scientific_name_override.strip():
        common_name = (species_string or "").strip()
        scientific_name = scientific_name_override.strip()
        # If cell had only italic text, common_name may be empty; use scientific as display name
        if not common_name:
            common_name = scientific_name
    else:
        species_info = extract_species_info(species_string)
        common_name = species_info['common_name']
        scientific_name = species_info['scientific_name']
    
    # Require at least a common name to find or create
    if not common_name:
        raise ValueError("Species common name cannot be empty")
    
    # Try exact matching first
    query = Q(name__iexact=common_name) | Q(scientific_name__iexact=common_name) | Q(name__iexact=species_string.strip())
    if scientific_name:
        query |= Q(scientific_name__iexact=scientific_name)
    
    species = Species.objects.filter(query).first()
    
    # If not found, try intelligent matching with SpeciesMatcher
    # Only accept a fuzzy match if the first significant word of the import matches the species
    # (e.g. "Javan pond heron" must not match "Chinese Pond Heron" - different first word)
    if not species:
        matcher = SpeciesMatcher()
        matches = matcher.find_species(common_name, limit=1)
        
        def first_significant_word(name: str) -> str:
            """First significant token; split on space and hyphen so 'Sharp-tailed' matches 'Sharp Tailed'"""
            if not name:
                return ""
            tokens = [w for w in re.split(r"[\s\-]+", name.lower()) if len(w) > 1 and w not in ("and", "the", "or")]
            return tokens[0] if tokens else ""
        
        if matches and matches[0]["score"] >= 60:
            candidate = matches[0]["species"]
            import_first = first_significant_word(common_name)
            species_first = first_significant_word(candidate.name)
            # Require first word to match (e.g. Javan vs Chinese -> create new)
            if import_first and species_first and import_first != species_first:
                pass  # do not use match; create new species below
            else:
                # Stricter matching: prevent matching when names have different parenthetical content
                # or scientific names. This keeps "COMMON MOORHEN (CHICKS)" separate from
                # "COMMON MOORHEN (BREEDING)" and "Sharp Tailed Sandpiper" separate from
                # "Sharp-tailed Sandpiper C. acuminata" unless matcher is extremely confident (>= 95)
                match_score = matches[0]["score"]
                import_words = [w for w in re.split(r"[\s\-]+", common_name.lower()) if len(w) > 1]
                species_words = [w for w in re.split(r"[\s\-]+", candidate.name.lower()) if len(w) > 1]
                word_count_diff = abs(len(import_words) - len(species_words))
                
                # Check if one has scientific name pattern (single letters like "C.", "E.", "L.") and other doesn't
                import_has_sci = bool(re.search(r'\b[A-Z]\.\s+[a-z]+\b', common_name))
                species_has_sci = bool(re.search(r'\b[A-Z]\.\s+[a-z]+\b', candidate.name))
                has_sci_mismatch = import_has_sci != species_has_sci  # One has sci name, other doesn't
                
                # Check for parenthetical content differences (e.g., "(CHICKS)" vs "(BREEDING)")
                import_paren = re.search(r'\(([^)]+)\)', common_name)
                species_paren = re.search(r'\(([^)]+)\)', candidate.name)
                has_paren_mismatch = False
                if import_paren and species_paren:
                    # Both have parentheses - check if content differs
                    if import_paren.group(1).strip().lower() != species_paren.group(1).strip().lower():
                        has_paren_mismatch = True  # Different parenthetical content
                elif import_paren or species_paren:
                    # One has parentheses, other doesn't - treat as mismatch
                    has_paren_mismatch = True
                
                # HARD EXCEPTIONS: Never match if parenthetical content differs or scientific name mismatch
                # These are treated as different species regardless of matcher score
                # Examples:
                # - "COMMON MOORHEN (CHICKS)" vs "COMMON MOORHEN (BREEDING)" = DIFFERENT species
                # - "SHARP TAILED SANDPIPER" vs "SHARP-TAILED SANDPIPER C. ACUMINATA" = DIFFERENT species
                if has_paren_mismatch or has_sci_mismatch:
                    # Hard exception: Do not match, create new species
                    pass  # Will create new species below
                # Only match if:
                # 1. Very similar names (word count diff <= 1 AND first word matches AND no exceptions)
                # 2. AND either high confidence (score >= 90) OR exact match
                elif word_count_diff <= 1 and import_first and species_first and import_first == species_first:
                    if match_score >= 90:  # High confidence required for fuzzy matches
                        species = candidate
                        results["matched_species"] = results.get("matched_species", 0) + 1
                        results["info_messages"].append(
                            f"Row {row_num}: Matched '{species_string}' to existing species '{species.name}' "
                            f"(score: {matches[0]['score']}, type: {matches[0]['match_type']})"
                        )
                # else: not similar enough or exceptions triggered -> create new species below
            # else: first word differs or not similar enough -> create new species below
    
    # Helper function to get or create family
    def get_or_create_family(family_name: str):
        """Get or create bird family"""
        if not family_name or not family_name.strip():
            return None
        try:
            bird_family, created = BirdFamily.objects.get_or_create(
                name__iexact=family_name.strip(),
                defaults={
                    'name': family_name.strip(),
                    'display_name': family_name.strip().title(),
                    'category': 'WATER_BIRDS',
                    'is_active': True
                }
            )
            if created:
                results['info_messages'].append(f"Row {row_num}: Created new family '{family_name.strip()}'")
            return bird_family
        except Exception as e:
            results['errors'].append(f"Row {row_num}: Could not create/find family '{family_name}': {str(e)}")
            return None
    
    # Ensure family is assigned to existing species if missing
    if species and not species.family and family_name:
        bird_family = get_or_create_family(family_name)
        if bird_family:
            species.family = bird_family
            species.save(update_fields=['family'])
            results['info_messages'].append(
                f"Row {row_num}: Linked family '{family_name.strip()}' to existing species '{species.name}'"
            )
    
    # If we have scientific name from import (e.g. italic in Excel) and existing species has none, fill it
    if species and scientific_name and (not species.scientific_name or not species.scientific_name.strip()):
        try:
            species.scientific_name = scientific_name.strip()
            species.save(update_fields=['scientific_name'])
            results['info_messages'].append(
                f"Row {row_num}: Set scientific name for '{species.name}' to '{scientific_name.strip()}'"
            )
        except IntegrityError:
            # Another species already has this scientific_name (unique constraint)
            results['info_messages'].append(
                f"Row {row_num}: Could not set scientific name '{scientific_name.strip()}' for '{species.name}' (already used by another species)"
            )
    
    # If still not found, create new species
    if not species:
        # Get or create family
        bird_family = get_or_create_family(family_name) if family_name else None
        
        # Get IUCN status
        iucn_status = get_iucn_status(common_name) or 'LC'  # Default to Least Concern
        
        # Create species (scientific_name from italic text when available, else blank)
        try:
            species = Species.objects.create(
                name=common_name,
                scientific_name=scientific_name.strip() or None,
                family=bird_family,
                iucn_status=iucn_status,
                is_archived=False
            )
            results['created_species'] += 1
            family_info = f" (Family: {family_name.strip()})" if family_name else ""
            results['info_messages'].append(
                f"Row {row_num}: Created new species '{common_name}'" + family_info
            )
        except Exception as e:
            results['errors'].append(f"Row {row_num}: Could not create species '{common_name}': {str(e)}")
            raise
    
    return species


class CensusExcelHandler:
    """Handles Excel import/export for census data"""
    
    # Excel column mapping (custom format for user's Excel file)
    COLUMNS = {
        'A': 'species_name',  # Species name in column A
        'B': 'september',     # September count in column B
        'C': 'october',       # October count in column C
        'D': 'november',      # November count in column D
        'E': 'year_total',    # Year total in column E
        'F': 'january',       # Additional months if present
        'G': 'february',
        'H': 'march',
        'I': 'april',
        'J': 'may',
        'K': 'june',
        'L': 'july',
        'M': 'august',
        'N': 'december',
        'O': 'family',        # Family will be determined from context
        'P': 'site',          # Site will be set to 'DAGA'
    }

    HEADER_ROW = [
        'Site',
        'Family',
        'Species Name',
        'January',
        'February',
        'March',
        'April',
        'May',
        'June',
        'July',
        'August',
        'September',
        'October',
        'November',
        'December',
        'Year Total'
    ]
    
    @staticmethod
    def generate_template() -> Workbook:
        """
        Generate Excel template for data import
        Returns: Workbook object with headers and example data
        """
        wb = Workbook()
        ws = wb.active
        ws.title = "Census Data"
        
        # Header styling
        header_fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
        header_font = Font(bold=True, color="FFFFFF")
        header_alignment = Alignment(horizontal="center", vertical="center")
        
        # Write headers
        for idx, header in enumerate(CensusExcelHandler.HEADER_ROW, start=1):
            cell = ws.cell(row=1, column=idx, value=header)
            cell.fill = header_fill
            cell.font = header_font
            cell.alignment = header_alignment
        
        # Add example data (family-grouped format)
        # Family heading example
        ws.append([
            "Lakawon",
            "HERONS AND EGRETS",
            "",  # No species name for family heading
            "", "", "", "", "", "", "", "", "", "", "", ""  # Empty monthly counts
        ])
        
        # Species examples under family
        ws.append([
            "Lakawon",
            "HERONS AND EGRETS",
            "Chinese Egret",
            15,  # January
            12,  # February
            8,   # March
            22,  # April
            18,  # May
            25,  # June
            30,  # July
            28,  # August
            35,  # September
            40,  # October
            45,  # November
            38,  # December
            316  # Year Total
        ])
        ws.append([
            "Lakawon",
            "HERONS AND EGRETS",
            "Black-faced Spoonbill",
            5,   # January
            8,   # February
            12,  # March
            15,  # April
            18,  # May
            20,  # June
            22,  # July
            25,  # August
            28,  # September
            30,  # October
            23,  # November
            20,  # December
            226  # Year Total
        ])

        # Adjust column widths (family-grouped format)
        ws.column_dimensions['A'].width = 15  # Site
        ws.column_dimensions['B'].width = 25  # Family
        ws.column_dimensions['C'].width = 30  # Species Name
        ws.column_dimensions['D'].width = 10  # January
        ws.column_dimensions['E'].width = 10  # February
        ws.column_dimensions['F'].width = 10  # March
        ws.column_dimensions['G'].width = 10  # April
        ws.column_dimensions['H'].width = 10  # May
        ws.column_dimensions['I'].width = 10  # June
        ws.column_dimensions['J'].width = 10  # July
        ws.column_dimensions['K'].width = 10  # August
        ws.column_dimensions['L'].width = 10  # September
        ws.column_dimensions['M'].width = 10  # October
        ws.column_dimensions['N'].width = 10  # November
        ws.column_dimensions['O'].width = 10  # December
        ws.column_dimensions['P'].width = 12  # Year Total

        # Add instructions sheet
        ws_instructions = wb.create_sheet("Instructions")
        instructions = [
            ["Census Data Import Instructions - Family-Grouped Format"],
            [""],
            ["Column Requirements:"],
            ["Site", "Must match existing site name exactly (case-sensitive) - e.g., 'Lakawon'"],
            ["Family", "Bird family/category (e.g., 'HERONS AND EGRETS', 'SHOREBIRDS')"],
            ["Species Name", "Common or scientific name (leave empty for family heading rows)"],
            ["January-December", "Monthly counts (numbers only, leave blank if no observations)"],
            ["Year Total", "Sum of all monthly counts (auto-calculated if left blank)"],
            [""],
            ["Data Structure:"],
            ["- Family heading rows: Leave Species Name empty, leave counts empty"],
            ["- Species rows: Fill in species name and monthly counts"],
            ["- Monthly counts: Use numbers only (0, 5, 12, etc.)"],
            ["- Missing data: Leave cells blank (not zero)"],
            ["- Year Total: Will be calculated automatically if left blank"],
            [""],
            ["Important Notes:"],
            ["- Family groupings help organize related species"],
            ["- Each species gets individual monthly counts"],
            ["- Blank monthly cells = no observations that month"],
            ["- Species names will be validated against the database"],
            ["- If a species is not found, it will be created automatically"],
            ["- Site names must match exactly (case-sensitive)"],
            [""],
            ["Example Usage:"],
            ["- Row 1: Family heading (Site=Lakawon, Family=HERONS AND EGRETS, Species Name=empty)"],
            ["- Row 2: Species (Site=Lakawon, Family=HERONS AND EGRETS, Species Name=Chinese Egret, counts=15,12,8...)"],
            ["- Row 3: Species (Site=Lakawon, Family=HERONS AND EGRETS, Species Name=Black-faced Spoonbill, counts=5,8,12...)"],
        ]
        
        for row_idx, row_data in enumerate(instructions, start=1):
            for col_idx, value in enumerate(row_data, start=1):
                cell = ws_instructions.cell(row=row_idx, column=col_idx, value=value)
                if row_idx == 1:
                    cell.font = Font(bold=True, size=14)
                elif row_idx in [3, 13]:
                    cell.font = Font(bold=True)
        
        ws_instructions.column_dimensions['A'].width = 25
        ws_instructions.column_dimensions['B'].width = 60
        
        return wb
    
    @staticmethod
    def validate_row(row_data: Dict, row_num: int) -> Tuple[bool, str]:
        """
        Validate a single row of data (supports both family-grouped and standard formats)
        Returns: (is_valid, error_message)
        """
        # Check if this is a family heading row (no species name) - permissive validation
        is_family_heading = not row_data.get('species_name') or str(row_data.get('species_name', '')).strip() == ''
        
        if is_family_heading:
            # Family heading row - permissive (skip strict validation)
            return True, ""
        
        # Data row - apply strict validation
        
        # Check required fields for standard format (when standard format fields are present)
        if 'site_name' in row_data or 'year' in row_data or 'month' in row_data or 'count' in row_data:
            # Standard format validation - check required fields
            required_fields = []
            # If any standard format field exists, validate all standard format requirements
            if 'site_name' in row_data or 'year' in row_data:
                required_fields = ['site_name', 'year', 'month', 'species_name', 'count']
                # census_date required if year/month format is used
                if 'year' in row_data and 'month' in row_data:
                    required_fields.append('census_date')
            
            missing_fields = []
            for field in required_fields:
                value = row_data.get(field)
                if value is None or str(value).strip() == '':
                    missing_fields.append(field)
            
            if missing_fields:
                return False, f"Row {row_num}: Missing required field(s): {', '.join(missing_fields)}"
            
            site_name = row_data.get('site_name', '').strip()
            if site_name:
                # Check site exists
                if not Site.objects.filter(name=site_name, is_archived=False).exists():
                    return False, f"Row {row_num}: Site '{site_name}' not found"
            
            # Validate year
            year = row_data.get('year')
            if year is not None:
                try:
                    year_int = int(year)
                    if year_int < 1900 or year_int > 2100:
                        return False, f"Row {row_num}: Invalid year '{year}' - must be between 1900 and 2100"
                except (ValueError, TypeError):
                    return False, f"Row {row_num}: Invalid year '{year}' - must be a number"
            
            # Validate month
            month = row_data.get('month')
            if month is not None:
                try:
                    month_int = int(month)
                    if month_int < 1 or month_int > 12:
                        return False, f"Row {row_num}: Month must be between 1-12, got '{month}'"
                except (ValueError, TypeError):
                    return False, f"Row {row_num}: Invalid month '{month}' - must be a number"
            
            # Validate count
            count = row_data.get('count')
            if count is not None:
                try:
                    count_int = int(count)
                    if count_int <= 0:
                        return False, f"Row {row_num}: Count must be a positive number, got '{count}'"
                except (ValueError, TypeError):
                    return False, f"Row {row_num}: Invalid count '{count}' - must be a number"
        
        # Validate species name
        species_name = row_data.get('species_name', '').strip()
        if not species_name:
            return False, f"Row {row_num}: Species name required for data rows"
        
        # Family-grouped format: Validate monthly counts (blank values treated as 0)
        monthly_fields = ['january', 'february', 'march', 'april', 'may', 'june',
                         'july', 'august', 'september', 'october', 'november', 'december']
        
        for month_field in monthly_fields:
            value = row_data.get(month_field)
            if value is not None:
                value_str = str(value).strip()
                if value_str != "":
                    try:
                        count = int(value_str)
                        if count < 0:
                            return False, f"Row {row_num}: {month_field.title()} count cannot be negative"
                    except (ValueError, TypeError):
                        return False, f"Row {row_num}: {month_field.title()} contains invalid value '{value}'"
        
        # Validate year_total if provided
        year_total = row_data.get('year_total')
        if year_total is not None:
            year_total_str = str(year_total).strip()
            if year_total_str != "":
                try:
                    total_value = int(year_total_str)
                    if total_value < 0:
                        return False, f"Row {row_num}: Year Total cannot be negative"
                except (ValueError, TypeError):
                    return False, f"Row {row_num}: Year Total contains invalid value '{year_total}'"
        
        return True, ""
    
    @staticmethod
    def preview_import(file, user) -> Dict:
        """
        Preview import data without actually saving to database
        Returns summary of what would be imported
        """
        try:
            # First, detect the Excel file structure
            structure = CensusExcelHandler.detect_excel_structure(file)
            
            # Reset file pointer; load with rich_text=True to detect italic (scientific name) in species cells
            file.seek(0)
            wb = load_workbook(file, data_only=True, rich_text=True)
            ws = wb.active
            
            # Preview data
            preview_data = {
                'sites': set(),
                'years': set(),
                'months': set(),
                'species': set(),
                'absent_species': set(),  # Species with zero counts
                'total_observations': 0,
                'total_birds': 0,
                'monthly_totals': {
                    'january': 0, 'february': 0, 'march': 0, 'april': 0,
                    'may': 0, 'june': 0, 'july': 0, 'august': 0,
                    'september': 0, 'october': 0, 'november': 0, 'december': 0
                },
                'errors': [],
                'warnings': [],
                'preview_rows': [],  # Store actual Excel rows for display
                'detected_structure': structure
                # Note: file object will be handled separately
            }
            
            # Process rows using detected structure (values_only=False so we can read italic from species cell)
            data_start_row = structure['data_start_row'] or 8
            for row_num, row in enumerate(ws.iter_rows(min_row=data_start_row, values_only=False), start=data_start_row):
                row_values = [c.value for c in row]
                if not any(row_values):  # Skip empty rows
                    continue
                
                # Extract data based on detected structure
                species_col = structure['columns'].get('species', 'A')
                species_col_idx = ord(species_col) - 65
                
                # Get species name: use italic-aware parser (italic = scientific, non-italic = common)
                species_cell = row[species_col_idx] if species_col_idx < len(row) else None
                species_info = extract_species_info_from_cell(species_cell)
                common_name = (species_info.get('common_name') or '').strip()
                scientific_name = (species_info.get('scientific_name') or '').strip()
                # Fallback: full cell text if parser returned no common name (e.g. plain string cell)
                if not common_name and species_col_idx < len(row_values):
                    raw = row_values[species_col_idx]
                    common_name = " ".join(str(raw).split()) if raw is not None else ""
                species_name = common_name
                
                # Skip header/total rows
                if not species_name or species_name.upper() in ['SPECIES', 'TOTAL', 'SPECIES NAME']:
                    continue
                
                # Skip only known full section-header rows (not single-word names like Rails, Gulls, Tern)
                family_headings = [
                    'HERONS AND EGRETS', 'SHOREBIRDS-WADERS', 'RAILS, GALLINULES & COOTS',
                    'GULLS, TERNS & SKIMMERRS', 'ADDITIONAL SPECIES',
                    'CORMORANTS & DARTERS', 'GEESE & DUCKS', 'CRANES', 'IBISES & SPOONBILLS',
                    'FINFOOT & JACANAS', 'STORKS',
                ]
                if species_name.upper().strip() in family_headings:
                    continue
                
                # Get site name
                if structure['has_site_column'] and 'site' in structure['columns']:
                    site_col = structure['columns']['site']
                    site_col_idx = ord(site_col) - 65
                    site_name = str(row_values[site_col_idx]).strip() if site_col_idx < len(row_values) and row_values[site_col_idx] else ''
                else:
                    site_name = structure['site_name'] or 'DEFAULT_SITE'
                
                # Get family if available
                family_name = ''
                if structure['has_family_column'] and 'family' in structure['columns']:
                    family_col = structure['columns']['family']
                    family_col_idx = ord(family_col) - 65
                    family_name = str(row_values[family_col_idx]).strip() if family_col_idx < len(row_values) and row_values[family_col_idx] else ''
                
                # If no family column, determine family from species name
                if not family_name:
                    species_upper = species_name.upper()
                    if any(pattern in species_upper for pattern in ['HERON', 'EGRET', 'BITTERN', 'NIGHT HERON', 'POND HERON', 'REEF EGRET']):
                        family_name = 'HERONS AND EGRETS'
                    elif any(pattern in species_upper for pattern in ['SANDPIPER', 'PLOVER', 'GODWIT', 'CURLEW', 'WHIMBREL', 'REDSHANK', 'GREENSHANK', 'TATTLER', 'TURNSTONE', 'KNOT', 'STINT', 'DOWITCHER', 'PHALAROPE', 'STILT', 'SNIPE', 'AVOCET']):
                        family_name = 'SHOREBIRDS-WADERS'
                    elif any(pattern in species_upper for pattern in ['RAIL', 'CRAKE', 'GALLINULE', 'COOT', 'MOORHEN', 'WATER HEN', 'WATERCOCK']):
                        family_name = 'RAILS, GALLINULES & COOTS'
                    elif any(pattern in species_upper for pattern in ['GULL', 'TERN', 'SKIMMER']):
                        family_name = 'GULLS, TERNS & SKIMMERRS'
                    elif any(pattern in species_upper for pattern in ['KITE', 'KINGFISHER', 'SWALLOW', 'OSPREY', 'DOVE', 'PIGEON', 'OWL', 'EAGLE', 'HAWK', 'FALCON', 'UNIDENTIFIED']):
                        family_name = 'ADDITIONAL SPECIES'
                    else:
                        family_name = 'ADDITIONAL SPECIES'
                
                # Create row data for preview display
                row_data = {
                    'site': site_name,
                    'family': family_name,
                    'species_name': species_name,
                    'scientific_name': scientific_name or None,
                }
                
                # Add monthly counts
                month_names = {1: 'january', 2: 'february', 3: 'march', 4: 'april',
                             5: 'may', 6: 'june', 7: 'july', 8: 'august',
                             9: 'september', 10: 'october', 11: 'november', 12: 'december'}
                
                monthly_sum = 0  # Track sum of monthly counts for validation
                
                for month_num, month_col in structure['month_columns'].items():
                    month_field = month_names.get(month_num, f'month_{month_num}')
                    month_col_idx = ord(month_col) - 65
                    if month_col_idx < len(row_values):
                        count_value = row_values[month_col_idx]
                        if count_value is not None:
                            try:
                                count = int(count_value)
                                row_data[month_field] = count
                                monthly_sum += count
                            except (ValueError, TypeError):
                                row_data[month_field] = 0
                        else:
                            row_data[month_field] = 0
                    else:
                        row_data[month_field] = 0
                
                # Read Year Total column (if available in standard format)
                if 'year_total_column' in structure and structure['year_total_column']:
                    year_total_col = structure['year_total_column']
                    year_total_col_idx = ord(year_total_col) - 65
                    if year_total_col_idx < len(row_values):
                        year_total_value = row_values[year_total_col_idx]
                        if year_total_value is not None:
                            try:
                                year_total = int(year_total_value)
                                row_data['year_total'] = year_total
                                
                                # Validate: Year Total should equal sum of monthly counts
                                if monthly_sum > 0 and year_total != monthly_sum:
                                    # Store warning but don't fail
                                    row_data['year_total_mismatch'] = True
                                    row_data['calculated_total'] = monthly_sum
                            except (ValueError, TypeError):
                                row_data['year_total'] = None
                        else:
                            row_data['year_total'] = None
                    else:
                        row_data['year_total'] = None
                else:
                    # For legacy format, calculate year total from monthly sum
                    row_data['year_total'] = monthly_sum if monthly_sum > 0 else None
                
                # Store preview row for display (use None for empty values to work with template filters)
                def clean_value(val):
                    """Convert empty/None values to None, keep valid values as strings for display"""
                    if val is None:
                        return None
                    if isinstance(val, str):
                        val = val.strip()
                        return None if val == '' else val
                    # Convert numbers to strings for display
                    return str(val) if val != '' else None
                
                preview_row = {
                    'row_num': row_num,
                    'site': clean_value(row_data.get('site')),
                    'family': clean_value(row_data.get('family')),
                    'species_name': clean_value(row_data.get('species_name')),
                    'scientific_name': clean_value(row_data.get('scientific_name')),
                    'year_total': clean_value(row_data.get('year_total')),
                    'monthly_counts': {
                        'January': clean_value(row_data.get('january')),
                        'February': clean_value(row_data.get('february')),
                        'March': clean_value(row_data.get('march')),
                        'April': clean_value(row_data.get('april')),
                        'May': clean_value(row_data.get('may')),
                        'June': clean_value(row_data.get('june')),
                        'July': clean_value(row_data.get('july')),
                        'August': clean_value(row_data.get('august')),
                        'September': clean_value(row_data.get('september')),
                        'October': clean_value(row_data.get('october')),
                        'November': clean_value(row_data.get('november')),
                        'December': clean_value(row_data.get('december')),
                    },
                    'is_family_heading': not row_data.get('species_name'),
                    'error': None
                }
                
                # Basic validation
                if not species_name:
                    preview_data['errors'].append(f"Row {row_num}: Missing species name")
                    continue
                
                if not site_name:
                    preview_data['errors'].append(f"Row {row_num}: Missing site name")
                    continue
                
                preview_data['preview_rows'].append(preview_row)
                
                # Extract preview information
                site_name = (row_data.get('site') or '').strip()
                species_name = (row_data.get('species_name') or '').strip()
                family = (row_data.get('family') or '').strip()
                
                preview_data['sites'].add(site_name)
                # Only add species if it's not a family heading row or TOTAL row
                if species_name and species_name.upper() != 'TOTAL':
                    # Calculate total count for this species
                    total_count = 0
                    monthly_counts = preview_row['monthly_counts']
                    for month, count in monthly_counts.items():
                        if count and count != '-':
                            try:
                                total_count += int(count)
                            except (ValueError, TypeError):
                                pass
                    
                    # Mark as absent if no counts
                    if total_count == 0:
                        preview_data['absent_species'].add(species_name)
                    else:
                        preview_data['species'].add(species_name)
                    # print(f"DEBUG: Adding species: '{species_name}'")
                
                # Count observations and birds using monthly data (Option 2 approach)
                if species_name:  # Only process species rows (not family headings)
                    # Skip TOTAL rows - these represent monthly/yearly totals, not individual species
                    if species_name.upper() == 'TOTAL':
                        continue
                    
                    monthly_fields = ['january', 'february', 'march', 'april', 'may', 'june',
                                     'july', 'august', 'september', 'october', 'november', 'december']
                    
                    has_monthly_data = False
                    
                    for month_field in monthly_fields:
                        count_value = row_data.get(month_field)
                        if count_value is not None:
                            count_value = str(count_value).strip()
                            if count_value != "":
                                try:
                                    count = int(count_value)
                                    if count > 0:
                                        # Add to monthly totals (sum across all species)
                                        preview_data['monthly_totals'][month_field] += count
                                        has_monthly_data = True
                                        preview_data['months'].add(month_field.title())
                                except (ValueError, TypeError):
                                    pass
                    
                    # Count species with any monthly data
                    if has_monthly_data:
                        preview_data['total_observations'] += 1
                
                # Extract year from the data (assuming current year for preview)
                from datetime import datetime
                preview_data['years'].add(datetime.now().year)
            
            # Convert sets to sorted lists for display
            preview_data['sites'] = sorted(list(preview_data['sites']))
            preview_data['years'] = sorted(list(preview_data['years']))
            preview_data['months'] = sorted(list(preview_data['months']))
            preview_data['species'] = sorted(list(preview_data['species']))
            preview_data['absent_species'] = sorted(list(preview_data['absent_species']))
            
            # Check for existing sites
            existing_sites = Site.objects.filter(name__in=preview_data['sites']).values_list('name', flat=True)
            new_sites = [site for site in preview_data['sites'] if site not in existing_sites]
            
            if new_sites:
                preview_data['warnings'].append(f"New sites will be created: {', '.join(new_sites)}")
            
            # Check for existing species
            existing_species = Species.objects.filter(name__in=preview_data['species']).values_list('name', flat=True)
            new_species = [species for species in preview_data['species'] if species not in existing_species]
            
            if new_species:
                if len(new_species) <= 5:
                    species_list = ', '.join(new_species)
                    preview_data['warnings'].append(f"New species will be created: {species_list}")
                else:
                    preview_data['warnings'].append(f"New species will be created: {len(new_species)} species")
            
            # Calculate total birds from monthly totals (sum of all monthly totals)
            preview_data['total_birds'] = sum(preview_data['monthly_totals'].values())
            # Count species data rows (rows with a species name) vs unique species (same name in multiple rows = 1 species)
            preview_data['species_row_count'] = sum(1 for r in preview_data['preview_rows'] if r.get('species_name'))
            preview_data['unique_species_count'] = len(preview_data['species'])
            
            return preview_data
            
        except Exception as e:
            raise ExcelImportError(f"Error previewing Excel file: {str(e)}")

    @staticmethod
    def detect_excel_structure(file) -> Dict:
        """
        Automatically detect Excel file structure
        Supports two formats:
        
        Format 1 (Standard - Preferred):
        - Row 1: Headers (Site, Family, Species Name, Jan...Dec, Year Total)
        - Column A: Site, Column B: Family, Column C: Species Name
        - Columns D-O: Monthly counts (January to December)
        - Column P: Year Total
        
        Format 2 (Legacy multi-year):
        - Row 8: Headers (SPECIES, SEPTEMBER, OCTOBER, NOVEMBER, TOTAL, ...)
        - Column A: Species Name
        - Columns B-D: Monthly counts (varies by year/site section)
        """
        try:
            wb = load_workbook(file, data_only=True)
            ws = wb.active
            
            # Reset file pointer
            file.seek(0)
            
            # Check row 1 for standard format headers
            row1 = list(ws.iter_rows(min_row=1, max_row=1, values_only=True))[0]
            row1_str = ' '.join([str(cell).upper() for cell in row1 if cell])
            
            # Check if row 1 has the standard format (Site, Family, Species Name)
            if 'SITE' in row1_str and 'FAMILY' in row1_str and 'SPECIES' in row1_str:
                # Standard format detected
                structure = {
                    'header_row': 1,
                    'data_start_row': 2,
                    'columns': {
                        'site': 'A',           # Column A: Site
                        'family': 'B',         # Column B: Family
                        'species': 'C',        # Column C: Species Name
                    },
                    'has_site_column': True,
                    'has_family_column': True,
                    'month_columns': {
                        1: 'D',   # January
                        2: 'E',   # February
                        3: 'F',   # March
                        4: 'G',   # April
                        5: 'H',   # May
                        6: 'I',   # June
                        7: 'J',   # July
                        8: 'K',   # August
                        9: 'L',   # September
                        10: 'M',  # October
                        11: 'N',  # November
                        12: 'O',  # December
                    },
                    'year_total_column': 'P',  # Column P: Year Total
                    'site_name': None,
                    'format_type': 'standard'
                }
            else:
                # Legacy format - check row 8
                structure = {
                    'header_row': 8,
                    'data_start_row': 11,
                    'columns': {
                        'species': 'A',        # Column A: Species Name
                    },
                    'has_site_column': False,
                    'has_family_column': False,
                    'month_columns': {
                        9: 'B',   # September (column B, index 1)
                        10: 'C',  # October (column C, index 2)
                        11: 'D',  # November (column D, index 3)
                    },
                    'site_name': None,
                    'format_type': 'legacy'
                }
                
                # Try to detect site name from filename for legacy format
                if hasattr(file, 'name'):
                    filename = file.name.upper()
                    if 'DAGA' in filename:
                        structure['site_name'] = 'DAGA'
                    elif 'LAKAWON' in filename:
                        structure['site_name'] = 'LAKAWON'
            
            return structure
            
        except Exception as e:
            raise ExcelImportError(f"Error detecting Excel structure: {str(e)}")

    @staticmethod
    def import_from_excel(file, user, import_year=None, site_coordinates=None, import_months=None, target_site=None) -> Dict:
        """
        Import census data from Excel file (flexible format detection)
        Args:
            file: UploadedFile object
            user: User object (for lead_observer)
            import_year: Year for the data (optional, defaults to current year)
            site_coordinates: Dict of site_name -> "lat, lng" coordinates (optional)
            import_months: List of month numbers to import (optional, defaults to all detected months)
            target_site: Site name to use if no site column detected (optional)
        Returns: Dict with success/error statistics
        """
        try:
            # First, detect the Excel file structure
            structure = CensusExcelHandler.detect_excel_structure(file)
            
            # Reset file pointer; load with rich_text=True to detect italic (scientific name) in species cells
            file.seek(0)
            wb = load_workbook(file, data_only=True, rich_text=True)
            ws = wb.active
            
            results = {
                'total_rows': 0,
                'successful': 0,
                'skipped': 0,
                'errors': [],
                'info_messages': [],  # For non-error messages
                'created_census': 0,
                'created_observations': 0,
                'created_species': 0,
                'matched_species': 0,  # Matched to existing (not newly created)
                'ai_matches': 0,
                'created_census_ids': [],  # For revert-import: IDs of census records created
            }
            
            # Group observations by (site, month, year) to create census records
            census_groups = {}
            
            # Determine which months to import
            available_months = list(structure['month_columns'].keys())
            if import_months:
                months_to_import = [m for m in import_months if m in available_months]
            else:
                months_to_import = available_months
            
            results['info_messages'].append(f"Detected months: {available_months}")
            results['info_messages'].append(f"Importing months: {months_to_import}")

            # Read data rows (values_only=False so we can read italic from species cell)
            data_start_row = structure['data_start_row'] or 8
            for row_num, row in enumerate(ws.iter_rows(min_row=data_start_row, values_only=False), start=data_start_row):
                row_values = [c.value for c in row]
                if not any(row_values):  # Skip empty rows
                    continue
                
                results['total_rows'] += 1

                # Extract data based on detected structure
                species_col = structure['columns'].get('species', 'A')
                species_col_idx = ord(species_col) - 65
                
                # Get species: italic-aware (italic = scientific, non-italic = common)
                species_cell = row[species_col_idx] if species_col_idx < len(row) else None
                species_info = extract_species_info_from_cell(species_cell)
                common_name = (species_info.get('common_name') or '').strip()
                scientific_name = (species_info.get('scientific_name') or '').strip()
                if not common_name and species_col_idx < len(row_values):
                    raw = row_values[species_col_idx]
                    common_name = " ".join(str(raw).split()) if raw is not None else ""
                species_name = common_name
                
                # Skip header/total rows (don't count as skipped)
                if not species_name or species_name.upper() in ['SPECIES', 'TOTAL', 'SPECIES NAME']:
                    results['total_rows'] -= 1  # Don't count header rows
                    continue
                
                # Skip only known full section-header rows (do not skip single-word names that could be species)
                family_headings = [
                    'HERONS AND EGRETS', 'SHOREBIRDS-WADERS', 'RAILS, GALLINULES & COOTS',
                    'GULLS, TERNS & SKIMMERRS', 'ADDITIONAL SPECIES',
                    'CORMORANTS & DARTERS', 'GEESE & DUCKS', 'CRANES', 'IBISES & SPOONBILLS',
                    'FINFOOT & JACANAS', 'STORKS',
                ]
                if species_name.upper().strip() in family_headings:
                    results['total_rows'] -= 1  # Don't count family headings
                    continue
                
                # Get site name
                if structure['has_site_column'] and 'site' in structure['columns']:
                    site_col = structure['columns']['site']
                    site_col_idx = ord(site_col) - 65
                    site_name = str(row_values[site_col_idx]).strip() if site_col_idx < len(row_values) and row_values[site_col_idx] else ''
                else:
                    site_name = target_site or structure['site_name'] or 'DEFAULT_SITE'
                
                # Get family if available
                family_name = ''
                if structure['has_family_column'] and 'family' in structure['columns']:
                    family_col = structure['columns']['family']
                    family_col_idx = ord(family_col) - 65
                    family_name = str(row_values[family_col_idx]).strip() if family_col_idx < len(row_values) and row_values[family_col_idx] else ''
                
                # If no family column, determine family from species name
                if not family_name:
                    species_upper = species_name.upper()
                    if any(pattern in species_upper for pattern in ['HERON', 'EGRET', 'BITTERN', 'NIGHT HERON', 'POND HERON', 'REEF EGRET']):
                        family_name = 'HERONS AND EGRETS'
                    elif any(pattern in species_upper for pattern in ['SANDPIPER', 'PLOVER', 'GODWIT', 'CURLEW', 'WHIMBREL', 'REDSHANK', 'GREENSHANK', 'TATTLER', 'TURNSTONE', 'KNOT', 'STINT', 'DOWITCHER', 'PHALAROPE', 'STILT', 'SNIPE', 'AVOCET']):
                        family_name = 'SHOREBIRDS-WADERS'
                    elif any(pattern in species_upper for pattern in ['RAIL', 'CRAKE', 'GALLINULE', 'COOT', 'MOORHEN', 'WATER HEN', 'WATERCOCK']):
                        family_name = 'RAILS, GALLINULES & COOTS'
                    elif any(pattern in species_upper for pattern in ['GULL', 'TERN', 'SKIMMER']):
                        family_name = 'GULLS, TERNS & SKIMMERRS'
                    elif any(pattern in species_upper for pattern in ['KITE', 'KINGFISHER', 'SWALLOW', 'OSPREY', 'DOVE', 'PIGEON', 'OWL', 'EAGLE', 'HAWK', 'FALCON', 'UNIDENTIFIED']):
                        family_name = 'ADDITIONAL SPECIES'
                    else:
                        family_name = 'ADDITIONAL SPECIES'
                
                # Basic validation
                if not species_name:
                    results['errors'].append(f"Row {row_num}: Missing species name")
                    results['skipped'] += 1
                    continue
                
                if not site_name:
                    results['errors'].append(f"Row {row_num}: Missing site name")
                    results['skipped'] += 1
                    continue
                
                # Skip TOTAL rows - these represent monthly/yearly totals, not individual species
                if species_name.upper() == 'TOTAL':
                    results['successful'] += 1  # TOTAL rows are valid but don't create observations
                    continue
                
                # Find or create species (common name + optional scientific from italic)
                try:
                    species = find_or_create_species(
                        common_name or species_name,
                        family_name,
                        row_num,
                        results,
                        scientific_name_override=scientific_name or None,
                    )
                except Exception as e:
                    # If creation failed, skip this row and report so user sees why species is missing
                    results["errors"].append(
                        f"Row {row_num}: Could not find or create species '{species_name}': {e}"
                    )
                    results["skipped"] += 1
                    continue
                
                # Update existing species with missing fields (family already handled in find_or_create_species)
                if species:
                    updated_fields = []
                    
                    # Update IUCN status if missing (use mapping)
                    if not species.iucn_status:
                        iucn_status = get_iucn_status(species.name)
                        if iucn_status:
                            species.iucn_status = iucn_status
                            updated_fields.append('iucn_status')
                            results['info_messages'].append(f"Row {row_num}: Updated IUCN status for '{species.name}' to {iucn_status}")
                    
                    # Save if any fields were updated
                    if updated_fields:
                        species.save(update_fields=updated_fields)
                
                # Prepare site - use detected/imported site name
                # site_name already determined earlier based on Excel structure
                # (either from site column, filename, or fallback to provided target_site)
                # Keep this value instead of forcing a specific default (e.g., DAGA)
                # This ensures new sites like "CADIZ VIEJO" are created correctly.
                site_name = site_name or target_site or structure.get('site_name') or 'DEFAULT_SITE'
                
                # Get coordinates for this site (if provided)
                site_coords = '0.0, 0.0'  # Default coordinates
                if site_coordinates and site_name in site_coordinates:
                    site_coords = site_coordinates[site_name]
                
                site, created = Site.objects.get_or_create(
                    name__iexact=site_name,
                    defaults={
                        'name': site_name,
                        'status': 'active',
                        'coordinates': site_coords,
                        'description': f'Site created during import from Excel data'
                    }
                )
                if created:
                    results['info_messages'].append(
                        f"Created new site '{site_name}' automatically"
                    )

                # Process monthly counts for detected months (use row_values: cells are in row, values in row_values)
                monthly_data = []
                total_count = 0
                for month_num in months_to_import:
                    if month_num in structure['month_columns']:
                        month_col = structure['month_columns'][month_num]
                        month_col_idx = ord(month_col) - 65
                        if month_col_idx < len(row_values):
                            count_value = row_values[month_col_idx]
                            monthly_data.append((month_num, count_value))
                            
                            # Calculate total count for this species
                            if count_value is not None:
                                try:
                                    count = int(str(count_value).strip())
                                    total_count += count
                                except (ValueError, TypeError):
                                    pass
                
                # Process all species rows including zero counts - Species management and census
                # accuracy require every species in the form to be imported (AGENTS.md §6.1)
                
                # Determine year from data (use provided year or current year)
                import datetime
                current_year = int(import_year) if import_year else datetime.datetime.now().year
                
                for month_num, count_value in monthly_data:
                    # Handle whitespace, empty, and dash (no data) - treat as 0 for census accuracy
                    if count_value is not None:
                        count_value = str(count_value).strip()
                        if count_value in ("", "-", "–", "—"):
                            count_value = "0"
                    if count_value is not None and str(count_value).strip() != "":
                        try:
                            count = int(count_value)
                            if count >= 0:  # Create observations for 0 and positive counts
                                # Create census key for this month
                                census_key = (site.id, current_year, month_num)
                                
                                # Group observations by site/year/month
                                if census_key not in census_groups:
                                    census_groups[census_key] = {
                                        'site': site,
                                        'year': current_year,
                                        'month': month_num,
                                        'observations': []
                                    }
                                
                                # Add observation to group
                                month_names = {1: 'January', 2: 'February', 3: 'March', 4: 'April',
                                             5: 'May', 6: 'June', 7: 'July', 8: 'August',
                                             9: 'September', 10: 'October', 11: 'November', 12: 'December'}
                                census_groups[census_key]['observations'].append({
                                    'species': species,
                                    'species_name': species.name,
                                    'family': family_name,
                                    'count': count,
                                    'row_num': row_num,
                                    'month_name': month_names.get(month_num, f'Month {month_num}')
                                })
                        except (ValueError, TypeError):
                            month_names = {1: 'January', 2: 'February', 3: 'March', 4: 'April',
                                         5: 'May', 6: 'June', 7: 'July', 8: 'August',
                                         9: 'September', 10: 'October', 11: 'November', 12: 'December'}
                            results['errors'].append(
                                f"Row {row_num}: Invalid count '{count_value}' for {month_names.get(month_num, f'Month {month_num}')}"
                            )
                            results['skipped'] += 1
            
            # Create census records with observations
            with transaction.atomic():
                for census_key, census_data in census_groups.items():
                    # Get or create CensusYear
                    year_obj, _ = CensusYear.objects.get_or_create(
                        site=census_data['site'],
                        year=census_data['year']
                    )
                    
                    # Get or create CensusMonth
                    month_obj, _ = CensusMonth.objects.get_or_create(
                        year=year_obj,
                        month=census_data['month']
                    )
                    
                    # Create census record for the 15th of the month (mid-month date)
                    census_date = datetime.date(
                        census_data['year'], 
                        census_data['month'], 
                        15
                    )
                    
                    # Check if census already exists for this date
                    census, created = Census.objects.get_or_create(
                        month=month_obj,
                        census_date=census_date,
                        defaults={
                            'lead_observer': user,
                        }
                    )
                    
                    if created:
                        results['created_census'] += 1
                        results['created_census_ids'].append(census.id)
                    
                    # Add observations (allow multiple species for same census)
                    for obs_data in census_data['observations']:
                        CensusObservation.objects.create(
                            census=census,
                            species=obs_data['species'],
                            species_name=obs_data['species_name'],
                            family=obs_data.get('family', ''),
                            count=obs_data['count']
                        )
                        results['created_observations'] += 1
                        results['successful'] += 1
            
            return results
            
        except Exception as e:
            raise ExcelImportError(f"Error processing Excel file: {str(e)}")
    
    @staticmethod
    def export_to_excel(filters: Dict = None) -> Workbook:
        """
        Export census data to Excel (family-grouped format)
        Args:
            filters: Dict with optional keys: site_id, year, month, start_date, end_date
        Returns: Workbook object
        """
        wb = Workbook()
        ws = wb.active
        ws.title = "Census Data Export"
        
        # Header styling
        header_fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
        header_font = Font(bold=True, color="FFFFFF")
        
        # Write headers
        for idx, header in enumerate(CensusExcelHandler.HEADER_ROW, start=1):
            cell = ws.cell(row=1, column=idx, value=header)
            cell.fill = header_fill
            cell.font = header_font
        
        # Build query
        observations = CensusObservation.objects.select_related(
            'census__month__year__site',
            'species'
        ).all()
        
        # Apply filters
        if filters:
            if filters.get('site_id'):
                observations = observations.filter(
                    census__month__year__site_id=filters['site_id']
                )
            if filters.get('year'):
                observations = observations.filter(
                    census__month__year__year=filters['year']
                )
            if filters.get('month'):
                observations = observations.filter(
                    census__month__month=filters['month']
                )
            if filters.get('start_date'):
                observations = observations.filter(
                    census__census_date__gte=filters['start_date']
                )
            if filters.get('end_date'):
                observations = observations.filter(
                    census__census_date__lte=filters['end_date']
                )
        
        # Group observations by site, species, and year for family-grouped export
        species_data = {}
        
        for obs in observations.order_by('census__month__year__site__name', 'species_name', 'census__month__year__year', 'census__month__month'):
            site_name = obs.census.month.year.site.name
            species_name = obs.species_name
            year = obs.census.month.year.year
            month = obs.census.month.month
            count = obs.count
            
            # Create key for grouping
            key = (site_name, species_name, year)
            
            if key not in species_data:
                species_data[key] = {
                    'site': site_name,
                    'species': species_name,
                    'year': year,
                    'family': 'BIRDS',  # Default family, could be enhanced later
                    'monthly_counts': {1: 0, 2: 0, 3: 0, 4: 0, 5: 0, 6: 0, 7: 0, 8: 0, 9: 0, 10: 0, 11: 0, 12: 0}
                }
            
            species_data[key]['monthly_counts'][month] = count
        
        # Write data in family-grouped format
        current_site = None
        current_family = None
        
        for key, data in species_data.items():
            site_name = data['site']
            species_name = data['species']
            family = data['family']
            year = data['year']
            monthly_counts = data['monthly_counts']
            
            # Add family heading if site or family changed
            if current_site != site_name or current_family != family:
                ws.append([
                    site_name,
                    family,
                    "",  # No species name for family heading
                    "", "", "", "", "", "", "", "", "", "", "", ""  # Empty monthly counts
                ])
                current_site = site_name
                current_family = family
            
            # Calculate year total
            year_total = sum(monthly_counts.values())
            
            # Write species row
            ws.append([
                site_name,
                family,
                species_name,
                monthly_counts[1],   # January
                monthly_counts[2],   # February
                monthly_counts[3],   # March
                monthly_counts[4],   # April
                monthly_counts[5],   # May
                monthly_counts[6],   # June
                monthly_counts[7],   # July
                monthly_counts[8],   # August
                monthly_counts[9],   # September
                monthly_counts[10],  # October
                monthly_counts[11],  # November
                monthly_counts[12],  # December
                year_total           # Year Total
            ])

        # Adjust column widths (family-grouped format)
        ws.column_dimensions['A'].width = 15  # Site
        ws.column_dimensions['B'].width = 25  # Family
        ws.column_dimensions['C'].width = 30  # Species Name
        ws.column_dimensions['D'].width = 10  # January
        ws.column_dimensions['E'].width = 10  # February
        ws.column_dimensions['F'].width = 10  # March
        ws.column_dimensions['G'].width = 10  # April
        ws.column_dimensions['H'].width = 10  # May
        ws.column_dimensions['I'].width = 10  # June
        ws.column_dimensions['J'].width = 10  # July
        ws.column_dimensions['K'].width = 10  # August
        ws.column_dimensions['L'].width = 10  # September
        ws.column_dimensions['M'].width = 10  # October
        ws.column_dimensions['N'].width = 10  # November
        ws.column_dimensions['O'].width = 10  # December
        ws.column_dimensions['P'].width = 12  # Year Total
        
        return wb


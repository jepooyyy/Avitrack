"""
DOCX Template Handler for Asian Waterfowl Census Form
Handles filling .docx templates with census data
"""
import os
from docx import Document
from django.conf import settings
from typing import Dict, List, Optional


class DocxTemplateHandler:
    """Handles filling DOCX templates with census data"""

    # Template file path
    TEMPLATE_PATH = os.path.join(
        settings.BASE_DIR, "ASIAN-WATERFOWL-CENSUS-FORM-NEW.docx"
    )

    # Field mappings for site details (Table 1) - use row/col only when within table size
    # total_species / total_birds are resolved dynamically (see _find_totals_cells)
    SITE_FIELD_MAPPINGS = {
        "site_name": {"table": 0, "row": 5, "col": 5},
        "province": {"table": 0, "row": 7, "col": 5},
        "nearest_town": {"table": 0, "row": 8, "col": 5},
        "coordinates": {"table": 0, "row": 9, "col": 2},
        "altitude": {"table": 0, "row": 6, "col": 5},
        "area": {"table": 0, "row": 7, "col": 5},
        "site_code": {"table": 0, "row": 9, "col": 4},
        "time_started": {"table": 0, "row": 9, "col": 6},
        "time_ended": {"table": 0, "row": 10, "col": 6},
    }

    def __init__(self, template_path: Optional[str] = None):
        """Initialize with template path"""
        self.template_path = template_path or self.TEMPLATE_PATH
        if not os.path.exists(self.template_path):
            raise FileNotFoundError(f"Template not found: {self.template_path}")

    def load_template(self) -> Document:
        """Load the DOCX template"""
        return Document(self.template_path)

    def _find_totals_cells(self, table) -> Dict[str, Optional[tuple]]:
        """
        Find (row_idx, col_idx) for total_species and total_birds by scanning
        table cell text. Returns 0-based indices. Value goes in same row, next column.
        """
        result = {"total_species": None, "total_birds": None}

        for row_idx, row in enumerate(table.rows):
            for col_idx, cell in enumerate(row.cells):
                low = (cell.text or "").strip().lower()
                if not low:
                    continue
                if col_idx + 1 >= len(row.cells):
                    continue
                # "TOTAL NO. OF BIRDS SPECIES" -> fill next cell with total_species
                if "species" in low and ("total" in low or "no." in low) and "counted" not in low:
                    result["total_species"] = (row_idx, col_idx + 1)
                # "TOTAL NO. OF BIRDS COUNTED" -> fill next cell with total_birds
                if "counted" in low and ("total" in low or "no." in low or "birds" in low):
                    result["total_birds"] = (row_idx, col_idx + 1)

        return result

    def fill_site_details(self, doc: Document, site_data: Dict) -> None:
        """Fill site details in Table 1"""
        import logging
        logger = logging.getLogger(__name__)
        
        # Validate template structure before proceeding
        if len(doc.tables) == 0:
            logger.error("DOCX template has no tables. Cannot fill site details.")
            raise ValueError("DOCX template structure invalid: no tables found")
        
        table_index = 0  # Use Table 1 (0-based index)
        if table_index >= len(doc.tables):
            logger.error(f"DOCX template has only {len(doc.tables)} table(s), but trying to access table index {table_index}")
            raise ValueError(f"DOCX template structure invalid: table index {table_index} does not exist")
        
        table1 = doc.tables[table_index]
        max_rows = len(table1.rows)
        
        # Validate table structure upfront
        if max_rows == 0:
            logger.error("Table 1 has no rows. Cannot fill site details.")
            raise ValueError("DOCX template structure invalid: Table 1 has no rows")

        # Helper function to safely fill a cell with validation
        def safe_fill_cell(field_key):
            if field_key not in site_data:
                return  # Skip if field not in data
            
            if field_key not in self.SITE_FIELD_MAPPINGS:
                logger.warning(f"Field '{field_key}' not found in SITE_FIELD_MAPPINGS. Skipping.")
                return
            
            mapping = self.SITE_FIELD_MAPPINGS[field_key]
            table_idx = mapping.get("table", 0)
            row = mapping.get("row")
            col = mapping.get("col")
            
            # Validate table index
            if table_idx >= len(doc.tables):
                logger.error(f"Invalid table index {table_idx} for field '{field_key}'. Template has only {len(doc.tables)} table(s).")
                raise ValueError(f"DOCX template structure invalid: table index {table_idx} for field '{field_key}' does not exist")
            
            target_table = doc.tables[table_idx]
            
            # Validate row index (row is 1-based in mappings, convert to 0-based)
            if row < 1 or row > len(target_table.rows):
                logger.error(f"Invalid row index {row} for field '{field_key}'. Table {table_idx} has {len(target_table.rows)} row(s).")
                raise ValueError(f"DOCX template structure invalid: row {row} for field '{field_key}' is out of bounds (table has {len(target_table.rows)} rows)")
            
            row_obj = target_table.rows[row - 1]  # Convert to 0-based index
            
            # Validate column index (col is 1-based in mappings, convert to 0-based)
            if col < 1 or col > len(row_obj.cells):
                logger.error(f"Invalid column index {col} for field '{field_key}'. Row {row} has {len(row_obj.cells)} cell(s).")
                raise ValueError(f"DOCX template structure invalid: column {col} for field '{field_key}' is out of bounds (row has {len(row_obj.cells)} cells)")
            
            # All validations passed - safely fill the cell
            row_obj.cells[col - 1].text = str(site_data[field_key])

        # Fill all mapped fields safely
        safe_fill_cell("site_name")
        safe_fill_cell("coordinates")
        safe_fill_cell("province")
        safe_fill_cell("nearest_town")
        safe_fill_cell("altitude")
        safe_fill_cell("area")
        safe_fill_cell("site_code")
        safe_fill_cell("time_started")
        safe_fill_cell("time_ended")

        # NOTE: As per current requirements, total species / total birds should NOT
        # be exported to the DOCX form. These values are still available in
        # `site_data` for other uses (analytics, UI), but are intentionally not
        # written into the template here.

    def _is_header_row(self, row) -> bool:
        """Check if a row is a header/section row (e.g., 'HERONS & EGRETS')"""
        if len(row.cells) < 1:
            return False
        
        # Check all cells for header patterns
        for cell in row.cells:
            text = cell.text.strip()
            if not text:
                continue
            
            text_upper = text.upper()
            # Header patterns: all caps, contains "&", common header words
            if (text == text_upper and len(text) > 5 and 
                ('&' in text or text in ['HERONS & EGRETS', 'CORMORANTS & DARTERS', 
                                        'GEESE & DUCKS', 'CRANES', 'SPOONBILLS'])):
                return True
        
        return False

    def _normalize_for_matching(self, text: str) -> str:
        """Normalize text for fuzzy matching (remove punctuation, normalize apostrophes)"""
        import re
        # Remove punctuation except spaces, normalize apostrophes
        normalized = re.sub(r"[''`]", "'", text.lower())
        # Remove parentheses content for matching (handles "(Swinhoe's)" vs "(SWINHOES)")
        normalized = re.sub(r'\([^)]*\)', '', normalized)
        # Remove extra whitespace
        normalized = ' '.join(normalized.split())
        return normalized

    def _calculate_match_score(self, species_words: List[str], cell_text: str) -> int:
        """
        Calculate match score: how many significant words from species name appear in cell.
        Returns number of matching words (0 = no match, higher = better match).
        """
        cell_normalized = self._normalize_for_matching(cell_text)
        matches = 0
        
        for word in species_words:
            word_normalized = self._normalize_for_matching(word)
            # Skip very short words and punctuation-only
            if len(word_normalized) < 3:
                continue
            if word_normalized in cell_normalized:
                matches += 1
        
        return matches

    def _family_variants(self, family: str) -> List[str]:
        """
        Normalize family values between app data (often 'HERONS AND EGRETS')
        and template headers (often 'HERONS & EGRETS').
        """
        if not family:
            return []
        f = family.strip().upper()
        variants = {f}
        variants.add(f.replace(" AND ", " & "))
        variants.add(f.replace(" & ", " AND "))
        return [v for v in variants if v]

    # 4-column layout in Table 2 (species/counts table):
    # Col 0 (merged with 3) = LEFT count box  | Col 1 (merged with 5) = LEFT species name
    # Col 2 (merged with 6) = RIGHT count box | Col 4 = RIGHT species name
    # Left block: CORMORANTS & DARTERS, HERONS & EGRETS, STORKS, IBISES & SPOONBILLS, FINFOOT & JACANAS, SHOREBIRDS-WADERS
    # Right block: GEESE & DUCKS, CRANES, RAILS GALLINULES & COOTS, GULLS TERNS & SKIMMERRS, ADDITIONAL SPECIES
    LEFT_COUNT_COL = 0
    LEFT_SPECIES_COL = 1
    RIGHT_COUNT_COL = 2
    RIGHT_SPECIES_COL = 4

    def find_species_slot(
        self, table: object, species_name: str, family: Optional[str] = None
    ) -> Optional[tuple]:
        """
        Find the best matching slot for a species and return (row_num_1based, side).

        Template has 4 logical columns: [left count] [left species] [right count] [right species].
        Count goes in the cell immediately to the LEFT of the species name (left count col 0, right count col 2).
        """
        import logging

        logger = logging.getLogger(__name__)

        if not species_name:
            return None

        species_lower = species_name.lower().strip()
        all_words = species_lower.split()
        significant_words = [
            w for w in all_words if len(w.replace("(", "").replace(")", "").replace(".", "")) > 3
        ]
        species_words = significant_words if significant_words else [w for w in all_words if len(w) > 2]
        if not species_words:
            return None

        # Optional: restrict search to rows after the family header
        family_start = None
        family_variants = self._family_variants(family) if family else []

        best = None  # (score, exact_match, row_idx_0based, side)

        for row_idx, row in enumerate(table.rows):
            if self._is_header_row(row):
                if family_variants:
                    header_text = " ".join((c.text or "").strip().upper() for c in row.cells if (c.text or "").strip())
                    if any(v in header_text for v in family_variants):
                        family_start = row_idx
                continue

            if family_variants and family_start is None:
                continue

            # Evaluate both sides: (species_col, side) per 4-column layout
            for species_col, side in ((self.LEFT_SPECIES_COL, "left"), (self.RIGHT_SPECIES_COL, "right")):
                if len(row.cells) <= species_col:
                    continue

                name_cell_text = (row.cells[species_col].text or "").strip()
                if not name_cell_text:
                    continue
                # The count cell is merged; we validate emptiness later per-side.

                match_score = self._calculate_match_score(species_words, name_cell_text)
                species_normalized = self._normalize_for_matching(species_name)
                cell_normalized = self._normalize_for_matching(name_cell_text)
                exact = species_normalized in cell_normalized or cell_normalized in species_normalized

                # Require at least 2 token hits unless exact match
                if match_score < 2 and not exact:
                    continue

                candidate = (match_score, 1 if exact else 0, row_idx, side)
                if best is None or candidate > best:
                    best = candidate

        if best is None:
            logger.warning(f"DOCX: no match for species '{species_name}' (family='{family or ''}')")
            return None

        _, exact_flag, row_idx, side = best
        row_num = row_idx + 1
        logger.info(
            f"DOCX: matched '{species_name}' -> row {row_num}, side={side} (exact={bool(exact_flag)})"
        )
        # Also print for runserver visibility (logging may not be configured)
        print(
            f"DOCX: matched '{species_name}' -> row {row_num}, side={side} (exact={bool(exact_flag)})"
        )
        return (row_num, side)

    def _count_col_for_side(self, side: str) -> int:
        """Return the cell index for the count box for this side (0=left, 2=right)."""
        return self.LEFT_COUNT_COL if side == "left" else self.RIGHT_COUNT_COL

    def find_species_row(self, table: object, species_name: str, family: Optional[str] = None) -> Optional[int]:
        """
        Find row number for a species in Table 2.
        
        Args:
            table: The DOCX table to search
            species_name: Species name from database (e.g., "CHINESE (SWINHOES) EGRET E. EULOPHOTES")
            family: Optional family name (e.g., "HERONS AND EGRETS") to narrow search
        
        Returns:
            1-based row index if found, None otherwise
        """
        import logging
        logger = logging.getLogger(__name__)
        
        if not species_name:
            return None
            
        # Normalize species name and extract significant words
        species_lower = species_name.lower().strip()
        all_words = species_lower.split()
        # Get significant words (longer than 3 chars, excluding punctuation-only)
        significant_words = [w for w in all_words if len(w.replace('(', '').replace(')', '').replace('.', '')) > 3]
        # Fallback to all words if no significant words
        species_words = significant_words if significant_words else [w for w in all_words if len(w) > 2]
        
        if not species_words:
            logger.warning(f"No significant words extracted from species name: {species_name}")
            return None

        best_match = None
        best_score = 0
        # Require at least 2 matching words (prevents matching headers like "HERONS & EGRETS")
        min_match_threshold = 2 if len(species_words) >= 2 else 1

        # Track current family section if using family-aware search
        current_family_section_start = None

        for row_idx, row in enumerate(table.rows):
            # Skip header rows
            if self._is_header_row(row):
                # If family-aware search, track section start
                if family:
                    for cell in row.cells:
                        cell_text = cell.text.strip().upper()
                        if family.upper() in cell_text or cell_text in family.upper():
                            current_family_section_start = row_idx
                            break
                continue
            
            # If family-aware search, skip rows before the target family section
            if family and current_family_section_start is None:
                continue
            
            # Species names are typically in Column 1 (index 1)
            if len(row.cells) < 2:
                continue
                
            cell_text = row.cells[1].text.strip()
            if not cell_text:
                continue
            
            # Calculate match score
            match_score = self._calculate_match_score(species_words, cell_text)
            
            # Also check for exact/substring match (normalized)
            species_normalized = self._normalize_for_matching(species_name)
            cell_normalized = self._normalize_for_matching(cell_text)
            exact_match = (species_normalized in cell_normalized or 
                          cell_normalized in species_normalized)
            
            # If we have a good match (enough words OR exact match)
            if match_score >= min_match_threshold or exact_match:
                # Check if count cell is empty (required for filling)
                if len(row.cells) > 2:
                    count_cell = row.cells[2]
                    count_text = count_cell.text.strip()
                    # Allow empty or placeholder text
                    if not count_text or count_text in ['_', '__', '___', '']:
                        # Prefer higher scores, but accept any valid match
                        if match_score > best_score or exact_match:
                            best_match = row_idx + 1  # Return 1-based row number
                            best_score = match_score
                            # If exact match, return immediately
                            if exact_match:
                                logger.debug(f"Exact match found for '{species_name}' at row {best_match}")
                                return best_match

        if best_match:
            logger.debug(f"Best match for '{species_name}': row {best_match} (score: {best_score})")
        else:
            logger.warning(f"No match found for '{species_name}' (searched {len(table.rows)} rows)")
        
        return best_match

    def fill_bird_counts(self, doc: Document, bird_counts: List[Dict]) -> None:
        """Fill bird counts in Table 2"""
        import logging
        logger = logging.getLogger(__name__)
        
        if len(doc.tables) < 2:
            logger.warning("DOCX template has fewer than 2 tables. Cannot fill bird counts.")
            return
        
        table2 = doc.tables[1]
        filled_count = 0
        failed_count = 0

        logger.info(f"Starting fill_bird_counts with {len(bird_counts)} bird records")
        print(f"DOCX: fill_bird_counts records={len(bird_counts)}")
        
        for idx, bird_data in enumerate(bird_counts):
            species_name = bird_data.get("species_name", "")
            count_raw = bird_data.get("count", 0)
            scientific_name = bird_data.get("scientific_name", "")
            family = bird_data.get("family", "")  # Optional family field

            # Ensure count is numeric
            try:
                count = int(count_raw) if count_raw else 0
            except (ValueError, TypeError):
                logger.warning(f"Invalid count value for {species_name}: {count_raw} (type: {type(count_raw)})")
                count = 0

            logger.debug(f"Processing bird {idx+1}/{len(bird_counts)}: {species_name}, count={count} (raw={count_raw}), family={family}")

            if not species_name:
                logger.warning(f"Skipping bird {idx+1}: empty species_name")
                failed_count += 1
                continue
                
            if count == 0:
                logger.debug(f"Skipping bird {idx+1} ({species_name}): count is 0")
                continue

            match = self.find_species_slot(table2, species_name, family=family)
            if match:
                row_num, side = match
                if 1 <= row_num <= len(table2.rows):
                    row_obj = table2.rows[row_num - 1]
                    count_col = self._count_col_for_side(side)
                    if len(row_obj.cells) > count_col:
                        # Write count into the correct count box (col 0 = left, col 2 = right)
                        row_obj.cells[count_col].text = str(count)
                        filled_count += 1
                        logger.info(f"DOCX: filled '{species_name}'={count} at row {row_num} ({side}, col {count_col})")
                        print(f"DOCX: filled '{species_name}'={count} at row {row_num} ({side}, col {count_col})")
                    else:
                        failed_count += 1
                else:
                    failed_count += 1
            else:
                # If exact match not found, try searching by scientific name
                if scientific_name:
                    match2 = self.find_species_slot(table2, scientific_name, family=family)
                    if match2:
                        row_num, side = match2
                        if 1 <= row_num <= len(table2.rows):
                            row_obj = table2.rows[row_num - 1]
                            count_col = self._count_col_for_side(side)
                            if len(row_obj.cells) > count_col:
                                row_obj.cells[count_col].text = str(count)
                                filled_count += 1
                                logger.info(
                                    f"DOCX: filled '{species_name}' via scientific '{scientific_name}'={count} at row {row_num} ({side})"
                                )
                                print(
                                    f"DOCX: filled '{species_name}' via scientific '{scientific_name}'={count} at row {row_num} ({side})"
                                )
                            else:
                                failed_count += 1
                        else:
                            failed_count += 1
                    else:
                        failed_count += 1
                        logger.warning(f"Could not find row for species: {species_name} (scientific: {scientific_name})")
                else:
                    failed_count += 1
                    logger.warning(f"Could not find row for species: {species_name} (no scientific name provided)")
        
        logger.info(f"Bird counts filled: {filled_count} successful, {failed_count} failed out of {len(bird_counts)} total")

    def generate_filled_docx(
        self, site_data: Dict, bird_counts: List[Dict], output_path: Optional[str] = None
    ) -> bytes:
        """Generate filled DOCX document"""
        doc = self.load_template()

        # Fill site details
        self.fill_site_details(doc, site_data)

        # Fill bird counts
        self.fill_bird_counts(doc, bird_counts)

        # Save to bytes or file
        if output_path:
            doc.save(output_path)
            with open(output_path, "rb") as f:
                return f.read()
        else:
            # Save to BytesIO
            from io import BytesIO

            buffer = BytesIO()
            doc.save(buffer)
            return buffer.getvalue()

    @staticmethod
    def generate_basic_docx(site_data: Dict, bird_counts: List[Dict]) -> bytes:
        """
        Fallback DOCX generator when the official template file is missing.

        This produces a simple, readable document (site details + bird counts)
        so report generation still works locally without requiring a binary
        template to be present in the repository.
        """
        from io import BytesIO

        doc = Document()
        doc.add_heading("Asian Waterfowl Census (Generated)", level=1)

        # Site details table
        doc.add_heading("Site Details", level=2)
        site_table = doc.add_table(rows=0, cols=2)
        for key, value in (site_data or {}).items():
            row = site_table.add_row().cells
            row[0].text = str(key).replace("_", " ").title()
            row[1].text = "" if value is None else str(value)

        # Bird counts table
        doc.add_heading("Bird Counts", level=2)
        birds_table = doc.add_table(rows=1, cols=3)
        hdr = birds_table.rows[0].cells
        hdr[0].text = "Species"
        hdr[1].text = "Scientific Name"
        hdr[2].text = "Count"

        for bc in bird_counts or []:
            species_name = bc.get("species_name") or ""
            scientific_name = bc.get("scientific_name") or ""
            count = bc.get("count") if bc.get("count") is not None else ""

            row = birds_table.add_row().cells
            row[0].text = str(species_name)
            row[1].text = str(scientific_name)
            row[2].text = str(count)

        buffer = BytesIO()
        doc.save(buffer)
        return buffer.getvalue()

    def get_field_mapping_preview(self) -> List[Dict]:
        """Get preview of all fillable fields for the mapper UI"""
        fields = []

        # Site detail fields
        for field_name, mapping in self.SITE_FIELD_MAPPINGS.items():
            fields.append(
                {
                    "name": field_name.replace("_", " ").title(),
                    "field_key": field_name,
                    "type": "site_detail",
                    "location": f"Table {mapping['table'] + 1}, Row {mapping['row']}, Col {mapping['col']}",
                }
            )

        # Totals: filled by finding label rows in Table 1 (template-agnostic)
        fields.append(
            {"name": "Total Species", "field_key": "total_species", "type": "site_detail", "location": "Table 1, auto (by label)"}
        )
        fields.append(
            {"name": "Total Birds", "field_key": "total_birds", "type": "site_detail", "location": "Table 1, auto (by label)"}
        )

        # Bird count fields (will be populated dynamically from census data)
        fields.append(
            {
                "name": "Bird Counts",
                "field_key": "bird_counts",
                "type": "bird_counts",
                "location": "Table 2, Multiple rows",
            }
        )

        return fields


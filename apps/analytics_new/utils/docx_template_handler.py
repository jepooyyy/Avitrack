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

    # Field mappings for site details (Table 1)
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
        "total_species": {"table": 0, "row": 113, "col": 3},  # TOTAL NO. OF BIRDS SPECIES
        "total_birds": {"table": 0, "row": 114, "col": 3},  # TOTAL NO. OF BIRDS COUNTED
    }

    def __init__(self, template_path: Optional[str] = None):
        """Initialize with template path"""
        self.template_path = template_path or self.TEMPLATE_PATH
        if not os.path.exists(self.template_path):
            raise FileNotFoundError(f"Template not found: {self.template_path}")

    def load_template(self) -> Document:
        """Load the DOCX template"""
        return Document(self.template_path)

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

        # Fill all fields safely using consistent helper function
        safe_fill_cell("site_name")
        safe_fill_cell("coordinates")
        safe_fill_cell("province")
        safe_fill_cell("nearest_town")
        safe_fill_cell("altitude")
        safe_fill_cell("area")
        safe_fill_cell("site_code")
        safe_fill_cell("time_started")
        safe_fill_cell("time_ended")
        safe_fill_cell("total_species")
        safe_fill_cell("total_birds")

    def find_species_row(self, table: object, species_name: str) -> Optional[int]:
        """Find row number for a species in Table 2"""
        if not species_name:
            return None
            
        # Try to match by common name or scientific name
        species_lower = species_name.lower().strip()
        # Extract words (prioritize longer words but include all words)
        all_words = species_lower.split()
        # Get significant words (longer than 3 chars) and all words
        significant_words = [word for word in all_words if len(word) > 3]
        # Use significant words if available, otherwise use all words (handles short names)
        species_words = significant_words if significant_words else all_words

        for row_idx, row in enumerate(table.rows):
            # Species names are typically in Column 2 (index 1)
            if len(row.cells) > 1:
                cell_text = row.cells[1].text.strip()
                if cell_text:
                    cell_lower = cell_text.lower()
                    # Check if any word from species name appears in cell
                    # Also check for exact match or contains the full species name
                    if (any(word in cell_lower for word in species_words) or 
                        species_lower in cell_lower or 
                        cell_lower in species_lower):
                        # Check if next cell (Column 3, index 2) is empty (count field)
                        if len(row.cells) > 2:
                            count_cell = row.cells[2]
                            if not count_cell.text.strip() or count_cell.text.strip() in ['_', '__', '___', '']:
                                return row_idx + 1  # Return 1-based row number

        return None

    def fill_bird_counts(self, doc: Document, bird_counts: List[Dict]) -> None:
        """Fill bird counts in Table 2"""
        if len(doc.tables) < 2:
            return
        
        table2 = doc.tables[1]

        for bird_data in bird_counts:
            species_name = bird_data.get("species_name", "")
            count = bird_data.get("count", 0)
            scientific_name = bird_data.get("scientific_name", "")

            if not species_name or count == 0:
                continue

            # Try to find the species row
            # Species names are typically in Column 2, counts in Column 3
            row_num = self.find_species_row(table2, species_name)

            if row_num and row_num <= len(table2.rows):
                row_obj = table2.rows[row_num - 1]
                # Fill count in Column 3 (index 2) or Column 4 (index 3) if available
                if len(row_obj.cells) > 2:
                    row_obj.cells[2].text = str(count)
                elif len(row_obj.cells) > 3:
                    row_obj.cells[3].text = str(count)
            else:
                # If exact match not found, try searching by scientific name
                if scientific_name:
                    row_num = self.find_species_row(table2, scientific_name)
                    if row_num and row_num <= len(table2.rows):
                        row_obj = table2.rows[row_num - 1]
                        if len(row_obj.cells) > 2:
                            row_obj.cells[2].text = str(count)
                        elif len(row_obj.cells) > 3:
                            row_obj.cells[3].text = str(count)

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


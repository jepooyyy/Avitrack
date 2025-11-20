"""
Detailed analysis of .docx template to identify fillable fields
"""
from docx import Document
import sys
import os

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

def analyze_fields(docx_path):
    """Analyze the document to find all fillable fields"""
    doc = Document(docx_path)
    
    print("=" * 80)
    print("DETAILED FIELD ANALYSIS")
    print("=" * 80)
    
    # Focus on Table 1 (site details) and Table 2 (bird counts)
    if len(doc.tables) < 2:
        print("Error: Expected at least 2 tables")
        return
    
    table1 = doc.tables[0]  # Site details
    table2 = doc.tables[1]  # Bird counts
    
    print(f"\nTable 1: {len(table1.rows)} rows x {len(table1.columns)} columns")
    print(f"Table 2: {len(table2.rows)} rows x {len(table2.columns)} columns")
    
    # Analyze Table 1 - Site Details
    print("\n" + "=" * 80)
    print("TABLE 1: SITE DETAILS - FILLABLE FIELDS")
    print("=" * 80)
    
    site_fields = []
    
    for row_idx, row in enumerate(table1.rows):
        row_data = []
        for col_idx, cell in enumerate(row.cells):
            text = cell.text.strip()
            row_data.append(text)
        
        # Look for labels followed by empty cells (fillable fields)
        for col_idx in range(len(row_data) - 1):
            current = row_data[col_idx]
            next_cell = row_data[col_idx + 1] if col_idx + 1 < len(row_data) else ""
            
            # Check if current cell is a label and next is empty
            is_label = any(keyword in current.upper() for keyword in [
                'NAME OF SITE', 'PROVINCE', 'TOWN', 'COORDINATES', 
                'ALTITUDE', 'AREA', 'SITE CODE', 'Time Started', 'Time Ended',
                'COUNTED BEFORE', 'TYPE', 'COVERAGE'
            ])
            
            if is_label and (not next_cell or next_cell in ['', '_', '__', '___']):
                site_fields.append({
                    'row': row_idx + 1,
                    'label_col': col_idx + 1,
                    'value_col': col_idx + 2,
                    'label': current,
                    'type': 'text_field'
                })
    
    print("\nIdentified Site Detail Fields:")
    for field in site_fields[:15]:  # First 15
        print(f"  Row {field['row']}, Col {field['value_col']}: '{field['label']}'")
    
    # Analyze Table 2 - Bird Counts
    print("\n" + "=" * 80)
    print("TABLE 2: BIRD COUNTS - FILLABLE FIELDS")
    print("=" * 80)
    
    bird_sections = []
    current_section = None
    
    for row_idx, row in enumerate(table2.rows):
        row_data = []
        for col_idx, cell in enumerate(row.cells):
            text = cell.text.strip()
            row_data.append(text)
        
        # Check for section headers
        full_row_text = ' '.join(row_data).upper()
        if 'CORMORANTS' in full_row_text or 'DARTERS' in full_row_text:
            current_section = 'CORMORANTS & DARTERS'
            bird_sections.append({
                'section': current_section,
                'start_row': row_idx + 1,
                'species': []
            })
        elif 'HERONS' in full_row_text or 'EGRETS' in full_row_text:
            current_section = 'HERONS & EGRETS'
            bird_sections.append({
                'section': current_section,
                'start_row': row_idx + 1,
                'species': []
            })
        elif 'GEESE' in full_row_text or 'DUCKS' in full_row_text:
            current_section = 'GEESE & DUCKS'
            bird_sections.append({
                'section': current_section,
                'start_row': row_idx + 1,
                'species': []
            })
        
        # Look for species rows (has species name, empty count cell)
        # Typically: species name in one column, empty cell in next column
        if current_section:
            # Check if row has a species-like pattern (text in one cell, empty in another)
            for col_idx in range(len(row_data)):
                cell_text = row_data[col_idx]
                # Check if this looks like a species name (has letters, might have scientific name)
                if cell_text and len(cell_text) > 3 and any(c.isalpha() for c in cell_text):
                    # Check if next cell is empty (count field)
                    if col_idx + 1 < len(row_data):
                        next_cell = row_data[col_idx + 1]
                        if not next_cell or next_cell.strip() == '':
                            # This might be a species row
                            # Add to current section
                            if bird_sections:
                                bird_sections[-1]['species'].append({
                                    'row': row_idx + 1,
                                    'species_col': col_idx + 1,
                                    'count_col': col_idx + 2,
                                    'species_name': cell_text[:60]
                                })
                            break
    
    print("\nBird Count Sections Found:")
    for section in bird_sections:
        print(f"\n  {section['section']} (starts at row {section['start_row']})")
        print(f"    Species count: {len(section['species'])}")
        if section['species']:
            print("    Sample species:")
            for species in section['species'][:5]:  # First 5
                print(f"      Row {species['row']}, Col {species['count_col']}: '{species['species_name']}'")
    
    # Detailed cell inspection for key fields
    print("\n" + "=" * 80)
    print("DETAILED CELL INSPECTION - KEY FIELDS")
    print("=" * 80)
    
    # Inspect specific known fields
    key_fields = [
        ('NAME OF SITE', table1, 1, None),
        ('COORDINATES', table1, 1, None),
        ('Great Cormorant', table2, 2, 'count'),
        ('Great Egret', table2, 2, 'count'),
    ]
    
    for field_name, table, table_num, field_type in key_fields:
        print(f"\nSearching for: '{field_name}'")
        found = False
        for row_idx, row in enumerate(table.rows):
            for col_idx, cell in enumerate(row.cells):
                if field_name.upper() in cell.text.upper():
                    print(f"  Found at Table {table_num}, Row {row_idx+1}, Col {col_idx+1}")
                    print(f"    Cell text: '{cell.text[:80]}'")
                    
                    # Check adjacent cells
                    if field_type == 'count':
                        # For bird counts, check the next cell (should be empty count field)
                        if col_idx + 1 < len(row.cells):
                            next_cell = row.cells[col_idx + 1]
                            print(f"    Next cell (count field): '{next_cell.text}' (empty: {not next_cell.text.strip()})")
                    else:
                        # For site fields, check surrounding cells
                        for adj_col in [col_idx - 1, col_idx + 1]:
                            if 0 <= adj_col < len(row.cells):
                                adj_cell = row.cells[adj_col]
                                if not adj_cell.text.strip():
                                    print(f"    Adjacent empty cell (Col {adj_col+1}): '{adj_cell.text}' (EMPTY - fillable)")
                    
                    found = True
                    break
            if found:
                break
    
    # Summary
    print("\n" + "=" * 80)
    print("FILLING STRATEGY SUMMARY")
    print("=" * 80)
    
    print("\n1. SITE DETAILS (Table 1):")
    print(f"   - Found {len(site_fields)} text fields")
    print("   - Strategy: Find label cell, fill adjacent empty cell")
    print("   - Fields include: Site name, coordinates, altitude, area, times, etc.")
    
    print("\n2. BIRD COUNTS (Table 2):")
    total_species = sum(len(s['species']) for s in bird_sections)
    print(f"   - Found {len(bird_sections)} sections")
    print(f"   - Found {total_species} species rows")
    print("   - Strategy: Match species name, fill count in adjacent cell")
    print("   - Structure: Species name in one column, count in next column")
    
    print("\n3. FILLING APPROACH:")
    print("   - Use python-docx to access table cells directly")
    print("   - For site fields: table1.rows[row_idx].cells[col_idx].text = value")
    print("   - For bird counts: table2.rows[row_idx].cells[count_col].text = str(count)")
    print("   - Formatting should be preserved automatically")

if __name__ == '__main__':
    docx_path = os.path.join(os.path.dirname(__file__), '..', 'ASIAN-WATERFOWL-CENSUS-FORM-NEW.docx')
    
    if not os.path.exists(docx_path):
        print(f"Error: File not found: {docx_path}")
        sys.exit(1)
    
    analyze_fields(docx_path)


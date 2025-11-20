"""
Show exact structure of key rows in the .docx template
"""
from docx import Document
import sys
import os

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

def show_structure(docx_path):
    """Show exact cell structure for key rows"""
    doc = Document(docx_path)
    
    table1 = doc.tables[0]  # Site details
    table2 = doc.tables[1]  # Bird counts
    
    print("=" * 80)
    print("EXACT CELL STRUCTURE - KEY ROWS")
    print("=" * 80)
    
    # Show site detail rows
    print("\n[TABLE 1: SITE DETAILS]")
    print("-" * 80)
    
    site_rows = [5, 6, 7, 9, 10]  # Key rows with fillable fields
    
    for row_num in site_rows:
        if row_num <= len(table1.rows):
            row = table1.rows[row_num - 1]
            print(f"\nRow {row_num}:")
            for col_idx, cell in enumerate(row.cells):
                text = cell.text.strip()
                marker = ""
                if not text or text in ['_', '__', '___']:
                    marker = " [EMPTY - FILLABLE]"
                print(f"  Col {col_idx + 1}: '{text[:50]}'{marker}")
    
    # Show bird count rows
    print("\n\n[TABLE 2: BIRD COUNTS]")
    print("-" * 80)
    
    # Show section headers and sample species
    bird_rows = [15, 16, 17, 22, 23, 41, 44, 45]  # Headers and sample species
    
    for row_num in bird_rows:
        if row_num <= len(table2.rows):
            row = table2.rows[row_num - 1]
            print(f"\nRow {row_num}:")
            for col_idx, cell in enumerate(row.cells):
                text = cell.text.strip()
                marker = ""
                if not text or text in ['_', '__', '___']:
                    marker = " [EMPTY - COUNT FIELD]"
                elif any(keyword in text.upper() for keyword in ['CORMORANT', 'HERON', 'EGRET', 'DUCK', 'GOOSE']):
                    marker = " [SPECIES/HEADER]"
                print(f"  Col {col_idx + 1}: '{text[:60]}'{marker}")
    
    # Show pattern for a complete species row
    print("\n\n[EXAMPLE: COMPLETE SPECIES ROW PATTERN]")
    print("-" * 80)
    
    # Find Great Cormorant row
    for row_idx, row in enumerate(table2.rows):
        for cell in row.cells:
            if 'Great Cormorant' in cell.text:
                print(f"\nRow {row_idx + 1} (Great Cormorant):")
                for col_idx, cell in enumerate(row.cells):
                    text = cell.text.strip()
                    cell_type = "Label/Header" if text else "Empty (Count Field)"
                    print(f"  Col {col_idx + 1} [{cell_type}]: '{text[:60]}'")
                break
    
    # Show adjacent rows for context
    print("\n\n[CONTEXT: ROWS AROUND GREAT CORMORANT]")
    print("-" * 80)
    
    for row_idx, row in enumerate(table2.rows):
        for cell in row.cells:
            if 'Great Cormorant' in cell.text:
                # Show 2 rows before and 2 rows after
                for offset in range(-2, 3):
                    check_idx = row_idx + offset
                    if 0 <= check_idx < len(table2.rows):
                        check_row = table2.rows[check_idx]
                        print(f"\nRow {check_idx + 1}:")
                        for col_idx, cell in enumerate(check_row.cells):
                            text = cell.text.strip()
                            if text:
                                print(f"  Col {col_idx + 1}: '{text[:50]}'")
                            elif col_idx in [2, 3, 4]:  # Likely count columns
                                print(f"  Col {col_idx + 1}: [EMPTY - COUNT FIELD]")
                break
    
    print("\n" + "=" * 80)
    print("FILLING PATTERN IDENTIFIED")
    print("=" * 80)
    print("""
For BIRD COUNTS:
  - Species name appears in Column 2 or 3
  - Count field is in the NEXT column (Column 3 or 4)
  - Pattern: Find species name, fill adjacent cell with count
  
For SITE DETAILS:
  - Labels appear in various columns
  - Fillable fields are in adjacent empty cells
  - Need to map each label to its corresponding empty cell
    """)

if __name__ == '__main__':
    docx_path = os.path.join(os.path.dirname(__file__), '..', 'ASIAN-WATERFOWL-CENSUS-FORM-NEW.docx')
    
    if not os.path.exists(docx_path):
        print(f"Error: File not found: {docx_path}")
        sys.exit(1)
    
    show_structure(docx_path)


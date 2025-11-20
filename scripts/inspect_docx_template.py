"""
Inspect .docx template structure to understand field implementation
"""
from docx import Document
from docx.shared import Inches
import sys
import os

# Add project root to path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

def inspect_docx(file_path):
    """Inspect .docx file structure"""
    doc = Document(file_path)
    
    print("=" * 80)
    print("DOCX TEMPLATE STRUCTURE ANALYSIS")
    print("=" * 80)
    print(f"\nFile: {file_path}")
    print(f"Total paragraphs: {len(doc.paragraphs)}")
    print(f"Total tables: {len(doc.tables)}")
    print("\n" + "=" * 80)
    
    # Analyze paragraphs
    print("\n[PARAGRAPHS ANALYSIS]")
    print("=" * 80)
    
    blank_patterns = ['___', '__', '_', ' ' * 10]  # Common blank patterns
    paragraph_data = []
    
    for i, para in enumerate(doc.paragraphs):
        text = para.text.strip()
        if not text:
            continue
            
        # Check for blank patterns
        has_blank = any(pattern in text for pattern in blank_patterns)
        is_label = any(char.isupper() and ':' in text for char in text[:20])
        
        # Check runs for formatting
        runs_info = []
        for run in para.runs:
            runs_info.append({
                'text': run.text,
                'bold': run.bold,
                'italic': run.italic,
                'underline': run.underline,
            })
        
        paragraph_data.append({
            'index': i,
            'text': text[:100],  # First 100 chars
            'full_text': text,
            'has_blank': has_blank,
            'is_label': is_label,
            'runs_count': len(para.runs),
            'runs': runs_info[:3],  # First 3 runs
        })
    
    # Print key paragraphs
    print(f"\nFound {len(paragraph_data)} non-empty paragraphs")
    print("\nKey paragraphs (labels, blanks, or formatted):")
    for p in paragraph_data[:30]:  # First 30
        marker = ""
        if p['has_blank']:
            marker += " [BLANK]"
        if p['is_label']:
            marker += " [LABEL]"
        print(f"\n[{p['index']}] {marker}")
        print(f"    Text: {p['text']}")
        if p['runs_count'] > 1:
            print(f"    Runs: {p['runs_count']} (showing first 3)")
            for r in p['runs']:
                fmt = []
                if r['bold']: fmt.append('B')
                if r['italic']: fmt.append('I')
                if r['underline']: fmt.append('U')
                fmt_str = f"[{','.join(fmt)}]" if fmt else "[normal]"
                print(f"      - {fmt_str}: '{r['text'][:50]}'")
    
    # Analyze tables
    print("\n\n" + "=" * 80)
    print("[TABLES ANALYSIS]")
    print("=" * 80)
    
    for table_idx, table in enumerate(doc.tables):
        print(f"\n--- TABLE {table_idx + 1} ---")
        print(f"Rows: {len(table.rows)}, Columns: {len(table.columns) if table.rows else 0}")
        
        # Analyze first few rows to understand structure
        for row_idx, row in enumerate(table.rows[:10]):  # First 10 rows
            cells_data = []
            for cell_idx, cell in enumerate(row.cells):
                cell_text = cell.text.strip()
                # Check if cell is empty or has blank pattern
                is_empty = not cell_text or cell_text in ['', '_', '__', '___']
                has_blank = any(pattern in cell_text for pattern in blank_patterns)
                
                cells_data.append({
                    'text': cell_text[:40],
                    'is_empty': is_empty,
                    'has_blank': has_blank,
                })
            
            # Print row if it has interesting content
            if any(not c['is_empty'] or c['has_blank'] for c in cells_data):
                print(f"\n  Row {row_idx + 1}:")
                for cell_idx, cell_data in enumerate(cells_data):
                    marker = ""
                    if cell_data['is_empty']:
                        marker = " [EMPTY]"
                    elif cell_data['has_blank']:
                        marker = " [BLANK]"
                    print(f"    Col {cell_idx + 1}{marker}: '{cell_data['text']}'")
    
    # Look for specific patterns
    print("\n\n" + "=" * 80)
    print("[PATTERN SEARCH]")
    print("=" * 80)
    
    # Search for common field labels
    search_terms = [
        'NAME OF SITE',
        'COORDINATES',
        'ALTITUDE',
        'AREA',
        'Time Started',
        'Time Ended',
        'CORMORANTS',
        'HERONS',
        'EGRETS',
        'GEESE',
        'DUCKS',
        'Great Cormorant',
        'Great Egret',
    ]
    
    print("\nSearching for key terms in paragraphs:")
    for term in search_terms:
        found = []
        for i, para in enumerate(doc.paragraphs):
            if term.upper() in para.text.upper():
                found.append((i, para.text[:80]))
        if found:
            print(f"\n  '{term}': Found {len(found)} occurrence(s)")
            for idx, text in found[:2]:  # Show first 2
                print(f"    [{idx}]: {text}")
    
    # Search in tables
    print("\nSearching for key terms in tables:")
    for term in search_terms:
        found = []
        for table_idx, table in enumerate(doc.tables):
            for row_idx, row in enumerate(table.rows):
                for cell_idx, cell in enumerate(row.cells):
                    if term.upper() in cell.text.upper():
                        found.append((table_idx, row_idx, cell_idx, cell.text[:60]))
        if found:
            print(f"\n  '{term}': Found {len(found)} occurrence(s) in tables")
            for t_idx, r_idx, c_idx, text in found[:2]:  # Show first 2
                print(f"    Table {t_idx+1}, Row {r_idx+1}, Col {c_idx+1}: {text}")
    
    # Check for form controls or special elements
    print("\n\n" + "=" * 80)
    print("[SPECIAL ELEMENTS]")
    print("=" * 80)
    
    # Check for checkboxes (might be in runs or special characters)
    checkbox_chars = ['☐', '☑', '✓', '□', '■']
    print("\nChecking for checkbox characters:")
    for i, para in enumerate(doc.paragraphs):
        for run in para.runs:
            if any(char in run.text for char in checkbox_chars):
                print(f"  Paragraph [{i}]: Found checkbox character in '{run.text[:50]}'")
    
    # Summary
    print("\n\n" + "=" * 80)
    print("[SUMMARY]")
    print("=" * 80)
    print(f"\nTotal Elements:")
    print(f"  - Paragraphs: {len(doc.paragraphs)}")
    print(f"  - Tables: {len(doc.tables)}")
    print(f"  - Paragraphs with blanks: {sum(1 for p in paragraph_data if p['has_blank'])}")
    print(f"  - Label paragraphs: {sum(1 for p in paragraph_data if p['is_label'])}")
    
    # Count empty table cells
    empty_cells = 0
    total_cells = 0
    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                total_cells += 1
                if not cell.text.strip() or cell.text.strip() in ['_', '__', '___']:
                    empty_cells += 1
    
    print(f"  - Total table cells: {total_cells}")
    print(f"  - Empty/blank table cells: {empty_cells}")
    print(f"  - Filled table cells: {total_cells - empty_cells}")

if __name__ == '__main__':
    docx_path = os.path.join(os.path.dirname(__file__), '..', 'ASIAN-WATERFOWL-CENSUS-FORM-NEW.docx')
    
    if not os.path.exists(docx_path):
        print(f"Error: File not found: {docx_path}")
        sys.exit(1)
    
    inspect_docx(docx_path)


# Species Import: Italic-Based Common vs Scientific Name — Diagnostic & Resolution

**Document type:** Postmortem + surgical repair plan (Tier-1 Senior Systems Engineer)  
**Scope:** Sites management Excel import — species name column with italic detection for scientific name.  
**Last updated:** 2025-02-19

---

## 1️⃣ Issue Summary (How It Manifests)

### Observed behavior
- **Before fix:** The species column in Excel was imported as a single string. Common and scientific names were combined in one field (e.g. "BLACK-WINGED STILT HIMANTOPUS HIMANTOPUS"), and `Species.scientific_name` was left blank. The UI showed one undifferentiated column.
- **Desired behavior:** When the Excel cell uses **italic** for the scientific name, the importer should:
  - Treat **non-italic** text as **common name** → `Species.name` and `CensusObservation.species_name`.
  - Treat **italic** text as **scientific name** → `Species.scientific_name`.
  - If there is **no italic** in the cell, keep `scientific_name` blank (no guess).

### Possible failure modes
1. **No split:** File has italic in Excel but import still shows combined name and empty scientific name → rich text not loaded or not parsed.
2. **Wrong split:** Common and scientific swapped or mis-assigned → logic or openpyxl API misuse.
3. **Crashes:** `IntegrityError` when updating `scientific_name` (unique constraint), or creating species with empty `name`.
4. **Regression:** Plain (non–rich-text) Excel files no longer import correctly.

---

## 2️⃣ Root Cause Analysis (What’s Actually Wrong)

### Design vs implementation
- **Intent:** Use Excel rich text (italic) as the single source of truth to separate common vs scientific name in one column.
- **Correct behavior depends on:**
  1. Loading the workbook with **`rich_text=True`** so that cell values can be `CellRichText` (openpyxl).
  2. Reading the species column **by cell** (not by value-only row) so we can inspect runs.
  3. Splitting runs: **italic** → scientific, **non-italic** (and plain strings in rich text) → common.
  4. Passing the parsed **scientific name** into species find/create and into `Species.scientific_name` (new and existing).

### Verified behavior (current implementation)
- **Workbook load:** `preview_import_data` and `import_from_excel` use `load_workbook(file, data_only=True, rich_text=True)` so rich text is preserved.
- **Row iteration:** Both use `iter_rows(..., values_only=False)` and build `row_values = [c.value for c in row]` for other columns; the species column uses the **cell** and `extract_species_info_from_cell(species_cell)`.
- **Parser:** `extract_species_info_from_cell(cell)`:
  - `None` or empty value → `common_name=""`, `scientific_name=""`.
  - `CellRichText`: iterate items; `TextBlock` with `font.i` (italic) → scientific, else → common; plain strings in rich text → common.
  - Plain string value → delegates to `extract_species_info(str(val))` (full string as common, scientific empty).
- **Fallback:** If parser returns empty `common_name` but the cell has content (e.g. only-italic cell), `common_name` is set from `str(row_values[species_col_idx])` so we never pass an empty common name into find/create.
- **find_or_create_species:** Accepts `scientific_name_override`; when provided, uses it for `Species.scientific_name` on create and, when existing species has no scientific name, for update (with `IntegrityError` handled).

### Remaining risks (addressed in this pass)
1. **Unique constraint on `scientific_name`:** Updating an existing species with a scientific name that another species already has could raise `IntegrityError` → now caught and reported in `results['info_messages']`.
2. **Empty common name:** If only italic text existed and fallback failed, we could call find_or_create with empty common name → now guarded: if override is set and common is empty, we set `common_name = scientific_name`; and we raise `ValueError("Species common name cannot be empty")` if still empty.
3. **openpyxl version:** Older openpyxl may not have `CellRichText`/`TextBlock` → already handled with try/except import and fallback to `extract_species_info(str(cell.value))`.

---

## 3️⃣ Dependency Impact Map (What’s Connected)

| Component | Role | Impact of italic feature |
|----------|------|---------------------------|
| **apps/locations/utils/excel_handler.py** | Excel read/write, species parsing, find_or_create_species | **Core:** `extract_species_info_from_cell`, `find_or_create_species(scientific_name_override)`, preview/import loops use cells and rich_text=True. |
| **apps/fauna/models.py** | `Species.name`, `Species.scientific_name` (unique, null=True, blank=True) | **Constraint:** scientific_name must be unique; empty is allowed. |
| **apps/locations/models.py** | `CensusObservation.species_name` | **Display:** Stores common name (from `species.name` when FK set). No change to schema. |
| **openpyxl** | Workbook load, cell value types | **API:** Requires `rich_text=True` and (for full behavior) `CellRichText`/`TextBlock`/`InlineFont`. Graceful fallback if not available. |
| **detect_excel_structure** | Determines columns and data start row | **No change:** Still uses `load_workbook(file, data_only=True)` (no rich_text). Structure is header-based; second load for preview/import uses rich_text. |
| **Views (import/preview)** | Call handler, show results | **No change:** Same handler return shape; preview_rows can include `scientific_name` for UI. |
| **Templates (preview/import results)** | Show preview rows | **Optional:** Can show `scientific_name` column when present. |

**What could break if changes are made**
- Removing `rich_text=True` → italic no longer detected; scientific name never set from Excel.
- Switching back to `values_only=True` for the species column → no cell object; parser would only see plain string; no split.
- Changing `Species.scientific_name` to non-unique → would allow duplicate scientific names (data quality issue).
- Tightening `Species.name` or `scientific_name` (e.g. not blank) without fallbacks → possible errors when cell has only italic or empty.

---

## 4️⃣ Resolution Plan (Step-by-Step Fix)

### Already implemented (current codebase)
1. **Rich text loading:** `load_workbook(..., rich_text=True)` in preview and import.
2. **Cell-based species parsing:** `extract_species_info_from_cell(cell)` with italic → scientific, non-italic → common; plain string fallback.
3. **find_or_create_species(scientific_name_override=None):** Uses override for create and for updating existing species when current scientific_name is empty.
4. **Empty common name guard:** If override is set and common name is empty, use scientific as display name; then `if not common_name: raise ValueError(...)`.
5. **IntegrityError handling:** When updating existing species’ scientific_name, catch `IntegrityError` (unique constraint) and append message to `results['info_messages']` instead of failing the row.

### Optional follow-ups (recommended)
1. **Preview UI:** In the import preview template, show a `scientific_name` column when `preview_row.scientific_name` is present so users can confirm the split before committing.
2. **Export:** If export writes back to Excel, consider writing scientific name in italic in the same cell for round-trip consistency (future enhancement).

---

## 5️⃣ Validation & Testing Plan

### Unit tests (in repo)
- **SpeciesCellParsingTestCase** (apps/locations/tests/test_import_export.py):
  - `extract_species_info` plain string and empty.
  - `extract_species_info_from_cell`: None cell, plain string cell, rich text with italic (common + scientific), rich text common-only.
- **Run:**  
  `python manage.py test apps.locations.tests.test_import_export.SpeciesCellParsingTestCase --settings=avicast_project.settings.test`  
  (If the test runner fails on URL/analytics config, run with the project’s normal settings or after temporarily excluding the analytics URL in test so that `manage.py check` passes.)

### Manual / integration checks
1. **Excel with italic:** Create an Excel file with species column: "Black-winged Stilt " (normal) + "Himantopus himantopus" (italic) in one cell. Import → species should have name "Black-winged Stilt", scientific_name "Himantopus himantopus"; observation should show common name.
2. **Excel without italic:** Same text as plain string (no formatting). Import → one combined common name, scientific_name blank.
3. **Existing species:** Import a row that matches an existing species by name and has italic scientific name; existing species has no scientific_name → after import it should be updated; if another species already has that scientific_name, a message should appear and no crash.
4. **Preview:** Preview the same files; preview_rows should show `species_name` (common) and, when present, `scientific_name`.

### Success criteria
- All new unit tests pass.
- No regression: existing import tests (plain Excel, validation, create observation) still pass.
- Manual import with italic Excel creates/updates Species with correct name and scientific_name.
- No uncaught IntegrityError or ValueError for empty common name in normal/edge cases.

---

## 6️⃣ Long-Term Prevention & Lessons Learned

### Design
- **Single source of truth:** Using formatting (italic) in the file keeps the rule simple and avoids heuristic parsing of "Genus species" in plain text, which could mis-split (e.g. "Pacific Reef Egret").
- **Graceful degradation:** If openpyxl has no rich text or the file has no formatting, we fall back to “whole cell = common name, no scientific,” which matches previous behavior.

### Resilience
- **Unique constraint:** Handling `IntegrityError` on scientific_name update avoids failing the whole import when data has duplicate scientific names.
- **Empty names:** Guarding empty common name and using scientific as display when only italic is present avoids invalid DB state and confusing errors.

### Suggested improvements
1. **Pin/openpyxl version:** Document minimum openpyxl version for full rich-text support (e.g. 3.0+ with rich_text) in README or requirements.
2. **Preview clarity:** Show common vs scientific in preview so users can correct Excel formatting before re-import.
3. **Optional validation:** If a row has scientific name (from italic) but no common name after fallback, consider a warning in preview (e.g. “Row N: only scientific name in cell”).
4. **Export round-trip:** If/when export writes species back to Excel, use italic for scientific name so re-import preserves the split.

---

**Summary:** The italic-based species name split is implemented and guarded with empty-name handling and IntegrityError handling. Validation is via unit tests and manual import/preview checks; no schema or API changes are required beyond the handler and optional preview UI.

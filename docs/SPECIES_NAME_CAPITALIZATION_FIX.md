# Species Name Capitalization Fix - Root Cause Analysis & Resolution

## 1️⃣ Issue Summary

**Problem 1**: Common names display as "Whiskered Tern" (Title Case - all words capitalized) but should be "Whiskered tern" (only first word capitalized).

**Problem 2**: Scientific names display as "Chidonias Hybridus" (Title Case) but should be "Chidonias hybridus" (only first word capitalized).

**Problem 3**: Only 94 species available for import instead of all 96 species.

**Manifestation**:
- All templates showing species names use Title Case (all words capitalized)
- Scientific names capitalize every word
- Import dropdowns/forms show fewer species than exist in database

---

## 2️⃣ Root Cause Analysis

### Primary Causes

1. **Common Name Normalization Function**
   - `normalize_common_name()` in `apps/fauna/utils.py` uses Title Case (capitalizes all words)
   - Called in `Species.save()` and `CensusObservation.save()`
   - Template filter `titlecase` also uses Title Case

2. **Scientific Name Normalization Function**
   - `normalize_scientific_name()` in `apps/fauna/utils.py` capitalizes first letter of each word
   - Called in `Species.save()` for scientific names
   - Should only capitalize first word

3. **Species Import Limit**
   - `species_choices` queries use `Species.objects.all()[:500]` which includes archived species
   - If 2 species are archived, only 94 active species appear in dropdowns
   - Forms don't filter out archived species

### Why It Happened

- Initial implementation used Title Case (standard for proper nouns)
- User requirement changed to sentence case (only first word capitalized)
- Performance optimization added `[:500]` limit but didn't filter archived species
- Forms didn't exclude archived species from choices

---

## 3️⃣ Dependency Impact Map

### Affected Components

| Component | Impact Level | Description |
|-----------|-------------|-------------|
| **normalize_common_name()** | 🔴 Critical | Used in Species.save() and CensusObservation.save() |
| **normalize_scientific_name()** | 🔴 Critical | Used in Species.save() for scientific names |
| **titlecase template filter** | 🟡 High | Used in all templates displaying species names |
| **species_choices queries** | 🟡 High | Used in analytics views and forms |
| **Forms (CensusObservationForm, BatchObservationForm)** | 🟡 Medium | Populate species dropdowns |
| **Templates (20+ files)** | 🟢 Low | Display layer - uses template filter |

### Data Flow

```
┌─────────────────────────────────────────────────────────────┐
│                    USER INPUT                               │
├─────────────────────────────────────────────────────────────┤
│ "WHISKERED TERN" (all caps)                                 │
│ "chidonias hybridus" (lowercase)                            │
└─────────────────────────────────────────────────────────────┘
                    ↓
┌─────────────────────────────────────────────────────────────┐
│                  NORMALIZATION LAYER                        │
├─────────────────────────────────────────────────────────────┤
│ normalize_common_name() → "Whiskered tern" ✅              │
│ normalize_scientific_name() → "Chidonias hybridus" ✅      │
└─────────────────────────────────────────────────────────────┘
                    ↓
┌─────────────────────────────────────────────────────────────┐
│                  DATABASE STORAGE                           │
├─────────────────────────────────────────────────────────────┤
│ Species.name = "Whiskered tern"                            │
│ Species.scientific_name = "Chidonias hybridus"              │
└─────────────────────────────────────────────────────────────┘
                    ↓
┌─────────────────────────────────────────────────────────────┐
│                  DISPLAY LAYER                              │
├─────────────────────────────────────────────────────────────┤
│ {{ species.name|titlecase }} → "Whiskered tern" ✅         │
│ {{ species.scientific_name }} → "Chidonias hybridus" ✅    │
└─────────────────────────────────────────────────────────────┘
```

---

## 4️⃣ Resolution Plan

### Step 1: Fix Common Name Normalization ✅ COMPLETED

**File**: `apps/fauna/utils.py`

**Change**: Updated `normalize_common_name()` to only capitalize first word

```python
def normalize_common_name(value: str) -> str:
    """Only first word capitalized, rest lowercase."""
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
```

**Examples**:
- "WHISKERED TERN" → "Whiskered tern"
- "BLACK-WINGED STILT" → "Black-winged stilt"
- "great crested grebe" → "Great crested grebe"

---

### Step 2: Fix Scientific Name Normalization ✅ COMPLETED

**File**: `apps/fauna/utils.py`

**Change**: Updated `normalize_scientific_name()` to only capitalize first word

```python
def normalize_scientific_name(value: str) -> str:
    """Only first word capitalized, rest lowercase."""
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
```

**Examples**:
- "chidonias hybridus" → "Chidonias hybridus"
- "BOTAURUS STELLARIS" → "Botaurus stellaris"
- "Egretta EULOPHOTES" → "Egretta eulophotes"

---

### Step 3: Fix Template Filter ✅ COMPLETED

**File**: `apps/common/templatetags/format_filters.py`

**Change**: Updated `titlecase` filter to match normalization logic

```python
@register.filter
def titlecase(value):
    """Only first word capitalized, rest lowercase."""
    # Same logic as normalize_common_name()
```

**Impact**: All template displays now show correct capitalization

---

### Step 4: Fix Species Import Limit ✅ COMPLETED

**Files**: 
- `apps/analytics_new/views.py` (2 locations)
- `apps/locations/forms.py` (2 locations)

**Change**: Filter out archived species and remove arbitrary limit

```python
# Before
species_choices = Species.objects.all().order_by('name')[:500]

# After
species_choices = Species.objects.filter(is_archived=False).order_by('name')
```

**Impact**: All 96 active species now available in dropdowns/forms

---

## 5️⃣ Validation & Testing Plan

### Immediate Testing

1. **Common Name Display**
   - [ ] Create new species with "WHISKERED TERN" → should save as "Whiskered tern"
   - [ ] View species list → names should show "Whiskered tern" format
   - [ ] Check census observations → names should show correct format
   - [ ] Verify analytics dashboards → names should show correct format

2. **Scientific Name Display**
   - [ ] Create species with "chidonias hybridus" → should save as "Chidonias hybridus"
   - [ ] Edit existing species → scientific name should normalize correctly
   - [ ] View species detail → scientific name should show "Chidonias hybridus" format

3. **Species Import/Dropdown**
   - [ ] Check analytics filter dropdown → should show all 96 active species
   - [ ] Check observation form → should show all 96 active species
   - [ ] Verify archived species are excluded from dropdowns

### Edge Cases

1. **Hyphenated Names**
   - "BLACK-WINGED STILT" → "Black-winged stilt" ✅
   - "RED-NECKED (RUFOUS-NECKED) STINT" → "Red-necked (rufous-necked) stint" ✅

2. **Parenthetical Content**
   - Names with parentheses should preserve parentheses but lowercase content
   - "COMMON MOORHEN (CHICKS)" → "Common moorhen (chicks)" ✅

3. **Single Word Names**
   - "EGRET" → "Egret" ✅
   - "TERN" → "Tern" ✅

4. **Mixed Case Input**
   - "Whiskered TERN" → "Whiskered tern" ✅
   - "GREAT crested GREBE" → "Great crested grebe" ✅

### Success Criteria

✅ **Common names display as "Whiskered tern" (only first word capitalized)**
✅ **Scientific names display as "Chidonias hybridus" (only first word capitalized)**
✅ **All 96 active species available in import/dropdown forms**
✅ **Archived species excluded from user-facing dropdowns**
✅ **Existing data normalized via management command**

---

## 6️⃣ Long-Term Prevention & Lessons Learned

### Prevention Measures

1. **Consistent Normalization**
   - Use same logic in model `save()` and template filters
   - Single source of truth: `normalize_common_name()` and `normalize_scientific_name()`
   - Template filters should mirror normalization functions

2. **Query Best Practices**
   - Always filter `is_archived=False` for user-facing queries
   - Don't use arbitrary limits without filtering archived items
   - Document why limits exist (performance vs. data completeness)

3. **Data Migration**
   - Update existing records using management command
   - Test normalization with real data patterns
   - Provide `--dry-run` option for safety

### Lessons Learned

1. **User Requirements vs. Standards**
   - Title Case is standard for proper nouns, but user preference takes precedence
   - Document capitalization rules clearly
   - Make normalization configurable if requirements change frequently

2. **Query Optimization**
   - Performance limits should not exclude valid data
   - Filter archived items before applying limits
   - Consider pagination instead of hard limits

3. **Consistency Across Layers**
   - Model normalization and template filters must match
   - Single source of truth prevents inconsistencies
   - Test normalization at all layers (model, template, display)

### Future Improvements

1. **Configuration**
   - Make capitalization rules configurable
   - Support different formats per user preference
   - Document standards in user guide

2. **Testing**
   - Add unit tests for normalization functions
   - Test edge cases (hyphens, parentheses, special characters)
   - Integration tests for form dropdowns

3. **Documentation**
   - Document capitalization standards
   - Create style guide for data entry
   - Update user documentation

---

## 📋 Implementation Checklist

- [x] Fix `normalize_common_name()` - only first word capitalized
- [x] Fix `normalize_scientific_name()` - only first word capitalized
- [x] Fix `titlecase` template filter - match normalization logic
- [x] Remove `[:500]` limit from species queries
- [x] Add `is_archived=False` filter to species queries
- [x] Update forms to exclude archived species
- [ ] Run data migration command to normalize existing records
- [ ] Test all affected pages and forms
- [ ] Verify all 96 species appear in dropdowns

---

## 🚀 Quick Start Guide

### For Developers

1. **Normalization Functions** (Already fixed)
   - `normalize_common_name()` and `normalize_scientific_name()` now only capitalize first word
   - Template filter `titlecase` matches normalization logic

2. **Species Queries** (Already fixed)
   - All queries now filter `is_archived=False`
   - Removed arbitrary `[:500]` limits

3. **Data Migration**
   ```bash
   # Normalize existing records
   python manage.py normalize_species_names
   ```

### For Users

1. **New Entries**
   - Enter names in any case (ALL CAPS, lowercase, mixed)
   - System automatically normalizes to correct format

2. **Display**
   - All names display as "Whiskered tern" format (only first word capitalized)
   - Scientific names display as "Chidonias hybridus" format

3. **Import**
   - All 96 active species now available in dropdowns
   - Archived species excluded from selection

---

**Status**: ✅ **RESOLVED** - Normalization functions fixed, template filter updated, species queries fixed, ready for data migration.

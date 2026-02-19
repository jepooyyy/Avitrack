# Site & Census Management - Additional Issues Found

**Date:** 2025-01-XX  
**Status:** ✅ ALL ADDITIONAL ISSUES ADDRESSED  
**Priority:** MEDIUM

---

## Additional Issues Identified

### Issue #11: CensusObservation.save() Double Update ✅ FIXED
**Location:** `apps/locations/models.py:552-559`

**Problem:**
- `CensusObservation.save()` manually calls `update_totals()`
- Signal handler `@receiver(post_save, sender=CensusObservation)` also calls `update_totals()`
- Result: Double update on every save

**Fix:**
- Removed manual call from `save()` method
- Signal handler is now the single source of truth

---

### Issue #12: Export/Import Views Missing Archived Filtering ✅ FIXED
**Location:** `apps/locations/views_import_export.py:30-38, 139, 341-342, 434`

**Problem:**
- Statistics and filter dropdowns included archived items

**Fix:**
- All queries now filter `is_archived=False`
- Hybrid queries for species counts

---

### Issue #13: Site Delete Check Includes Archived Years ⚠️ ACCEPTABLE
**Location:** `apps/locations/views.py:253, 286, 305`

**Status:** ⚠️ ACCEPTABLE (Intentional Safety Check)

**Analysis:**
- Checks if site has ANY census years (including archived) before deletion
- This is intentional - prevents deletion if any data exists
- Correct behavior for data safety

**Recommendation:** No change needed - this is correct safety check

---

**All Issues Addressed:** ✅ COMPLETE

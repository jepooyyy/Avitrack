# Analytics Species View: distinct() After Slice — Diagnostic & Fix

**Document type:** Postmortem + resolution plan (Tier-1 Senior Systems Engineer)  
**View:** `apps.analytics_new.views.species_analytics_view`  
**Error:** `TypeError: Cannot create distinct fields once a slice has been taken.`  
**Last updated:** 2026-02-20

---

## 1️⃣ Issue Summary (How It Manifests)

- **URL:** `GET /analytics/species/`
- **When:** Opening the Species Analytics page with **no filters** (no date, site, species, or family).
- **Error:** `TypeError: Cannot create distinct fields once a slice has been taken.`
- **Location:** `apps/analytics_new/views.py`, line 247: `for species in species_qs.distinct():`

The view builds a species queryset and then iterates with `.distinct()`. When no filters are applied, the queryset is first sliced (`[:100]`), then `.distinct()` is called in the loop. Django’s ORM does not allow calling `.distinct()` on a queryset that has already been sliced, so the request fails.

---

## 2️⃣ Root Cause Analysis (What’s Actually Wrong)

**Django rule:** `.distinct()` must be applied **before** any slice. Once a queryset is sliced (e.g. `queryset[:100]`), it is “locked” for that query; adding `.distinct()` later would require a different SQL shape (DISTINCT before LIMIT), and Django raises instead of rewriting.

**Code path:**

1. **With filters:**  
   `species_qs = Species.objects.filter(id__in=species_ids)` then optionally `species_qs = species_qs | Species.objects.filter(name__in=species_names)`. No slice here. Then the loop does `species_qs.distinct()` — this is valid.

2. **With no filters:**  
   `species_qs = Species.objects.all()[:100]` — **slice is applied first.**  
   Then `for species in species_qs.distinct()` — **.distinct() is called on a sliced queryset → TypeError.**

So the bug is **only in the no-filters branch**: slice before distinct.

**Why .distinct() was used:**  
The filtered branch uses a union (`id__in=... | name__in=...`), which can return the same species twice; `.distinct()` was intended to de-duplicate. The loop then used `.distinct()` for every branch, which is invalid when the queryset was already sliced in the no-filters case.

---

## 3️⃣ Dependency Impact Map (What’s Connected)

| Component | Role | Impact |
|-----------|------|--------|
| **apps/analytics_new/views.py** | `species_analytics_view` | Only place changed; builds `species_qs` and iterates. |
| **analytics_new/species_analytics.html** | Renders species stats | No change; receives `species_stats` and filter context. |
| **CensusObservation, Species, BirdFamily** | Data sources | No change. |
| **Django ORM** | Queryset API | Behavior is by design: no distinct after slice. |

**What could break if changed incorrectly:**  
- Applying slice after distinct in the filtered case could change which species are included (e.g. limit 100 after distinct). The fix does **not** slice the filtered branch.  
- Removing `.distinct()` from the filtered branch without applying it when building the union would allow duplicate species in the table; the fix applies `.distinct()` when building the filtered `species_qs`, then iterates without calling `.distinct()` again.

---

## 4️⃣ Resolution Plan (Step-by-Step Fix)

**Done in code:**

1. **No-filters branch**  
   - Before: `species_qs = Species.objects.all()[:100]` then loop `species_qs.distinct()`.  
   - After: `species_qs = Species.objects.all().distinct()[:100]` and loop `for species in species_qs` (no `.distinct()` in loop).  
   So: distinct is applied **before** the slice; iteration is over the final queryset.

2. **Filtered branch**  
   - Build union as before; then set `species_qs = species_qs.distinct()` once.  
   - Loop: `for species in species_qs` (no `.distinct()` in loop).  
   So: distinct is part of the queryset definition, not applied on an already-sliced qs.

3. **Single iteration**  
   Both branches now produce a queryset that is already distinct (and sliced only when intended). The loop is always `for species in species_qs` with no extra `.distinct()`.

**No migrations, no config, no template changes.** Safe to deploy as a single-commit fix.

---

## 5️⃣ Validation & Testing Plan

- **Manual:**  
  - Open `http://127.0.0.1:8000/analytics/species/` with no query params → page loads, species list and summary render.  
  - Apply filters (e.g. date range, site, family) → page still loads, results respect filters.  
- **Success criteria:** No TypeError; species analytics page returns 200 with and without filters; duplicate species do not appear when filters are applied (union case).
- **Optional:** Add a small test that requests `/analytics/species/` and asserts `response.status_code == 200` (with analytics app and permissions enabled in test settings).

---

## 6️⃣ Long-Term Prevention & Lessons Learned

- **Rule:** In Django, call `.distinct()` (and generally any query modifier) **before** slicing. Avoid patterns like `qs[:n].distinct()` or building a sliced qs and later calling `.distinct()` on it.
- **Code review:** When adding limits for performance (`[:100]`, `[:500]`), check that no later code calls `.distinct()`, `.order_by()`, or other methods that must be applied before the slice.
- **Optional improvement:** Add a short comment above the no-filters branch: “Distinct before slice to avoid TypeError.”

---

**Summary:** The failure was caused by calling `.distinct()` on a queryset that had already been sliced in the no-filters path. The fix applies `.distinct()` before any slice and applies it once when building the union in the filtered path, then iterates over the resulting queryset without calling `.distinct()` again.

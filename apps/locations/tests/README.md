# Locations App Test Suite

Comprehensive test cases for Site and Census Management based on `COMPREHENSIVE_SYSTEM_TEST_PLAN.md`.

## Test Files

- **`test_sites.py`** - Site Management tests (Section 3.1)
- **`test_census.py`** - Census Management tests (Sections 3.2, 3.3, 3.4)
- **`test_import_export.py`** - Import/Export functionality tests

## Running Tests

### Run all locations tests:
```bash
python manage.py test apps.locations.tests
```

### Run specific test file:
```bash
# Sites tests
python manage.py test apps.locations.tests.test_sites

# Census tests
python manage.py test apps.locations.tests.test_census

# Import/Export tests
python manage.py test apps.locations.tests.test_import_export
```

### Run specific test class:
```bash
python manage.py test apps.locations.tests.test_sites.SiteListViewTestCase
```

### Run specific test method:
```bash
python manage.py test apps.locations.tests.test_sites.SiteListViewTestCase.test_view_sites_list
```

## Test Coverage

### Site Management (test_sites.py)
- ✅ View Sites List
- ✅ Create Site (with permission checks)
- ✅ Edit Site
- ✅ View Site Detail
- ✅ Site Map View
- ✅ Input Validation
- ✅ Archived Sites Filtering

### Census Management (test_census.py)
- ✅ Create Census Year
- ✅ Create Census Month
- ✅ Create Census Record
- ✅ View Census Detail
- ✅ Add Observations
- ✅ Batch Add Observations
- ✅ Edit Observations
- ✅ Delete Observations
- ✅ Census Totals Calculation
- ✅ Family Grouped View
- ✅ Archived Items Filtering
- ✅ Input Validation

## Test Data Requirements

Tests automatically create:
- Test users (ADMIN, FIELD_WORKER roles)
- Test sites
- Test species and families
- Test census hierarchy (years, months, censuses)
- Test observations

## Notes

- All tests use Django's TestCase which provides database transactions
- Tests are isolated - each test gets a fresh database
- Permission checks are tested for different user roles
- Archived items filtering is verified in multiple test cases

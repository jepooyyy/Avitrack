# Fauna App Test Suite

Comprehensive test cases for Species Management based on `COMPREHENSIVE_SYSTEM_TEST_PLAN.md`.

## Test File

- **`tests.py`** - All Species Management tests (Section 2)

## Running Tests

### Run all fauna tests:
```bash
python manage.py test apps.fauna.tests
```

### Run specific test class:
```bash
python manage.py test apps.fauna.tests.SpeciesListAndSearchTestCase
```

### Run specific test method:
```bash
python manage.py test apps.fauna.tests.SpeciesListAndSearchTestCase.test_view_species_list
```

## Test Coverage

### Species List & Search (Section 2.1)
- ✅ View Species List
- ✅ Pagination (50 per page)
- ✅ Search by common name
- ✅ Search by scientific name
- ✅ Case-insensitive search
- ✅ Partial match search
- ✅ Filter by family
- ✅ All Families filter

### Species CRUD Operations (Section 2.2)
- ✅ Create New Species (ADMIN only)
- ✅ Create species with image upload
- ✅ Edit Species
- ✅ View Species Detail
- ✅ Archive Species (via delete view)
- ✅ Restore Archived Species
- ✅ Permission checks (FIELD_WORKER cannot create/edit)

### Family Management (Section 2.3)
- ✅ View Families (with species counts)
- ✅ Create Family
- ✅ Edit Family
- ✅ Delete Empty Family
- ✅ Delete Family with Species (should fail)

### Input Validation (Section 13.1)
- ✅ Empty name validation
- ✅ Invalid IUCN status
- ✅ Duplicate species name

## Test Data Requirements

Tests automatically create:
- Test users (ADMIN, FIELD_WORKER roles)
- Test bird families
- Test species (active and archived)

## Notes

- All tests use Django's TestCase which provides database transactions
- Tests are isolated - each test gets a fresh database
- Permission checks are tested for different user roles
- Archived species filtering is verified

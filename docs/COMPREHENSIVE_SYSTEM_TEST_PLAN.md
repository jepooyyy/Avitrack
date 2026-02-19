# AVICAST Comprehensive System Test Plan

**Purpose**: Complete functional testing guide for all AVICAST platform features  
**Version**: 1.0  
**Last Updated**: November 2025

---

## 🎯 Test Overview

This document provides a comprehensive test plan to verify all functionality of the AVICAST wildlife monitoring platform. Follow this guide systematically to ensure all features work correctly.

**Test Environment Setup:**
- Server running on: `http://127.0.0.1:8000`
- Default credentials: `010101` / `avicast123` (SUPERADMIN)
- Test with all three user roles: SUPERADMIN, ADMIN, FIELD_WORKER

---

## 📋 Test Checklist

### ✅ **1. AUTHENTICATION & USER MANAGEMENT**

#### 1.1 Login System
- [ ] **Test Login with Employee ID**
  - Navigate to: `http://127.0.0.1:8000/login/`
  - Enter valid employee ID and password
  - Verify redirect based on role:
    - SUPERADMIN → `/admin-system/`
    - ADMIN/FIELD_WORKER → `/fauna/`
  
- [ ] **Test Invalid Credentials**
  - Enter wrong employee ID
  - Enter wrong password
  - Verify error messages display correctly

- [ ] **Test Logout**
  - Click logout button
  - Verify session ends and redirects to login page

#### 1.2 User Management (SUPERADMIN only)
- [ ] **Create New User**
  - Navigate to: `/admin-system/users/`
  - Click "Add New User"
  - Fill in: Employee ID, Name, Email, Role, Password
  - Verify user is created successfully

- [ ] **Edit User**
  - Select existing user
  - Update name, email, or role
  - Verify changes save correctly

- [ ] **User Permission Override**
  - Navigate to: `/admin-system/users/<user_id>/permissions/`
  - Override specific permissions
  - Verify override works correctly
  - Test "Reset to Role Defaults" button

- [ ] **User Activity Logging**
  - Navigate to: `/system-logs/activity/`
  - Verify user actions are logged
  - Check IP address and user agent tracking

#### 1.3 Role-Based Access Control
- [ ] **SUPERADMIN Access**
  - Verify access to `/admin-system/`
  - Verify can manage users
  - Verify can view all system logs

- [ ] **ADMIN Access**
  - Login as ADMIN user
  - Verify access to main features (fauna, locations, analytics)
  - Verify CANNOT access `/admin-system/`
  - Verify can process images, add census data

- [ ] **FIELD_WORKER Access**
  - Login as FIELD_WORKER user
  - Verify view-only access to species
  - Verify CANNOT modify species
  - Verify CAN process images
  - Verify CANNOT review AI results (ADMIN only)

---

### ✅ **2. SPECIES MANAGEMENT (FAUNA)**

#### 2.1 Species List & Search
- [ ] **View Species List**
  - Navigate to: `/fauna/`
  - Verify all species display correctly
  - Verify pagination works (50 per page)

- [ ] **Search Functionality**
  - Test search by common name
  - Test search by scientific name
  - Test search by family
  - Verify case-insensitive search
  - Verify partial match search

- [ ] **Filter by Family**
  - Select a family from dropdown
  - Verify filtered results display
  - Verify "All Families" shows all species

#### 2.2 Species CRUD Operations (ADMIN only)
- [ ] **Create New Species**
  - Navigate to: `/fauna/species/add/`
  - Fill in: Name, Scientific Name, Family, IUCN Status, Description
  - Upload species image (optional)
  - Verify species is created and appears in list

- [ ] **Edit Species**
  - Select existing species
  - Click "Edit"
  - Update species information
  - Verify changes save correctly

- [ ] **View Species Detail**
  - Click on species name
  - Verify all information displays:
    - Name, Scientific Name, Family
    - IUCN Status
    - Description
    - Image (if uploaded)
    - Related census observations

- [ ] **Archive Species**
  - Archive a species
  - Verify it disappears from main list
  - Verify archived species can be restored

#### 2.3 Family Management
- [ ] **View Families**
  - Navigate to: `/fauna/families/`
  - Verify all families display with species counts

- [ ] **Create Family**
  - Click "Add Family"
  - Enter family name and description
  - Verify family is created

- [ ] **Edit Family**
  - Select family
  - Update name or description
  - Verify changes save

- [ ] **Delete Family** (only if no species assigned)
  - Try to delete family with species (should fail)
  - Delete empty family (should succeed)

---

### ✅ **3. SITE & CENSUS MANAGEMENT (LOCATIONS)**

#### 3.1 Site Management
- [ ] **View Sites List**
  - Navigate to: `/locations/`
  - Verify all sites display
  - Verify site status indicators

- [ ] **Create Site** (requires `can_add_sites` permission)
  - Navigate to: `/locations/sites/add/`
  - Fill in: Name, Site Type, Coordinates, Description, Status
  - Upload site image (optional)
  - Verify site is created
  - Verify activity is logged

- [ ] **Edit Site**
  - Select site
  - Click "Edit"
  - Update site information
  - Verify changes save
  - Verify old/new values logged

- [ ] **View Site Detail**
  - Click on site name
  - Verify site information displays
  - Verify census years list displays
  - Verify map view works (if coordinates provided)

- [ ] **Site Map View**
  - Navigate to: `/locations/sites/<site_id>/map/`
  - Verify map displays correctly
  - Verify census data overlay works

#### 3.2 Census Hierarchy
- [ ] **Create Census Year**
  - From site detail page
  - Click "Add Year"
  - Enter year (e.g., 2025)
  - Verify year is created

- [ ] **Create Census Month**
  - From year view
  - Click "Add Month"
  - Select month (1-12)
  - Verify month is created

- [ ] **Create Census Record**
  - From month view
  - Click "Add Census"
  - Fill in: Census Date, Lead Observer, Team Members, Weather Conditions
  - Verify census is created

- [ ] **View Census Detail**
  - Click on census record
  - Verify all information displays
  - Verify observations list displays

#### 3.3 Census Observations
- [ ] **Add Observation** (requires `can_add_birds` permission)
  - From census detail page
  - Click "Add Observation"
  - Select species (or enter species_name)
  - Enter count
  - Add family (optional)
  - Verify observation is created
  - Verify census totals update automatically

- [ ] **Batch Add Observations**
  - Use batch observation form
  - Add multiple species at once
  - Verify all observations created
  - Verify totals calculated correctly

- [ ] **Edit Observation**
  - Select observation
  - Update count or species
  - Verify changes save
  - Verify totals recalculate

- [ ] **Delete Observation**
  - Delete an observation
  - Verify it's removed
  - Verify totals update

#### 3.4 Family Grouped View
- [ ] **View Family Totals**
  - Navigate to: `/locations/sites/<site_id>/family-totals/`
  - Verify family groupings display
  - Verify species counts per family
  - Verify monthly breakdowns

- [ ] **Filter by Year/Month**
  - Select year filter
  - Select month filter
  - Verify filtered data displays correctly

---

### ✅ **4. DATA IMPORT/EXPORT**

#### 4.1 Import Hub
- [ ] **Access Import Hub**
  - Navigate to: `/locations/data/`
  - Verify hub page displays
  - Verify all import/export options visible

#### 4.2 Download Template
- [ ] **Download Excel Template**
  - Click "Download Template"
  - Verify Excel file downloads
  - Open file and verify format:
    - Headers: Site, Family, Species Name, Jan-Dec months, Year Total
    - Example data included
    - Formatting correct

#### 4.3 Import Census Data
- [ ] **Import Excel File**
  - Click "Import Census Data"
  - Upload Excel file with census data
  - Verify preview displays correctly
  - Verify structure detection works:
    - Detects site column
    - Detects month columns
    - Detects species data

- [ ] **Confirm Import**
  - Review preview data
  - Select import options (year, site, months)
  - Click "Confirm Import"
  - Verify import results page shows:
    - Total rows processed
    - Successful imports
    - Errors (if any)
    - Created census records
    - Created observations

- [ ] **Import Error Handling**
  - Upload file with invalid data
  - Verify error messages display
  - Verify row numbers shown for errors
  - Verify import stops gracefully

#### 4.4 Export Census Data
- [ ] **Export with Filters**
  - Navigate to: `/locations/data/export/`
  - Select filters: Site, Year, Month, Date Range
  - Click "Export"
  - Verify Excel file downloads
  - Open file and verify:
    - All selected data included
    - Format matches import template
    - Totals calculated correctly

- [ ] **Export All Data**
  - Export without filters
  - Verify all census data included

#### 4.5 Census Totals View
- [ ] **View Aggregated Totals**
  - Navigate to: `/locations/data/totals/`
  - Verify totals table displays
  - Verify filters work (site, year, month)
  - Verify breakdown button works

- [ ] **Species Breakdown**
  - Click "View Breakdown" on a row
  - Verify species details display
  - Verify counts per species correct

---

### ✅ **5. IMAGE PROCESSING (AI BIRD DETECTION)**

#### 5.1 Image Upload (CAPTURE Stage)
- [ ] **Upload Image**
  - Navigate to: `/image-processing/upload/`
  - Upload bird image (JPG/PNG)
  - Enter title and optional site hint
  - Verify image uploads successfully
  - Verify status shows "CAPTURED"

- [ ] **View Uploaded Images**
  - Navigate to: `/image-processing/list/`
  - Verify all uploaded images display
  - Verify pagination works
  - Verify status indicators

#### 5.2 AI Processing (CLARIFY Stage)
- [ ] **Start Processing**
  - Select image with "CAPTURED" status
  - Click "Process with AI"
  - Verify processing starts
  - Verify status changes to "CLARIFIED" then "ORGANIZED"
  - Verify processing result created

- [ ] **View Processing Results**
  - Navigate to: `/image-processing/process/`
  - Verify results display:
    - Detected species
    - Confidence score
    - Total detections
    - Bounding box coordinates

- [ ] **View Image with Bounding Boxes**
  - Navigate to: `/image-processing/review/image-with-bbox/<result_id>/`
  - Verify image displays with bounding boxes
  - Verify species labels visible

#### 5.3 Review Results (REFLECT Stage - ADMIN only)
- [ ] **Access Review Page** (ADMIN/SUPERADMIN only)
  - Navigate to: `/image-processing/review/`
  - Verify FIELD_WORKER cannot access (403 error)
  - Verify ADMIN can access

- [ ] **Review Pending Results**
  - Verify pending results list displays
  - Verify pagination works
  - Verify filters work (species, confidence, date)

- [ ] **Approve Result**
  - Select result
  - Click "Approve"
  - Add review notes (optional)
  - Verify status changes to "APPROVED"
  - Verify status changes to "REFLECTED"

- [ ] **Reject Result**
  - Select result
  - Click "Reject"
  - Add rejection reason
  - Verify status changes to "REJECTED"

- [ ] **Override Result**
  - Select result
  - Click "Override"
  - Select new species
  - Enter new count (optional)
  - Add override reason
  - Verify override saves correctly

- [ ] **Review History**
  - Navigate to: `/image-processing/review-history/`
  - Verify all reviewed results display
  - Verify filters work

#### 5.4 Allocate to Census (ENGAGE Stage)
- [ ] **Allocate Result**
  - Navigate to: `/image-processing/allocate/`
  - Select approved/overridden result
  - Click "Allocate to Census"
  - Select Site, Year, Month, Census
  - Verify allocation succeeds
  - Verify status changes to "ENGAGED"
  - Verify census observation created

- [ ] **View Allocation History**
  - From result detail
  - Verify allocation history displays
  - Verify allocation details correct

- [ ] **Delete Allocation**
  - Delete an allocation
  - Verify allocation removed
  - Verify census observation removed (if created)

#### 5.5 Batch Processing
- [ ] **Batch Process Images**
  - Select multiple images
  - Click "Batch Process"
  - Verify all images process
  - Verify progress updates

#### 5.6 Model Management
- [ ] **Model Selection**
  - Navigate to: `/image-processing/models/`
  - Verify available models list
  - Verify current model highlighted

- [ ] **Benchmark Models**
  - Navigate to: `/image-processing/benchmark/`
  - Run benchmark on test images
  - Verify results compare models

---

### ✅ **6. ANALYTICS & REPORTING**

#### 6.1 Analytics Dashboard
- [ ] **View Main Dashboard**
  - Navigate to: `/analytics/`
  - Verify summary statistics display:
    - Total birds
    - Total sites
    - Total species
  - Verify recent census list
  - Verify top species chart

#### 6.2 Site Analytics
- [ ] **View Site Analytics**
  - Navigate to: `/analytics/sites/`
  - Select site
  - Verify site statistics display:
    - Total birds
    - Species count
    - Census records
  - Verify charts display correctly

#### 6.3 Population Trends
- [ ] **View Population Trends**
  - Navigate to: `/analytics/population-trends/`
  - Verify trend charts display
  - Verify year-over-year comparisons

#### 6.4 Annual Trends Report
- [ ] **View Annual Trends**
  - Navigate to: `/analytics/annual-trends/`
  - Verify annual statistics table displays
  - **VERIFY SPECIES COUNT** (should include both species FK and species_name)
  - Verify charts display:
    - Top 5 species composition
    - Year-over-year trends
    - Top 3 species abundance
    - Species diversity over time

#### 6.5 Report Generation
- [ ] **Generate Report**
  - Navigate to: `/analytics/reports/generate/`
  - Select report type (SITE_REPORT, SPECIES_REPORT, ANNUAL_REVIEW)
  - Select date range
  - Select sites (optional)
  - Click "Generate Report"
  - Verify report generates
  - Verify download works (PDF/Excel/DOCX)

- [ ] **DOCX Template Filling**
  - Generate DOCX report
  - Verify template fills correctly
  - Verify all fields populated
  - Verify charts/images included

#### 6.6 Census Records Analytics
- [ ] **View Census Records**
  - Navigate to: `/analytics/census-records/`
  - Verify census records list
  - Verify filters work
  - Verify statistics display

---

### ✅ **7. WEATHER FORECASTING**

#### 7.1 Weather Dashboard
- [ ] **View Weather Dashboard**
  - Navigate to: `/weather/`
  - Verify dashboard displays
  - Verify current weather for sites
  - Verify forecast charts

#### 7.2 Fetch Weather Data
- [ ] **Fetch Weather for Site**
  - Navigate to: `/weather/forecast/`
  - Select site
  - Click "Fetch Weather"
  - Verify weather data loads
  - Verify forecast displays
  - Verify alerts generated (if conditions warrant)

#### 7.3 Weather Alerts
- [ ] **View Alerts**
  - Navigate to: `/weather/alerts/`
  - Verify alerts list displays
  - Verify filters work (status, severity)
  - Verify alert details display:
    - Severity level
    - Valid from/until
    - Affected sites
    - Description

- [ ] **Alert Filtering**
  - Filter by ACTIVE alerts
  - Filter by UPCOMING alerts
  - Filter by EXPIRED alerts
  - Verify filters work correctly

#### 7.4 Fieldwork Schedule
- [ ] **View Fieldwork Schedule**
  - Navigate to: `/weather/schedule/`
  - Verify schedule displays
  - Verify weather conditions shown

---

### ✅ **8. ADMIN SYSTEM (SUPERADMIN)**

#### 8.1 Admin Dashboard
- [ ] **View Admin Dashboard**
  - Navigate to: `/admin-system/`
  - Verify dashboard displays
  - Verify system statistics
  - Verify recent activity

#### 8.2 Role Management
- [ ] **View Role Permissions**
  - Navigate to: `/admin-system/roles/`
  - Verify all roles display
  - Verify default permissions shown

- [ ] **Edit Role Permissions**
  - Select role
  - Modify permissions
  - Verify changes save
  - Verify users with that role affected

#### 8.3 System Configuration
- [ ] **View System Config**
  - Navigate to: `/admin-system/config/`
  - Verify configuration options
  - Verify backup settings

#### 8.4 Backup & Restore
- [ ] **Create Backup**
  - Navigate to: `/admin-system/backup/`
  - Click "Create Backup"
  - Verify backup created
  - Verify backup appears in list

- [ ] **Restore Backup**
  - Select backup
  - Click "Restore"
  - Verify restore process works

#### 8.5 System Logs
- [ ] **View Activity Logs**
  - Navigate to: `/system-logs/activity/`
  - Verify logs display
  - Verify filters work
  - Verify IP address and user agent logged

- [ ] **View Audit Trail**
  - Navigate to: `/system-logs/audit/`
  - Verify audit entries display
  - Verify all user actions logged

---

### ✅ **9. DATA INTEGRITY & CALCULATIONS**

#### 9.1 Census Totals Calculation
- [ ] **Verify Automatic Totals**
  - Add observation to census
  - Verify census total_birds updates
  - Verify census total_species updates
  - Verify month totals update
  - Verify year totals update

#### 9.2 Year Totals Fix Command
- [ ] **Run Fix Command**
  - Run: `python manage.py fix_year_totals`
  - Verify totals recalculate correctly
  - Verify no errors

#### 9.3 Species Count Accuracy
- [ ] **Verify Species Count**
  - Create observations with species FK
  - Create observations with species_name only
  - Verify both counted in analytics
  - Check annual trends report species count

---

### ✅ **10. PERMISSIONS & SECURITY**

#### 10.1 Permission Enforcement
- [ ] **Test Permission Decorators**
  - Login as FIELD_WORKER
  - Try to access `/admin-system/` (should fail)
  - Try to modify species (should fail)
  - Try to add sites (should fail)
  - Try to review AI results (should fail)
  - Verify all show 403 error

- [ ] **Test Permission Overrides**
  - Override FIELD_WORKER permission
  - Grant `can_add_sites` permission
  - Verify FIELD_WORKER can now add sites
  - Reset to defaults
  - Verify permission removed

#### 10.2 CSRF Protection
- [ ] **Test CSRF**
  - Try to submit form without CSRF token
  - Verify request rejected
  - Verify error message

#### 10.3 Input Validation
- [ ] **Test Invalid Inputs**
  - Try to enter negative bird count
  - Try to enter invalid date
  - Try to enter invalid coordinates
  - Verify all show validation errors

---

### ✅ **11. API ENDPOINTS** (if applicable)

#### 11.1 Weather API
- [ ] **Fetch Weather API**
  - POST to: `/weather/api/fetch/`
  - Send site coordinates
  - Verify JSON response
  - Verify weather data returned

#### 11.2 Site Map Data API
- [ ] **Get Map Data**
  - GET: `/locations/api/sites/<site_id>/map-data/`
  - Verify JSON response
  - Verify census data included

---

### ✅ **12. UI/UX & RESPONSIVENESS**

#### 12.1 Navigation
- [ ] **Test Sidebar Navigation**
  - Verify all menu items visible
  - Verify menu items show/hide based on permissions
  - Verify active page highlighted

#### 12.2 Forms
- [ ] **Test Form Validation**
  - Submit empty forms
  - Verify required field errors
  - Verify field format validation

#### 12.3 Pagination
- [ ] **Test Pagination**
  - Navigate through paginated lists
  - Verify page numbers work
  - Verify "Next/Previous" buttons work

#### 12.4 Search & Filters
- [ ] **Test All Search Functions**
  - Species search
  - Site search
  - Census date filters
  - Verify all work correctly

---

## 🧪 **TESTING WORKFLOWS**

### **Workflow 1: Complete Census Data Entry**
1. Create site
2. Create census year
3. Create census month
4. Create census record
5. Add multiple observations
6. Verify totals calculate
7. Export data
8. Verify export matches input

### **Workflow 2: AI Image Processing Pipeline**
1. Upload bird image
2. Process with AI
3. Review result (as ADMIN)
4. Approve result
5. Allocate to census
6. Verify observation created in census
7. Verify totals update

### **Workflow 3: Data Import Workflow**
1. Download template
2. Fill template with data
3. Import Excel file
4. Review preview
5. Confirm import
6. Verify data in census records
7. Verify totals calculated

### **Workflow 4: Analytics & Reporting**
1. Add census data (multiple sites/years)
2. View analytics dashboard
3. Generate site report
4. Generate annual report
5. View population trends
6. Export reports

### **Workflow 5: User Management**
1. Create FIELD_WORKER user
2. Override permissions
3. Test overridden permissions
4. Reset to defaults
5. Verify permissions reset

---

## 📊 **TEST DATA REQUIREMENTS**

### **Minimum Test Data Needed:**
- **3 Sites** (different types: coastal, wetland, forest)
- **2 Years** of data (2024, 2025)
- **12 Months** of census data (at least 2-3 months per year)
- **10-15 Species** (mix of different families)
- **50+ Observations** (distributed across sites/years)
- **5-10 Images** for AI processing
- **2-3 Users** (one of each role)

---

## ✅ **PASS/FAIL CRITERIA**

### **Critical Features (Must Pass):**
- ✅ User authentication and role-based access
- ✅ Species CRUD operations
- ✅ Site and census creation
- ✅ Observation entry and totals calculation
- ✅ Data import/export
- ✅ AI image processing workflow
- ✅ Analytics dashboard and reports
- ✅ Permission enforcement
- ✅ Error handling and validation
- ✅ Security (CSRF, XSS, SQL injection protection)

### **Important Features (Should Pass):**
- ✅ Weather forecasting
- ✅ Batch operations
- ✅ Advanced filtering
- ✅ Report generation (all formats)

### **Nice-to-Have (Optional):**
- ✅ Model benchmarking
- ✅ Advanced analytics charts
- ✅ Export customization

---

### ✅ **13. ERROR HANDLING & VALIDATION**

#### 13.1 Input Validation Errors
- [ ] **Invalid Species Data**
  - Try to create species with empty name
  - Try to create species with invalid IUCN status
  - Try to upload invalid image format
  - Verify validation errors display
  - Verify form doesn't submit

- [ ] **Invalid Site Data**
  - Try to create site with empty name
  - Try to create site with invalid coordinates format
  - Try to enter negative coordinates
  - Verify validation errors display

- [ ] **Invalid Census Data**
  - Try to add observation with negative count
  - Try to add observation with zero count
  - Try to add observation with invalid date
  - Try to add observation with future date
  - Verify validation errors display

- [ ] **Invalid Excel Import**
  - Upload non-Excel file (e.g., .txt, .pdf)
  - Upload Excel with wrong format
  - Upload Excel with missing required columns
  - Upload Excel with invalid data types
  - Verify error messages display
  - Verify row numbers shown for errors

#### 13.2 Permission Errors (403 Forbidden)
- [ ] **Unauthorized Access Attempts**
  - Login as FIELD_WORKER
  - Try to access `/admin-system/` (should show 403)
  - Try to access `/admin-system/users/` (should show 403)
  - Try to modify species (should show 403)
  - Try to review AI results (should show 403)
  - Verify 403 error page displays
  - Verify error message is clear

- [ ] **Permission Override Edge Cases**
  - Try to override permission when not SUPERADMIN
  - Try to reset permissions when not authorized
  - Verify proper error handling

#### 13.3 Not Found Errors (404)
- [ ] **Invalid URLs**
  - Navigate to non-existent species: `/fauna/species/invalid-id/`
  - Navigate to non-existent site: `/locations/sites/invalid-id/`
  - Navigate to non-existent census: `/locations/census/invalid-id/`
  - Verify 404 error page displays
  - Verify helpful error message

- [ ] **Deleted/Archived Resources**
  - Try to access archived species
  - Try to access archived site
  - Verify appropriate handling (404 or "archived" message)

#### 13.4 Database Constraint Errors
- [ ] **Duplicate Employee ID**
  - Try to create user with existing employee ID
  - Verify error message displays
  - Verify form doesn't submit

- [ ] **Duplicate Site Name**
  - Try to create site with existing name
  - Verify error handling (if constraint exists)

- [ ] **Foreign Key Violations**
  - Try to delete species with observations
  - Try to delete site with census data
  - Verify proper error message
  - Verify cascade behavior works correctly

#### 13.5 File Upload Errors
- [ ] **Image Upload Errors**
  - Try to upload file that's too large
  - Try to upload invalid file type (e.g., .txt instead of .jpg)
  - Try to upload corrupted image file
  - Verify error messages display
  - Verify upload fails gracefully

- [ ] **Excel Import File Errors**
  - Try to upload empty Excel file
  - Try to upload corrupted Excel file
  - Try to upload Excel with too many rows
  - Verify error handling

#### 13.6 Form Validation Errors
- [ ] **Required Field Validation**
  - Submit forms with empty required fields
  - Verify field-level error messages
  - Verify form doesn't submit
  - Verify error styling (red borders, error text)

- [ ] **Format Validation**
  - Enter invalid email format
  - Enter invalid date format
  - Enter invalid coordinate format
  - Enter text in numeric fields
  - Verify format validation errors

- [ ] **Range Validation**
  - Enter negative numbers where not allowed
  - Enter numbers outside valid range
  - Enter dates outside valid range
  - Verify range validation errors

#### 13.7 API Error Handling
- [ ] **Weather API Errors**
  - Test with invalid coordinates
  - Test with network error (if applicable)
  - Verify error messages display
  - Verify graceful degradation

- [ ] **Image Processing Errors**
  - Process image when model not available
  - Process corrupted image file
  - Process unsupported image format
  - Verify error handling
  - Verify user-friendly error messages

#### 13.8 Session & Authentication Errors
- [ ] **Expired Session**
  - Let session expire
  - Try to submit form
  - Verify redirect to login
  - Verify data not lost (if possible)

- [ ] **CSRF Token Errors**
  - Submit form without CSRF token
  - Verify 403 error
  - Verify helpful error message

- [ ] **Concurrent Modification**
  - Edit same record in two browser tabs
  - Save in both tabs
  - Verify proper handling (last save wins or conflict detection)

#### 13.9 Data Integrity Errors
- [ ] **Invalid Date Ranges**
  - Create census with date before site creation
  - Create observation with date outside census date range
  - Verify validation errors

- [ ] **Circular Dependencies**
  - Try to create circular references (if applicable)
  - Verify error handling

- [ ] **Orphaned Records**
  - Delete parent record with children
  - Verify cascade behavior or error message

#### 13.10 Edge Cases
- [ ] **Empty Data Sets**
  - View analytics with no data
  - View species list with no species
  - View census with no observations
  - Verify empty state messages display
  - Verify no errors occur

- [ ] **Very Large Data Sets**
  - Import very large Excel file (1000+ rows)
  - View list with 1000+ items
  - Verify pagination works
  - Verify performance acceptable

- [ ] **Special Characters**
  - Enter data with special characters: `!@#$%^&*()`
  - Enter data with unicode characters
  - Enter data with SQL injection attempts
  - Verify proper escaping
  - Verify no errors

- [ ] **SQL Injection Attempts**
  - Try SQL injection in search fields
  - Try SQL injection in form fields
  - Verify queries are parameterized
  - Verify no database errors

- [ ] **XSS Attempts**
  - Enter `<script>` tags in text fields
  - Enter HTML in description fields
  - Verify proper escaping
  - Verify no script execution

#### 13.11 Error Message Quality
- [ ] **Error Message Clarity**
  - Verify error messages are user-friendly
  - Verify error messages are specific
  - Verify error messages suggest solutions
  - Verify technical errors don't expose system details

- [ ] **Error Message Localization**
  - Verify error messages are in correct language
  - Verify consistent error message format

- [ ] **Error Logging**
  - Trigger various errors
  - Check system logs: `/system-logs/activity/`
  - Verify errors are logged
  - Verify error details captured (without exposing sensitive data)

#### 13.12 Recovery & Rollback
- [ ] **Transaction Rollback**
  - Start multi-step operation
  - Cause error in middle
  - Verify partial data not saved
  - Verify database consistency maintained

- [ ] **Import Rollback**
  - Import file with errors
  - Verify successful rows saved
  - Verify failed rows not saved
  - Verify error report accurate

---

## 🐛 **COMMON ISSUES TO CHECK**

1. **Species Count in Analytics**
   - Verify counts include both `species` FK and `species_name` fields
   - Check annual trends report specifically

2. **Permission Overrides**
   - Verify None values work correctly
   - Verify reset to defaults works

3. **Image Processing Status**
   - Verify status transitions: CAPTURED → CLARIFIED → ORGANIZED → REFLECTED → ENGAGED
   - Verify review access restricted to ADMIN

4. **Totals Calculation**
   - Verify automatic updates when observations added/removed
   - Run `fix_year_totals` command if totals seem wrong

5. **Static Files**
   - Verify CSS/JS load correctly
   - Run `collectstatic` if styles missing

6. **Error Handling**
   - Verify all error cases handled gracefully
   - Verify error messages are user-friendly
   - Verify no system details exposed in errors
   - Verify errors are logged properly

---

## 📝 **TEST EXECUTION LOG**

Use this section to track your testing progress:

**Date**: _______________  
**Tester**: _______________  
**Environment**: Development / Production

**Results**:
- [ ] Section 1: Authentication - PASS / FAIL
- [ ] Section 2: Species Management - PASS / FAIL
- [ ] Section 3: Site & Census - PASS / FAIL
- [ ] Section 4: Import/Export - PASS / FAIL
- [ ] Section 5: Image Processing - PASS / FAIL
- [ ] Section 6: Analytics - PASS / FAIL
- [ ] Section 7: Weather - PASS / FAIL
- [ ] Section 8: Admin System - PASS / FAIL
- [ ] Section 9: Data Integrity - PASS / FAIL
- [ ] Section 10: Permissions - PASS / FAIL
- [ ] Section 11: API - PASS / FAIL
- [ ] Section 12: UI/UX - PASS / FAIL
- [ ] Section 13: Error Handling - PASS / FAIL

**Issues Found**:
1. 
2. 
3. 

**Notes**:
- 

---

## 🚀 **QUICK TEST COMMANDS**

```bash
# Run Django system check
python manage.py check

# Run all tests
python manage.py test

# Fix year totals
python manage.py fix_year_totals

# Collect static files
python manage.py collectstatic

# Check database
python manage.py dbshell

# View migrations
python manage.py showmigrations
```

---

**End of Test Plan**


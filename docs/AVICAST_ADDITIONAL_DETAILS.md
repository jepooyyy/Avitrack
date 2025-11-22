# **AVICAST: Additional Technical Details & Sub-Features**

> **Version**: 1.0  
> **Last Updated**: January 2025  
> **Purpose**: Expanded technical documentation covering granular sub-features and detailed implementations

---

## **Table of Contents**

1. [Admin System Sub-Features](#1-admin-system-sub-features)
2. [Main Application Sub-Features](#2-main-application-sub-features)
3. [Analytics Print & Download](#3-analytics-print--download)
4. [Weather Alert System Details](#4-weather-alert-system-details)
5. [Data Request System Workflow](#5-data-request-system-workflow)

---

## **1. Admin System Sub-Features**

### **1.1 User Management - Bulk Actions**

**Purpose**: Perform batch operations on multiple users simultaneously

**Features**:
- **Multi-Select Interface**: Checkbox selection for user rows
- **Bulk Archive**: Archive multiple users at once
- **Bulk Disable**: Deactivate multiple accounts
- **Bulk Activate**: Reactivate multiple accounts
- **Bulk Delete**: Permanent removal (with confirmation)
- **Bulk Role Change**: Assign new role to multiple users

**Implementation**:
- `bulk_user_action` view in `apps/admin_system/views.py`
- AJAX-based form submission
- Progress tracking for large batches
- Error handling for partial failures

**URL**: `/admin-system/users/bulk-action/`

---

### **1.2 User Management - Credentials Display**

**Purpose**: Show generated credentials after user creation

**Features**:
- **Modal Display**: Pop-up showing employee ID and temporary password
- **Session Storage**: Credentials stored temporarily in session
- **Copy to Clipboard**: One-click copy functionality
- **Auto-Clear**: Credentials removed from session after display
- **Printable Version**: Option to print credentials

**URL**: `/admin-system/users/<id>/credentials/`

---

### **1.3 User-Specific Permission Override**

**Purpose**: Grant individual users custom permissions beyond their role

**Features**:
- **Permission Selection**: Checkbox matrix of all permissions
- **Override Mode**: Supplements or replaces role permissions
- **Permission Inheritance**: Display role permissions alongside custom
- **Confirmation Dialog**: Warning about permission elevation
- **Audit Trail**: Log all permission overrides

**URL**: `/admin-system/roles/user/<id>/permissions/`

---

### **1.4 System Monitoring - Database Statistics**

**Purpose**: Monitor database health and performance

**Features**:
- **Table List**: All database tables with record counts
- **Table Size**: Storage used per table
- **Growth Trends**: Historical record growth
- **Index Analysis**: Index usage and recommendations
- **Query Performance**: Slow query identification

**URL**: `/admin-system/monitoring/`

---

### **1.5 System Monitoring - Activity Logs**

**Purpose**: Track all admin activities for security

**Features**:
- **Activity Types**: CREATE, UPDATE, DELETE, BULK_ACTION, LOGIN, LOGOUT
- **Filtering**: By user, date range, activity type
- **Search**: Full-text search across activity descriptions
- **Export**: Download logs as CSV/Excel
- **Real-Time**: Live activity feed option

**Models**:
- `AdminActivity`: Stores all admin actions with metadata

---

### **1.6 Backup Management - Restore Operations**

**Purpose**: Restore system from backup files

**Features**:
- **Restore from Existing**: Select from created backups
- **Restore from Upload**: Upload external backup file
- **Restore Options**: Full or partial restore
- **Database Lock Check**: Prevents restore during server runtime
- **Backup Validation**: Verify backup file integrity
- **Post-Restore Actions**: Automatic server restart prompt

**Implementation**:
- `SimpleRestore` class in `scripts/backup/restore_backup_simple.py`
- ZIP file extraction
- Database restoration from SQL dumps
- Media file restoration

**URL**: `/admin-system/backups/restore/`

---

## **2. Main Application Sub-Features**

### **2.1 Species Management - Family Management**

**Purpose**: Organize species into taxonomic families

**Features**:
- **Family CRUD**: Create, edit, delete bird families
- **Category Selection**: Water Birds, Land Birds, Raptors, etc.
- **Family Images**: Upload representative images
- **Family Description**: Add taxonomic information
- **Species Association**: Link species to families
- **Hierarchical View**: Browse by family → species

**Model**: `BirdFamily` in `apps/fauna/models.py`

**URLs**:
- List: `/fauna/families/`
- Create: `/fauna/families/create/`
- Edit: `/fauna/families/<id>/edit/`

---

### **2.2 Site Management - Import Workflow**

**Purpose**: Import census data from mobile applications

**Features**:
- **Template Download**: Standardized Excel template
- **File Upload**: Upload filled template
- **Data Validation**: Format checking, duplicate detection
- **Smart Matching**: Automatic species and site matching
- **Preview**: Review before import
- **Field Worker Approval**: Admin must approve imports from field workers
- **Conflict Resolution**: Handle duplicate entries

**Implementation**:
- `census_import_export_hub` view in `apps/locations/views.py`
- OpenPyXL for Excel parsing
- Pandas for data processing

**URL**: `/sites/data/`

---

### **2.3 Census Management - Batch Entry**

**Purpose**: Add multiple species observations at once

**Features**:
- **Multi-Species Form**: Add 5-10 species in one form submission
- **Auto-Complete**: Species name suggestions
- **Count Validation**: Ensure positive numbers
- **Notes Field**: Add observations per species
- **Bulk Actions**: Delete, copy, or modify multiple observations

**URL**: `/sites/<uuid>/years/<year>/months/<month>/census/<uuid>/batch/`

---

### **2.4 Image Processing - Batch Processing**

**Purpose**: Process multiple images simultaneously

**Features**:
- **Multi-Select**: Choose multiple images for processing
- **Processing Queue**: Sequential processing with progress
- **Error Handling**: Continue on individual failures
- **Batch Results**: View all results together
- **Batch Review**: Approve/reject multiple results

**Implementation**:
- `ProcessingBatch` model tracks batch processing
- Asynchronous task queue (optional)
- Progress tracking via AJAX

---

### **2.5 Image Processing - Bounding Box Visualization**

**Purpose**: Display AI detection results on images

**Features**:
- **Detection Overlay**: Draw bounding boxes on images
- **Confidence Labels**: Show confidence scores
- **Toggle View**: Switch between original and annotated
- **Color Coding**: Different colors for different species
- **Zoom**: Interactive image zoom for details

**Implementation**:
- PIL/Pillow for image annotation
- Canvas-based rendering in frontend
- Static image generation for storage

---

## **3. Analytics Print & Download**

### **3.1 Print Functionality**

**Purpose**: Print analytics dashboards and reports

**Features**:
- **Print Dashboard**: Full dashboard with all charts
- **Print Specific Chart**: Individual chart printing
- **Print Reports**: Formatted report printing
- **Print Optimization**: Landscape/portrait modes
- **Print Preview**: WYSIWYG preview before printing
- **CSS Print Styles**: Optimized styles for printing

**Implementation**:
- `@media print` CSS rules
- JavaScript print dialog trigger
- Chart.js canvas to image conversion

**URL**: `/analytics/print/`

---

### **3.2 Download Functionality**

**Purpose**: Export analytics data and visualizations

**Download Formats**:

#### **Chart Downloads**
- **PNG**: High-resolution images
- **JPEG**: Compressed images
- **SVG**: Vector graphics
- **PDF**: Multi-page documents

#### **Data Downloads**
- **CSV**: Comma-separated values
- **Excel**: .xlsx format with formatting
- **JSON**: Structured data

#### **Report Downloads**
- **PDF Reports**: Multi-section reports
- **Word Documents**: Editable documents
- **Excel Reports**: Data sheets with charts

**Implementation**:
- Chart.js `.toBase64Image()` for charts
- Pandas for data export
- ReportLab for PDF generation
- OpenPyXL for Excel files

**URLs**:
- Download Chart: `/analytics/download-chart/<chart_id>/`
- Download Data: `/analytics/download-data/<data_id>/`
- Download Report: `/analytics/download-report/<report_id>/`

---

### **3.3 Export Configuration**

**Purpose**: Configure export settings and preferences

**Features**:
- **Quality Settings**: Image resolution selection
- **Format Selection**: Preferred download format
- **Data Range**: Select date range for export
- **Filters**: Apply same filters as dashboard
- **Scheduled Exports**: Automated export generation
- **Email Delivery**: Send exports via email

---

## **4. Weather Alert System Details**

### **4.1 Alert Priority Levels**

**Severity Levels**:
- **CRITICAL**: Immediate safety risk, cancel fieldwork
- **HIGH**: Significant risk, reschedule if possible
- **MEDIUM**: Moderate risk, proceed with caution
- **LOW**: Minor inconvenience, proceed normally

### **4.2 Weather Condition Priority**

**Priority 1 - Weather Conditions** (Most Important):
- **Thunderstorm**: Automatic CRITICAL alert
- **Heavy Rain**: HIGH alert
- **Strong Winds**: HIGH alert
- **Fog/Mist**: MEDIUM alert (visibility reduction)

**Priority 2 - Temperature**:
- Extreme high (>35°C): CRITICAL
- High (32-35°C): HIGH
- Low (<15°C): MEDIUM
- Extreme low (<10°C): HIGH

**Priority 3 - Wind Speed**:
- Dangerous (>40 km/h): CRITICAL
- High (30-40 km/h): HIGH
- Moderate (20-30 km/h): MEDIUM

**Priority 4 - Precipitation**:
- Extreme (>20mm): CRITICAL
- Heavy (10-20mm): HIGH
- Moderate (5-10mm): MEDIUM
- Light (1-5mm): LOW

**Priority 5 - Visibility**:
- Dangerous (<2km): HIGH
- Poor (2-5km): MEDIUM
- Reduced (5-8km): LOW

### **4.3 Alert Aggregation**

**Multi-Site Alerts**:
- One alert can affect multiple sites
- Grouped by date for dashboard display
- Individual site severity shown
- Combined alert summary

**Alert Groups**:
```python
# Example alert groups by day
{
    "2025-01-15": {
        "alerts": [
            {
                "severity": "CRITICAL",
                "type": "thunderstorm",
                "sites": ["Site A", "Site B"],
                "valid_from": "2025-01-15 14:00",
                "valid_until": "2025-01-15 18:00"
            }
        ]
    }
}
```

---

### **4.4 Field Work Optimization Scoring**

**Score Calculation** (0-100 points):

```python
score = 100  # Start with perfect score

# Temperature penalty (ideal: 15-25°C)
if temperature < 10 or temperature > 30:
    score -= 20
elif temperature < 15 or temperature > 25:
    score -= 10

# Humidity penalty (ideal: 40-70%)
if humidity > 80 or humidity < 30:
    score -= 15
elif humidity > 70 or humidity < 40:
    score -= 5

# Wind penalty (ideal: < 20 km/h)
if wind_speed > 30:
    score -= 25
elif wind_speed > 20:
    score -= 15

# Precipitation penalty
if precipitation > 5:
    score -= 30
elif precipitation > 2:
    score -= 15

# Visibility penalty
if visibility < 5:
    score -= 20
elif visibility < 10:
    score -= 10

return max(0, score)
```

**Recommendation Levels**:
- 80-100: EXCELLENT (proceed with fieldwork)
- 60-79: GOOD (proceed, monitor conditions)
- 40-59: MODERATE (proceed with caution)
- 20-39: POOR (consider postponing)
- 0-19: NOT_RECOMMENDED (cancel or reschedule)

---

## **5. Data Request System Workflow**

### **5.1 Request Creation**

**Fields Required**:
- Request type (species, site, census, etc.)
- Target object (if updating existing)
- New data (if creating)
- Justification/reason
- Priority (LOW, MEDIUM, HIGH, URGENT)

**Permissions**:
- Only FIELD_WORKER users can create requests
- Requests are automatically assigned PENDING status
- Email notification sent to admins

---

### **5.2 Request Review Process**

**Admin Actions**:
1. **Review Request**: View request details and supporting data
2. **Approve**: System automatically applies changes
3. **Reject**: Add rejection reason, notification sent
4. **Request Clarification**: Ask for more information

**Auto-Application on Approval**:
- System creates/updates database records
- Logs action in UserActivity
- Sends notification to requestor
- Updates related aggregation data

---

### **5.3 Request Status Transitions**

```
PENDING → APPROVED → COMPLETED
    ↓
REJECTED
    ↓
CANCELLED (by requestor)
```

**Status Descriptions**:
- **PENDING**: Awaiting admin review
- **UNDER_REVIEW**: Currently being reviewed
- **APPROVED**: Approved, changes applying
- **REJECTED**: Rejected by admin
- **COMPLETED**: Successfully applied
- **CANCELLED**: Cancelled by requestor

---

### **5.4 Request Types & Auto-Actions**

#### **Species Add Request**
- Creates new Species record
- Links to BirdFamily if specified
- Sets IUCN status
- Uploads species image

#### **Species Update Request**
- Updates existing Species fields
- Maintains historical data
- Updates related CensusObservations

#### **Site Add Request**
- Creates new Site record
- Validates GPS coordinates
- Uploads site image
- Sets default status to "under_monitoring"

#### **Census Add Request**
- Creates Census record
- Creates CensusObservation records
- Auto-calculates totals
- Updates month and year totals

#### **Data Import Request**
- Validates import file
- Creates bulk CensusObservation records
- Handles duplicate detection
- Generates import report

---

## **Conclusion**

This additional documentation supplements the main `AVICAST_COMPLETE_SYSTEM_DOCUMENTATION.md` by providing granular details on sub-features, advanced workflows, and technical implementations that were not fully expanded in the primary document.

**Key Additions**:
- Bulk operations in user management
- Analytics print/download features
- Weather alert system details
- Data request workflow automation
- Advanced features across all modules

**Next Steps**:
1. Integrate these details into the main documentation
2. Create developer guides for each sub-feature
3. Add API documentation for programmatic access
4. Create user guides for end-users











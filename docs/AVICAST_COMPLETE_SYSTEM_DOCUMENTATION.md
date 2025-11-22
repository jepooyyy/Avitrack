# **AVICAST: Complete System Architecture & Functional Specification**

> **Version**: 1.0  
> **Last Updated**: January 2025  
> **Purpose**: Complete technical documentation of the AVICAST Biodiversity CRM System

---

## **Executive Summary**

**AVICAST** is a comprehensive biodiversity management platform designed for local deployment with strict data privacy controls. The system provides **AI-powered bird detection**, hierarchical data management, role-based access control, and analytics capabilities for wildlife monitoring organizations.

### **System Purpose**
Transform traditional, chaotic biodiversity data management (spreadsheets, paper records) into a modern, systematic platform that enables researchers, conservationists, and government agencies to efficiently track species populations, analyze trends, and make data-driven conservation decisions.

---

## **Table of Contents**

1. [Architectural Overview](#1-architectural-overview)
2. [Authentication & Login System](#2-authentication--login-system)
3. [Admin System (Super Admin Portal)](#3-admin-system-super-admin-portal)
4. [Main Application (Operational Portal)](#4-main-application-operational-portal)
5. [Cross-Module Integration](#5-cross-module-integration)
6. [Data Flow & Workflows](#6-data-flow--workflows)
7. [Technical Implementation Details](#7-technical-implementation-details)

---

## **1. Architectural Overview**

### **1.1 System Architecture**

The AVICAST system is split into **two distinct operational domains**:

```
┌─────────────────────────────────────────────────────────────┐
│                    AVICAST SYSTEM                            │
├─────────────────────────────────────────────────────────────┤
│                                                               │
│  ┌──────────────────────┐    ┌──────────────────────┐      │
│  │   ADMIN SYSTEM       │    │  MAIN APPLICATION    │      │
│  │  (Super Admin Only)  │    │  (Admin + Field      │      │
│  │                      │    │   Workers)           │      │
│  │  - User Management   │    │                      │      │
│  │  - Role & Permissions│    │  - Species Mgmt      │      │
│  │  - System Monitoring │    │  - Site & Census     │      │
│  │  - Backups           │    │  - Image Processing  │      │
│  │  - Data Export       │    │  - Analytics         │      │
│  └──────────────────────┘    │  - Weather Forecast  │      │
│                              └──────────────────────┘      │
│                                                               │
└─────────────────────────────────────────────────────────────┘
```

### **1.2 Application Structure**

```
apps/
├── admin_system/      # Super Admin Portal
├── users/             # Authentication & User Models
├── fauna/             # Species Management
├── locations/         # Sites & Census Data
├── image_processing/  # AI Bird Detection Pipeline
├── analytics_new/     # Analytics & Reporting
├── weather/           # Weather Forecasting
└── common/            # Shared Utilities & Permissions
```

### **1.3 Technology Stack**

- **Backend**: Django 5.0+ with Django REST Framework
- **Frontend**: Django Templates + JavaScript
- **Database**: PostgreSQL (Production) / SQLite (Development)
- **AI/ML**: YOLO/Ultralytics for bird detection
- **Visualization**: Plotly, Chart.js
- **Deployment**: Local server with dynamic DNS

---

## **2. Authentication & Login System**

### **2.1 Primary Components**
- **App**: `apps/users`
- **Middleware**: `apps/users/middleware.py` (RoleRestrictionMiddleware)
- **Models**: `User`, `UserActivity`
- **Purpose**: Authenticate users and redirect them to the appropriate portal based on their role

### **2.2 Login Process Flow**

```
User Login Request
      ↓
Credentials Validation
      ↓
Role Identification
      ↓
Redirect to Appropriate Portal
```

### **2.3 Login Types & Redirections**

#### **2.3.1 Super Admin Login**
- **Default Credentials**: `UserID: 010101`, `Password: Avicast123`
- **Redirect**: `admin_system:admin_dashboard`
- **Initial Password Change**: Modal prompt on first login
- **Implementation**:
  - Login view in `apps/users/views.py` checks if `user.role == 'SUPERADMIN'`
  - If `user.password_changed == False`, dashboard injects modal context
  - User clicks "Change Password" → redirects to `admin_system:password_change`
  - User clicks "Not Now" → updates `user.password_changed = True` → modal never shows again

#### **2.3.2 Admin Login**
- **Redirect**: Main dashboard (`locations:dashboard` or configured home)
- **Access**: Full access to all operational features
- **Implementation**: Login view redirects to main app URLs

#### **2.3.3 Field Worker Login**
- **Redirect**: Main dashboard (same as admin)
- **Access**: Limited by permission decorators
- **Implementation**: Same redirect as admin, but permissions are enforced at view level

### **2.4 Security Features**

- **Session-based authentication** (Django's built-in)
- **CSRF protection** enabled
- **Password hashing** (PBKDF2)
- **Audit logging** via `UserActivity` model
- **Role-based redirect middleware** prevents unauthorized access
- **Account status checking** (active, disabled, archived)

---

## **3. Admin System (Super Admin Portal)**

> **Exclusive Access**: `SUPERADMIN` role only  
> **App**: `apps/admin_system`  
> **Purpose**: System configuration, user management, and platform oversight

### **3.1 Admin Dashboard** (`admin_dashboard`)

**Purpose**: High-level system overview and quick actions

**Key Features**:
- **User Statistics**: Total active admins/field workers, currently logged-in users
- **Authorization Log**: Last 10 system activities from `AdminActivity` model
- **System Notifications**: Unread alerts from `AdminNotification` model
- **Recent User Registrations**: Last 5 newly added users
- **System Health Metrics**: Database status, disk usage, memory usage, last backup date
- **Quick Action Cards**: Links to major admin functions

**Data Sources**:
- `User` model (counts, recent users)
- `AdminActivity` model (recent activities)
- `AdminNotification` model (system alerts)
- Custom system metrics

**URL**: `/admin-system/`

---

### **3.2 User Management** (`user_management`)

**Purpose**: Complete CRUD operations on all user accounts

**Key Features**:

#### **3.2.1 User List & Search**
- **Search**: By user ID or full name (first/last name)
- **Filters**: By role (SUPERADMIN/ADMIN/FIELD_WORKER), by status (active/inactive/archived)
- **Sorting**: By creation date, name, or employee ID
- **Pagination**: 25 users per page
- **Statistics**: Total users, active/inactive/archived counts, role distribution

#### **3.2.2 Create User** (`user_create`)
- **Form Fields**: Role selection, First Name, Last Name, Password, Password Confirmation
- **Auto-generated Employee ID**: Format `YY-MMDD-NNN` (e.g., `25-0118-001`)
- **Implementation**: `CustomUserManager.generate_employee_id()` automatically creates sequential IDs
- **Credentials Display**: After creation, shows modal with user ID and password for admin to share
- **Session Storage**: Credentials temporarily stored in session, auto-cleared after display

#### **3.2.3 Update User** (`user_edit`)
- **Editable Fields**: First name, last name, email, role
- **Password Reset**: Option to reset password and generate credentials for user
- **Role Change**: Update user's role (affects permissions immediately)

#### **3.2.4 User Details** (`user_detail`)
- **User Information**: Full profile, employee ID, role, status
- **Activity History**: Last 20 user activities from `UserActivity` model
- **Admin Logs**: Last 10 admin actions for this user
- **Quick Actions**: Edit, archive, disable, delete buttons

#### **3.2.5 Account Actions**
- **Archive**: Soft delete (sets `is_archived=True`, keeps data)
- **Disable**: Deactivates account (sets `is_active=False`)
- **Delete**: Permanent removal (CASCADE deletes related data)
- **Confirmation**: All actions require confirmation modal
- **Bulk Actions**: Select multiple users for batch archive/disable/activate

**URLs**:
- List: `/admin-system/users/`
- Create: `/admin-system/users/create/`
- Detail: `/admin-system/users/<id>/`
- Edit: `/admin-system/users/<id>/edit/`
- Credentials: `/admin-system/users/<id>/credentials/`

---

### **3.3 Roles & Permission Management** (`roles_assignments`, `role_management`)

**Purpose**: Define exact capabilities for ADMIN and FIELD_WORKER roles

**Key Features**:

#### **3.3.1 Role Tabs**
- **Tab Interface**: Switch between ADMIN and FIELD_WORKER role configuration
- **User Counts**: Shows number of users per role

#### **3.3.2 Permission Matrix**
Permissions define what each role can do:

- **`can_generate_reports`**: Access to report generation
- **`can_modify_species`**: Edit/delete species data
- **`can_add_sites`**: Create and edit sites
- **`can_add_birds`**: Create and edit census observations
- **`can_process_images`**: Access image processing workflow
- **`can_access_weather`**: View weather dashboard
- **`can_access_analytics`**: View analytics dashboards
- **`can_manage_users`**: Access user management (SUPERADMIN only by default)

#### **3.3.3 Default Permissions**

**ADMIN Role** (Default: All ON):
- ✅ All operational permissions enabled
- ✅ Generate reports, modify data, add sites/birds
- ✅ Access analytics, weather, image processing
- ❌ User management disabled (SUPERADMIN only)

**FIELD_WORKER Role** (Default: View-Only):
- ✅ View species, sites, census data
- ✅ View analytics and weather
- ❌ Generate reports (must request)
- ❌ Modify species (must request)
- ❌ Add sites/birds (must request)
- ❌ Process images (limited access)

#### **3.3.4 Permission Enforcement**
- Permissions stored in `RolePermission` model (`apps/admin_system/models.py`)
- Enforced by decorators: `@permission_required('permission_name')`
- Located in `apps/common/permissions.py`
- Applied to views across all apps

#### **3.3.5 User-Specific Permission Override** (`user_permission_override`)
- Grant specific users custom permissions beyond their role
- Stored in `UserPermission` model
- Overrides role permissions for that specific user

**URLs**:
- Main: `/admin-system/roles/`
- Management: `/admin-system/roles/management/`
- Assignment: `/admin-system/roles/assignment/`
- User Override: `/admin-system/roles/user/<id>/permissions/`

---

### **3.4 System Monitoring** (`system_monitoring`)

**Purpose**: Monitor database health and system activity

**Key Features**:

#### **3.4.1 Database Statistics**
- **Table Overview**: List all database tables with record counts
- **Pagination**: 12 tables per page
- **Health Indicators**: Total records per table

#### **3.4.2 Activity Monitoring**
- **Recent Activities**: Last 20 admin activities
- **Error Logs**: Last 10 error activities
- **Activity Types**: CREATE, UPDATE, DELETE, BULK_ACTION, etc.

#### **3.4.3 System Configuration**
- **Configuration Keys**: System settings display
- **Edit Capabilities**: Update system configuration values

**URL**: `/admin-system/monitoring/`

---

### **3.5 Backup & Recovery Management** (`backup_management`)

**Purpose**: Create, manage, and restore system backups

**Key Features**:

#### **3.5.1 Backup Dashboard**
- **Backup History**: List all created backups with metadata
  - Backup name and timestamp
  - File size (MB)
  - Type (full or partial)
- **Statistics**: Total backups, total size, last backup date
- **Backup Location**: Configurable location (default: `backups/` directory)

#### **3.5.2 Create Backup** (`create_backup`)
- **Backup Types**: Full (database + media) or partial (database only)
- **Contents**: Database dump (.sqlite3 or .sql), media files (.zip)
- **Compression**: Automatic ZIP compression
- **Naming Convention**: `avicast_YYYYMMDD_HHMMSS.zip`
- **Progress Tracking**: Real-time backup status

#### **3.5.3 Backup Operations**
- **Download**: Download backup file to local machine
- **Delete**: Remove backup from server
- **Restore**: Restore system from backup (requires confirmation)
- **Update Location**: Change backup storage directory

#### **3.5.4 Backup Status**
- **Last Backup**: Timestamp of most recent backup
- **Backup Frequency**: Configurable automatic backup schedule
- **Storage Monitoring**: Check available disk space

**URLs**:
- Main: `/admin-system/backups/`
- Create: `/admin-system/backups/create/`
- Download: `/admin-system/backups/download/<name>/`
- Delete: `/admin-system/backups/delete/`
- Restore: `/admin-system/backups/restore/`
- Status: `/admin-system/backups/status/`

---

### **3.6 Data Export** (`export_data`)

**Purpose**: Export system data for external analysis or backup

**Key Features**:
- **Export Formats**: JSON, CSV, Excel
- **Data Selection**: Export specific tables or entire database
- **Filtering**: Export based on date range or criteria
- **Scheduled Exports**: Automated export scheduling

**URL**: `/admin-system/export/`

---

## **4. Main Application (Operational Portal)**

> **Access**: `ADMIN` and `FIELD_WORKER` roles  
> **Purpose**: Day-to-day biodiversity data management and analysis

### **4.1 Species Management** (`apps/fauna`)

**Purpose**: Master catalog of all bird species tracked by the system

**Key Features**:

#### **4.1.1 Family Management**
- **Model**: `BirdFamily`
- **CRUD Operations**: Create, edit, delete bird families
- **Categories**: Water Birds, Land Birds, Raptors, Small Birds, Songbirds, etc.
- **Purpose**: Organize species into taxonomic families

#### **4.1.2 Species List & Search**
- **Display**: Paginated table of all species
- **Search**: By common name or scientific name
- **Filtering**: By family, conservation status, archived status
- **Sorting**: By name, family, conservation status
- **Statistics**: Total species, archived count, by family

#### **4.1.3 Species Detail View**
- **Information Display**:
  - Common name and scientific name
  - Family classification
  - IUCN conservation status (LC, NT, VU, EN, CR, EX, EW)
  - Species image
  - Description/notes
- **Related Data**:
  - Observation count (from census records)
  - Sites where observed
  - Observation history

#### **4.1.4 Create/Edit Species**
- **Fields**: Name, scientific name, family, IUCN status, description, image
- **Image Upload**: Automatic optimization via `OptimizableImageMixin`
- **Validation**: Duplicate name checking
- **Permissions**: Only ADMIN can create/edit
- **Field Worker Action**: Must create `DataRequest` for approval

#### **4.1.5 Archive Species**
- **Soft Delete**: Sets `is_archived=True`, doesn't delete records
- **Data Preservation**: Maintains historical census references
- **Filtering**: Can filter archived species from lists

#### **4.1.6 Data Relationships**
- **Foreign Key**: `CensusObservation.species` → `Species` (one-to-many)
- **Census Integration**: All observation counts link back to species
- **Analytics**: Species data used in analytics and reporting

**Key Models**:
- `BirdFamily`: Taxonomic family classification
- `Species`: Master species data

**URLs**:
- List: `/fauna/`
- Create: `/fauna/create/`
- Detail: `/fauna/<uuid>/`
- Edit: `/fauna/<uuid>/edit/`
- Delete: `/fauna/<uuid>/delete/`

---

### **4.2 Site & Census Management** (`apps/locations`)

**Purpose**: Manage monitoring locations and all census observations. This is the **central hub** of the application.

**Key Features**:

#### **4.2.1 Site Management**

**Site Dashboard**:
- **Card-Based View**: Visual cards for each site with image, name, type
- **List View**: Alternative table view
- **Sorting**: By name, type, status, creation date
- **Statistics**: Total sites, sites with coordinates, active/inactive counts

**Site Details**:
- **Information**: Name, type, coordinates (GPS), description
- **Site Image**: Visual representation of monitoring location
- **Status**: Active, Inactive, Under Monitoring, Restricted Access
- **Audit Info**: Created by, created date, last updated

**CRUD Operations**:
- **Create Site**: Admin-only. Fields: Name, type, coordinates, description
- **Edit Site**: Modify site information
- **Archive Site**: Soft delete (preserves census data)
- **Delete Site**: Requires confirmation, shows related census count

**Data Validation**:
- **Coordinate Format**: Validates GPS coordinates (lat, lon)
- **Multiple Formats**: Accepts decimal, DMS format
- **Normalization**: Automatically formats coordinates consistently

**URLs**:
- Dashboard: `/sites/`
- Create: `/sites/create/`
- Detail: `/sites/<uuid>/`
- Edit: `/sites/<uuid>/edit/`
- Archive: `/sites/<uuid>/archive/`
- Delete: `/sites/<uuid>/delete/`

#### **4.2.2 Bird Census Management**

**Data Hierarchy**:
```
Site → CensusYear → CensusMonth → Census → CensusObservation
```

**Navigation Flow**:

1. **Year Selection** (from Site Detail):
   - Display all years with census data
   - Create new year
   - View year summary: Total census count, total birds, total species

2. **Month Selection** (from Year Detail):
   - Display all months with census data (January - December)
   - Create new month
   - View month summary: Census count, birds recorded, species recorded

3. **Census Detail View** (from Month Detail):
   - List all census records for that month
   - Filter by date
   - Sort by date or observer

4. **Census Record View** (Individual Census):
   - **Metadata**: Census date, lead observer, field team members
   - **Weather Conditions**: Recorded during survey
   - **Notes**: Additional observations
   - **Observations Table**: List of species and counts for this census
   - **Totals**: Total birds, total species
   - **CRUD Operations**: Add, edit, delete observations

**Observation Management**:
- **Add Observation**: Select species, enter count, add notes
- **Edit Observation**: Modify count or species
- **Delete Observation**: Remove from census record
- **Batch Entry**: Add multiple species at once

**Permissions**:
- **ADMIN**: Full CRUD access
- **FIELD_WORKER**: View only, must request changes via DataRequest

**Auto-calculation**:
- Census totals update automatically when observations change
- Month totals update when census records change
- Year totals update when months change

**URLs**:
- Year List: `/sites/<uuid>/years/`
- Year Detail: `/sites/<uuid>/years/<year>/`
- Month List: `/sites/<uuid>/years/<year>/months/`
- Month Detail: `/sites/<uuid>/years/<year>/months/<month>/`
- Census Detail: `/sites/<uuid>/years/<year>/months/<month>/census/<uuid>/`
- Observation: `/sites/<uuid>/years/<year>/months/<month>/census/<uuid>/observations/<uuid>/`

**Key Models**:
- `Site`: Monitoring locations
- `CensusYear`: Annual grouping
- `CensusMonth`: Monthly grouping
- `Census`: Individual survey records
- `CensusObservation`: Species count within census

---

#### **4.2.3 Data Import/Export**

**Import Functionality** (`census_import_export_hub`):

- **Import Template**: Download standardized Excel template
- **File Upload**: Upload filled template
- **Data Preview**: Review imported data before committing
- **Validation**: Check for duplicates, format errors, missing data
- **Import Approval**: Admin reviews and approves import
- **Field Worker Workflow**: Creates `DataRequest` instead of direct import
- **Smart Matching**: Automatically matches species names and site IDs

**Export Functionality** (`export_census_data`):

- **Export Formats**: Excel, CSV, JSON
- **Filter Options**: By site, date range, species
- **Data Selection**: Export specific columns
- **Report Generation**: Combined with analytics data

**URLs**:
- Hub: `/sites/data/`
- Template: `/sites/data/template/`
- Import: `/sites/data/import/`
- Export: `/sites/data/export/`

---

### **4.3 Image Processing** (`apps/image_processing`)

**Purpose**: AI-powered bird identification workflow with 4-stage pipeline

**Target Species**: Limited to 6 egret/heron species (Chinese Egret, Great Egret, Intermediate Egret, Little Egret, Cattle Egret, Pacific Reef Heron)

**Workflow**: **CAPTURE → CLARIFY → ORGANIZE → REFLECT → ENGAGE**

#### **4.3.1 Stage 1: CAPTURE (Upload View)**

**Purpose**: Upload bird images for processing

**Features**:
- **File Upload**: Single or multiple images
- **Folder Upload**: Batch upload entire folders
- **File Types**: JPG, JPEG, PNG
- **File Size Limit**: Configurable (default 50MB)
- **Upload Progress**: Real-time progress bar
- **Site Hint**: Optional field to suggest target site
- **Title**: Optional image title for identification

**Implementation**:
- Creates `ImageUpload` records with status `CAPTURED`
- Stores file in `media/ai_processed/` directory
- Records metadata: filename, size, uploader, timestamp

**URL**: `/image-processing/upload/`

---

#### **4.3.2 Stage 2: CLARIFY (Process View)**

**Purpose**: Process uploaded images with AI detection

**Features**:
- **Image Gallery**: Display thumbnails of all `CAPTURED` images
- **Process Button**: Individual or batch processing
- **Processing Progress**: Real-time status updates
- **AI Integration**: Calls `bird_detection_service`
- **Model Used**: YOLO-based model (egret_500_model or similar)

**Processing Flow**:
1. User selects image(s) to process
2. System calls `start_processing(request, image_id)`
3. Service loads YOLO model
4. Model detects birds with bounding boxes
5. Extracts species predictions and confidence scores
6. Creates `ProcessingResult` record
7. Links result to original `ImageUpload`
8. Updates status to `CLARIFIED`

**AI Results**:
- **Detected Species**: Species name(s)
- **Confidence Score**: 0-1 scale
- **Bounding Boxes**: Coordinates of detections
- **Total Detections**: Number of birds detected
- **All Detections**: List of individual bird detections with confidence

**Implementation**:
- `bird_detection_service.py`: Core AI processing logic
- Uses Ultralytics YOLO models
- GPU acceleration if available
- Processing time: ~30 seconds per image

**URL**: `/image-processing/process/`

---

#### **4.3.3 Stage 3: ORGANIZE (List View)**

**Purpose**: Organize and filter images by workflow stage

**Features**:
- **Stage Filters**: Captured, Clarified, Organized, Reflected, Engaged
- **Image List**: Paginated list with thumbnails
- **Metadata Display**: Title, uploader, date, status
- **Quick Actions**: View, process, delete
- **Bulk Operations**: Select multiple for batch processing

**Implementation**:
- `ImageListView`: Django ListView with filtering
- Queryset filtering by `upload_status`
- Pagination: 20 images per page

**URL**: `/image-processing/list/`

---

#### **4.3.4 Stage 4: REFLECT (Review View)**

**Purpose**: Review AI results and make decisions

**Features**:
- **Result Dashboard**: Cards showing all pending reviews
- **Bounding Box Visualization**: Draws boxes on image showing detections
- **Toggle View**: Switch between bounding box and original image
- **Result Details**:
  - Detected species and count
  - Confidence score (color-coded)
  - Model used, processing date
- **Action Buttons**:
  - **Approve**: Accept AI detection as correct
  - **Reject**: Mark detection as incorrect
  - **Override**: Manually correct species identification
  - **Review Later**: Defer decision
- **Filters**: By status (approved, rejected, override, pending)
- **Pagination**: 6 results per page (2 rows of 3 cards)

**Implementation**:
- Updates `ProcessingResult.review_decision` field
- Stores reviewer, review timestamp
- Updates `ImageUpload.status` based on decision

**URL**: `/image-processing/review/`

---

#### **4.3.5 Stage 5: ENGAGE (Allocate View)**

**Purpose**: Allocate approved results to census data

**Features**:
- **Approved Results Display**: Shows only approved detections
- **Allocation Interface**:
  - Left side: Approved results list
  - Right side: Site/Year/Month selection
- **Navigation**:
  - Select Site → Site details appear
  - Select Year → Years with data shown
  - Select Month → Months listed
  - Allocate → Creates census observation
- **Drag & Drop**: Drag result to month to allocate
- **Manual Allocation**: Use form to allocate
- **Skip Option**: Skip allocation if not needed

**Allocation Process**:
1. User selects approved result
2. Chooses target Site
3. Selects Year and Month
4. Clicks "Allocate"
5. System creates `CensusObservation` record:
   - Links to selected `Species`
   - Records count from AI detection
   - Associates with selected `CensusMonth`
   - Timestamps allocation

**Auto-calculation**:
- Census totals update automatically
- Month totals recalculate
- Year totals refresh

**Implementation**:
- Creates `CensusObservation` via `apps/locations` models
- Links `ProcessingResult` to `CensusObservation` for audit trail
- Updates census aggregation automatically

**URL**: `/image-processing/allocate/`

---

#### **4.3.6 Image Processing Models**

**Key Models**:
- `ImageUpload`: Uploaded image metadata
- `ProcessingResult`: AI detection results
- `ProcessingBatch`: Batch processing grouping
- `ReviewDecision`: Enum for approval status

**Workflow Status Tracking**:
- `ImageUpload.status`: CAPTURED → CLARIFIED → ORGANIZED → ENGAGED
- `ProcessingResult.review_decision`: PENDING → APPROVED/REJECTED/OVERRIDDEN

**URLs**:
- Dashboard: `/image-processing/`
- Upload: `/image-processing/upload/`
- Process: `/image-processing/process/`
- Review: `/image-processing/review/`
- Allocate: `/image-processing/allocate/`
- List: `/image-processing/list/`

---

### **4.4 Analytics & Reporting** (`apps/analytics_new`)

**Purpose**: Visualize data trends and generate reports

**Key Features**:

#### **4.4.1 Analytics Dashboard** (`dashboard_view`)

**Summary Cards**:
- **Total Birds Recorded**: Aggregate from all observations
- **Active Sites**: Count of active monitoring sites
- **Species Observed**: Unique species count
- **Recent Surveys**: Census records from last 60 days

**Charts**:
- **Species Distribution Bar Chart**: All species with counts
- **Species Distribution Pie Chart**: Proportional representation
- **Species Legend**: Interactive color-coded list
- **Hover Tooltips**: Show species details on hover

**Tables**:
- **Species Distribution Table**: Detailed breakdown by species
  - Common name, scientific name
  - IUCN status (badge display)
  - Total count
- **Recent Surveys Table**: Latest census records
  - Site, date, observer, total birds

**Mobile Optimization**:
- Responsive card layouts
- Touch-friendly interactions
- Horizontal scrolling for wide tables

**URL**: `/analytics/`

---

#### **4.4.2 Species Analytics** (`species_analytics_view`)

**Purpose**: Deep dive into species-specific data

**Features**:
- **Species Selection**: Choose one or multiple species
- **Trend Analysis**: Population changes over time
- **Site Distribution**: Where each species is most common
- **Comparison Charts**: Compare multiple species
- **Time Series**: Line charts showing population trends
- **Export**: Download species-specific data

**URL**: `/analytics/species/`

---

#### **4.4.3 Site Analytics** (`site_analytics_view`)

**Purpose**: Analyze data by monitoring location

**Features**:
- **Site Selection**: Filter by specific site(s)
- **Site Performance**: Total birds, species diversity
- **Top Sites**: Ranked by activity level
- **Site Comparison**: Compare multiple sites side-by-side
- **Geographic View**: Map visualization of site data
- **Temporal Analysis**: How site data changes over time

**URL**: `/analytics/sites/`

---

#### **4.4.4 Census Records** (`census_records_view`)

**Purpose**: View and verify all census observations

**Features**:
- **Record List**: All census records with metadata
- **Filtering**: By site, date range, species, observer
- **Verification**: Mark records as verified
- **Data Quality**: Flag records for review
- **Export**: Download census records

**URL**: `/analytics/census/`

---

#### **4.4.5 Annual Trends Report** (`annual_trends_report_view`)

**Purpose**: Generate year-over-year trend analysis

**Features**:
- **Time Period Selection**: Choose year range
- **Trend Charts**: Population changes by year
- **Comparative Analysis**: Compare different years
- **Seasonal Patterns**: Month-by-month breakdowns
- **PDF Generation**: Generate downloadable report

**URL**: `/analytics/annual-trends/`

---

#### **4.4.6 Report Generator** (`report_generator_view`)

**Purpose**: Create comprehensive reports

**Features**:
- **Report Type Selection**: Choose report template
- **Parameter Configuration**:
  - Date range
  - Site selection
  - Species selection
  - Personnel included
- **Report Sections**:
  - Executive summary
  - Species statistics
  - Site summaries
  - Census data
  - Personnel activity
- **Export Formats**: PDF, Excel, Word
- **Print Preview**: Preview before downloading
- **Scheduled Reports**: Set up automatic report generation

**Implementation**:
- Uses ReportLab for PDF generation
- Uses openpyxl for Excel generation
- Template-based report structure

**URL**: `/analytics/reports/`

---

### **4.5 Weather Forecasting** (`apps/weather`)

**Purpose**: Optimize field work scheduling based on weather conditions

**Key Features**:

#### **4.5.1 Weather Dashboard** (`dashboard`)

**Purpose**: Overview of weather forecasts and field work recommendations

**Features**:
- **Active Sites**: List of sites with recent forecast data
- **Recent Forecasts**: Upcoming weather predictions (paginated)
- **Historical Forecasts**: Past forecast records
- **Active Alerts**: Weather warnings and advisories
  - Grouped by day
  - Severity indicators (CRITICAL, HIGH, MEDIUM, LOW)
  - Affected sites
  - Alert types
- **Upcoming Schedules**: Field work schedules for next 5 days
- **Weather APIs**: Configuration for multiple data sources

**Data Sources**:
- External weather APIs (OpenWeatherMap, etc.)
- Local weather stations
- Tide data

**URL**: `/weather/`

---

#### **4.5.2 Best Days for Field Work** (`optimize_field_work`)

**Purpose**: Calculate optimal days for conducting field surveys

**Algorithm Factors**:
- **Weather Conditions**: Rain, wind speed, visibility
- **Tide Levels**: Optimal tide for coastal sites
- **Temperature**: Comfortable working conditions
- **Precipitation Risk**: Low probability of rain
- **Sunlight**: Day length considerations

**Output**:
- **Scored Days**: Ranked list of upcoming days
- **Score Breakdown**: Factors contributing to each score
- **Recommendations**: Top 3-5 best days highlighted
- **Visual Calendar**: Color-coded calendar view

**URL**: `/weather/optimize/`

---

#### **4.5.3 Field Work Schedule Management**

**Features**:
- **Create Schedule**: Plan field work sessions
- **View Schedules**: Upcoming and past schedules
- **Weather Integration**: Link schedules to forecasts
- **Team Assignment**: Assign personnel to schedules
- **Notifications**: Alert team members of schedule

**Models**:
- `FieldWorkSchedule`: Planned field sessions
- `WeatherForecast`: Forecast data per site
- `WeatherAlert`: Weather warnings

**URLs**:
- Schedule: `/weather/schedule/`
- Create: `/weather/schedule/create/`

---

### **4.6 Data Request System** (`apps/users` - `DataRequest` model)

**Purpose**: Allow Field Workers to request data modifications

**Key Features**:

#### **4.6.1 Request Types**
- **Species Add/Update**: Request new species or modify existing
- **Site Add/Update**: Request new site or modify existing
- **Census Add/Update**: Request new census data or modifications
- **Data Import**: Request approval for bulk data import
- **Report Request**: Request specific report generation

#### **4.6.2 Request Workflow**
1. **Field Worker**: Creates request via form
2. **Admin**: Reviews request in dashboard
3. **Admin Decision**: Approve or reject
4. **Action**: System automatically applies approved changes
5. **Notification**: Worker receives decision notification

#### **4.6.3 Request Status**
- **PENDING**: Awaiting admin review
- **APPROVED**: Approved, changes applied
- **REJECTED**: Rejected with admin notes
- **CANCELLED**: Cancelled by requestor

**Implementation**:
- `DataRequest` model stores request details
- `UserActivity` logs all request actions
- Email notifications (if configured)

**URLs**:
- Create: `/requests/create/`
- List: `/requests/`
- Detail: `/requests/<uuid>/`
- Approve: `/requests/<uuid>/approve/`

---

## **5. Cross-Module Integration**

### **5.1 Data Flow Between Modules**

```
Species (Fauna) ←→ Census Observations (Locations)
     ↓                           ↓
   Analytics ←→ Image Processing Results
     ↓                           ↓
Site Management ←→ Weather Forecasting
```

### **5.2 Key Integration Points**

#### **5.2.1 Species → Census**
- `CensusObservation.species` → `Species` (Foreign Key)
- All observation counts reference species master data
- Species changes update all related observations

#### **5.2.2 Image Processing → Census**
- Allocate approved results creates `CensusObservation`
- Links AI detection to actual census record
- Maintains audit trail from upload to census

#### **5.2.3 Census → Analytics**
- Analytics queries `CensusObservation` for visualization
- Aggregates counts by species, site, date
- Generates trend analysis from historical census data

#### **5.2.4 Sites → Weather**
- Weather forecasts linked to GPS coordinates of sites
- Site-specific weather data for field work planning

---

## **6. Data Flow & Workflows**

### **6.1 Image Processing → Census Workflow**

```
Upload Image
     ↓
AI Processing (YOLO)
     ↓
Review Results
     ↓
Approve Detection
     ↓
Allocate to Site/Year/Month
     ↓
Create CensusObservation
     ↓
Update Census Totals
```

### **6.2 Species Observation Workflow**

```
Add Census Record
     ↓
Add Observations (Species + Count)
     ↓
Update Census Totals
     ↓
Update Month Totals
     ↓
Update Year Totals
```

### **6.3 Field Worker Request Workflow**

```
Field Worker Action (No Permission)
     ↓
Create DataRequest
     ↓
Admin Reviews
     ↓
Admin Approves/Rejects
     ↓
If Approved: System Applies Changes
     ↓
Notify Field Worker
```

---

## **7. Technical Implementation Details**

### **7.1 Models & Relationships**

**Core Models**:
- `User`: Authentication and user data
- `Species`: Master species catalog
- `Site`: Monitoring locations
- `CensusObservation`: Individual species counts
- `ImageUpload`: Uploaded images
- `ProcessingResult`: AI detection results

**Key Relationships**:
- User → Activities (one-to-many)
- Site → CensusYear → CensusMonth → Census → Observations
- Species ← CensusObservation (many-to-one)
- ImageUpload → ProcessingResult (one-to-one)
- ProcessingResult → CensusObservation (one-to-many)

### **7.2 Authentication & Authorization**

**Implementation**:
- Django's built-in session authentication
- Role-based access control (RBAC)
- Permission decorators on views
- Middleware for role-based redirects

**Security Features**:
- Password hashing (PBKDF2)
- CSRF protection
- XSS protection
- SQL injection prevention (ORM)
- Audit logging

### **7.3 AI Processing Pipeline**

**Components**:
- YOLO model (Ultralytics)
- Image preprocessing
- Inference engine
- Post-processing (NMS, confidence filtering)
- Result storage

**Performance**:
- Processing time: ~30 seconds per image
- Batch processing supported
- GPU acceleration if available

### **7.4 Database Schema**

**Design**:
- Normalized structure
- Foreign key constraints
- Indexes on frequently queried fields
- Soft deletes (is_archived flags)

**Tables**:
- `users_user`: User accounts
- `fauna_species`: Species catalog
- `locations_site`: Monitoring sites
- `locations_censusobservation`: Census data
- `image_processing_imageupload`: Uploaded images
- `image_processing_processingresult`: AI results
- `admin_system_adminactivity`: Admin logs

### **7.5 Frontend Implementation**

**Technology**:
- Django Templates (server-side rendering)
- Bootstrap for styling
- Chart.js / Plotly for visualization
- JavaScript for interactivity

**Components**:
- Navigation menu
- Dashboard cards
- Data tables
- Forms and modals
- Charts and graphs

---

## **Conclusion**

The AVICAST system is a comprehensive biodiversity CRM platform that successfully transforms traditional wildlife monitoring into a modern, efficient, and secure digital ecosystem. The system's dual-portal architecture (Admin System for configuration, Main Application for operations) provides clear separation of concerns while maintaining tight integration across modules.

**Key Strengths**:
- **AI-Enhanced**: Automated bird detection reduces manual workload
- **Hierarchical Data**: Structured site → year → month → census organization
- **Role-Based Security**: Granular permission control
- **Analytics-Driven**: Real-time visualization and reporting
- **Local Deployment**: Complete data privacy and control

**Next Steps for MVP**:
1. Finalize Vue.js frontend integration
2. Implement remaining API endpoints
3. Complete mobile app integration
4. Add advanced analytics features
5. Performance optimization and testing











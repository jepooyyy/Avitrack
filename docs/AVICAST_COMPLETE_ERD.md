# AVICAST Complete Entity Relationship Diagram (ERD)

## Overview
This document provides a comprehensive Entity Relationship Diagram (ERD) for the AVICAST wildlife monitoring platform, organized by feature modules.

---

## SUPER ADMIN FEATURES

### 1. SYSTEM ADMINISTRATION

**Purpose**: Core system administration and configuration management

**Models**:
- `SystemConfiguration` - System-wide configuration settings
- `AdminNotification` - System notifications for administrators

**Key Relationships**:
```
SystemConfiguration
├── created_by → User (FK)
└── updated_by → User (FK)

AdminNotification
└── target_users → User (M2M)
```

**Functionalities**:
- Store system-wide configuration (key-value pairs)
- Manage configuration data types (STRING, INTEGER, BOOLEAN, JSON, FLOAT)
- Create and manage admin notifications
- Target notifications to specific users or roles
- Set notification priorities and expiration dates

---

### 2. USER MANAGEMENT

**Purpose**: Manage user accounts, authentication, and account lifecycle

**Models**:
- `User` (extends AbstractUser) - Core user model
- `PasswordResetRequest` - Password reset workflow

**Key Relationships**:
```
User
├── archived_by → User (FK, self-reference)
├── activities → UserActivity (reverse FK)
├── admin_activities → AdminActivity (reverse FK)
├── uploaded_images → ImageUpload (reverse FK)
├── reviewed_images → ProcessingResult (reverse FK)
├── allocated_results → ProcessingResult (reverse FK)
├── created_configurations → SystemConfiguration (reverse FK)
├── updated_configurations → SystemConfiguration (reverse FK)
├── created_permission_overrides → UserPermission (reverse FK)
├── permission_override → UserPermission (OneToOne)
├── requests_made → DataRequest (reverse FK)
├── requests_approved → DataRequest (reverse FK)
├── approved_password_resets → PasswordResetRequest (reverse FK)
├── password_reset_requests → PasswordResetRequest (reverse FK)
└── archived_sites → Site (reverse FK)

PasswordResetRequest
├── user → User (FK)
├── approved_by → User (FK)
└── reset_token (unique)
```

**Functionalities**:
- User authentication with employee_id (format: YY-MMDD-NNN)
- Role-based access (SUPERADMIN, ADMIN, FIELD_WORKER)
- Account status management (ACTIVE, DISABLED, ARCHIVED)
- Password management and reset workflow
- Account archiving with audit trail
- Activity tracking (login count, last activity)
- Password change tracking and requirements

---

### 3. ROLES & ASSIGNMENTS

**Purpose**: Dynamic permission management for roles and individual users

**Models**:
- `RolePermission` - Role-based permissions
- `UserPermission` - User-specific permission overrides

**Key Relationships**:
```
RolePermission
└── role (choices: SUPERADMIN, ADMIN, FIELD_WORKER)

UserPermission
├── user → User (OneToOne)
└── created_by → User (FK)
```

**Functionalities**:
- Define permissions per role (8 permission types)
- Override permissions for individual users
- Permission inheritance (role → user override)
- Default permission sets per role
- Permission enforcement via decorators

**Permission Types**:
- `can_generate_reports`
- `can_modify_species`
- `can_add_sites`
- `can_add_birds`
- `can_process_images`
- `can_access_weather`
- `can_access_analytics`
- `can_manage_users`

---

### 4. SYSTEM MONITORING

**Purpose**: Monitor system health, database statistics, and system activities

**Models**:
- `AdminActivity` - Admin action tracking
- `SystemConfiguration` - System settings (shared with System Administration)

**Key Relationships**:
```
AdminActivity
├── user → User (FK)
└── metadata (JSON field)
```

**Functionalities**:
- Track all admin activities (CREATE, UPDATE, DELETE, VIEW, EXPORT, BULK_ACTION, LOGIN, LOGOUT)
- Monitor database table statistics
- Track system errors and warnings
- View recent activities and error logs
- Store activity metadata (IP address, user agent, timestamps)

---

### 5. SYSTEM LOGS

**Purpose**: Comprehensive audit logging and activity tracking

**Models**:
- `UserActivity` - User activity logging
- `AdminActivity` - Admin activity logging (shared with System Monitoring)

**Key Relationships**:
```
UserActivity
├── user → User (FK)
└── metadata (JSON field)
```

**Functionalities**:
- Log all user activities (authentication, data modifications, system access)
- Track activity severity (LOW, MEDIUM, HIGH, CRITICAL, INFO, WARNING, ERROR)
- Store IP addresses and user agents
- Activity type categorization (30+ activity types)
- Indexed for performance (user, activity_type, timestamp, severity)
- Export and filtering capabilities

**Activity Types Include**:
- Authentication: LOGIN, LOGOUT, PASSWORD_CHANGE
- User Management: USER_CREATED, USER_UPDATED, USER_ARCHIVED, USER_DISABLED
- Species Management: SPECIES_ADDED, SPECIES_UPDATED, SPECIES_ARCHIVED
- Site Management: SITE_ADDED, SITE_UPDATED
- Census: CENSUS_ADDED, CENSUS_UPDATED
- Image Processing: IMAGE_PROCESSED
- Reporting: REPORT_GENERATED, DATA_IMPORTED, DATA_EXPORTED
- System: ADMIN_ACTION, USER_ACTION, CLIENT_ERROR, SYSTEM_ERROR, API_ACCESS, PAGE_VIEW

---

### 6. BACKUP MANAGEMENT

**Purpose**: System backup and restore operations

**Models**:
- No dedicated models (file-based system with management commands)

**Functionalities**:
- Create full backups (database + media files)
- Create partial backups (database only)
- Backup compression (ZIP format)
- Backup naming convention: `avicast_YYYYMMDD_HHMMSS.zip`
- Backup download and deletion
- Restore operations (full or partial)
- Backup validation and integrity checks
- Storage location management
- Backup history tracking

**Backup Contents**:
- Database dump (.sqlite3 or .sql)
- Media files (.zip)
- Metadata and timestamps

---

## MAIN SYSTEM FEATURES

### 1. SPECIES MANAGEMENT

**Purpose**: Manage bird species data and classifications

**Models**:
- `Species` - Bird species information
- `DataRequest` - Field worker requests for species modifications

**Key Relationships**:
```
Species
├── family → BirdFamily (FK, nullable)
├── census_observations → CensusObservation (reverse FK)
├── analytics → SpeciesAnalytics (OneToOne, reverse)
└── image (ImageField)

DataRequest
├── requested_by → User (FK)
├── approved_by → User (FK, nullable)
└── related_species → Species (FK, nullable)
```

**Functionalities**:
- Create, read, update, delete species
- Species archiving (soft delete)
- IUCN conservation status tracking
- Species image management
- Scientific and common name management
- Automatic text field updates when species name changes
- Field worker request workflow for species modifications
- Species search and filtering
- Species detail views with census statistics

**Species Fields**:
- `name` (common name, unique)
- `scientific_name` (unique)
- `family` (FK to BirdFamily)
- `iucn_status` (LC, NT, VU, EN, CR, EW, EX)
- `description` (text)
- `image` (ImageField)
- `is_archived` (boolean)

---

### 2. FAMILY MANAGEMENT

**Purpose**: Organize species into taxonomic bird families

**Models**:
- `BirdFamily` - Bird family classification

**Key Relationships**:
```
BirdFamily
└── species → Species (reverse FK)
```

**Functionalities**:
- Create, read, update, delete bird families
- Family categorization (Water Birds, Land Birds, Raptors, Small Birds, Songbirds, Scientific Families, Other)
- Family display names and internal names
- Scientific family name support
- Family descriptions
- Active/inactive family status
- View all species in a family
- Family-based species filtering
- Species count per family

**Family Fields**:
- `name` (internal name, unique)
- `display_name` (user-friendly name)
- `category` (FamilyCategory choice)
- `description` (text)
- `scientific_name` (optional)
- `is_active` (boolean)

**Family Categories**:
- WATER_BIRDS
- LAND_BIRDS
- RAPTORS
- SMALL_BIRDS
- SONGBIRDS
- SCIENTIFIC
- OTHER

---

### 3. SITE MANAGEMENT

**Purpose**: Manage observation sites and census data hierarchy

**Models**:
- `Site` - Observation locations
- `CensusYear` - Year-based grouping
- `CensusMonth` - Month-based grouping
- `Census` - Individual census records
- `CensusObservation` - Species observations within census
- `AllocationHistory` - Image processing allocation tracking

**Key Relationships**:
```
Site
├── created_by → User (FK, nullable)
├── archived_by → User (FK, nullable)
├── census_years → CensusYear (reverse FK)
├── weather_forecasts → WeatherForecast (reverse FK)
├── field_work_schedules → FieldWorkSchedule (reverse FK)
├── weather_alerts → WeatherAlert (M2M)
├── allocated_results → ProcessingResult (reverse FK)
└── allocation_history → AllocationHistory (reverse FK)

CensusYear
├── site → Site (FK)
├── archived_by → User (FK, nullable)
└── census_months → CensusMonth (reverse FK)

CensusMonth
├── year → CensusYear (FK)
├── archived_by → User (FK, nullable)
└── census_records → Census (reverse FK)

Census
├── month → CensusMonth (FK)
├── lead_observer → User (FK, nullable)
├── field_team → User (M2M)
└── observations → CensusObservation (reverse FK)

CensusObservation
├── census → Census (FK)
└── species → Species (FK, nullable)

AllocationHistory
├── processing_result → ProcessingResult (FK)
├── census → Census (FK)
├── allocated_by → User (FK, nullable)
└── site → Site (FK)
```

**Functionalities**:
- Site CRUD operations with coordinates
- Site types (wetland, forest, grassland, urban, coastal, mountain, other)
- Site status management (active, inactive, monitoring, restricted)
- Hierarchical census organization: Site → Year → Month → Census
- Census record management with dates
- Field team assignment (lead observer + team members)
- Weather conditions tracking per census
- Species observation entry and management
- Automatic summary calculations (totals, counts)
- Archive/restore functionality
- Image processing result allocation to census
- Allocation history tracking

**Site Fields**:
- `name`
- `site_type`
- `coordinates` (lat, lon)
- `description`
- `image` (ImageField)
- `status`
- `is_archived`

**Census Hierarchy**:
```
Site
  └── CensusYear (year)
      └── CensusMonth (month: 1-12)
          └── Census (census_date)
              └── CensusObservation (species, count)
```

**Summary Fields** (auto-calculated):
- `CensusYear`: total_census_count, total_birds_recorded, total_species_recorded
- `CensusMonth`: total_census_count, total_birds_recorded, total_species_recorded
- `Census`: total_birds, total_species

---

### 4. ANALYTICS

**Purpose**: Data analysis, reporting, and population trend analysis

**Models**:
- `SpeciesAnalytics` - Computed species analytics
- `PopulationTrend` - Population trend analysis
- `ReportConfiguration` - Report generation configuration
- `GeneratedReport` - Generated report records

**Key Relationships**:
```
SpeciesAnalytics
├── species → Species (OneToOne)
└── population_trends → PopulationTrend (reverse FK)

PopulationTrend
├── species_analytics → SpeciesAnalytics (FK)
└── analyzed_by → User (FK, nullable)

ReportConfiguration
└── created_by → User (FK, nullable)

GeneratedReport
├── configuration → ReportConfiguration (FK)
└── generated_by → User (FK, nullable)
```

**Functionalities**:
- Compute species population statistics
- Track total counts across all sites
- Calculate sites with presence
- Geographic distribution analysis
- Population trend calculation (INCREASING, DECREASING, STABLE, FLUCTUATING)
- Trend strength analysis (STRONG, MODERATE, WEAK)
- Confidence level calculation
- Statistical analysis (standard deviation, coefficient of variation)
- Report generation (HTML, PDF, EXCEL)
- Scheduled report generation
- Report configuration management
- Historical trend analysis over time periods

**SpeciesAnalytics Fields**:
- `total_count` (computed)
- `sites_with_presence` (computed)
- `last_observation_date`
- `primary_habitats` (JSON)
- `site_distribution` (JSON)
- `population_trend` (STABLE, INCREASING, DECREASING, etc.)
- `trend_confidence` (0.0-1.0)

**PopulationTrend Fields**:
- `period_start`, `period_end`
- `average_count`, `peak_count`, `minimum_count`
- `trend_direction`, `trend_strength`
- `confidence_level`
- `standard_deviation`, `coefficient_variation`
- `sample_size`
- `correlated_factors` (JSON)
- `seasonal_pattern`

**Report Types**:
- SPECIES_SUMMARY
- SITE_COMPARISON
- POPULATION_TRENDS
- CONSERVATION_STATUS
- MONTHLY_SUMMARY
- ANNUAL_REVIEW

---

### 5. IMAGE PROCESSING

**Purpose**: AI-powered bird detection and species identification workflow

**Models**:
- `ImageUpload` - Image capture and upload
- `ProcessingResult` - AI processing results and human review
- `ProcessingBatch` - Batch processing management

**Key Relationships**:
```
ImageUpload
├── uploaded_by → User (FK)
└── processing_result → ProcessingResult (OneToOne, reverse)

ProcessingResult
├── image_upload → ImageUpload (OneToOne)
├── reviewed_by → User (FK, nullable)
├── allocated_by → User (FK, nullable)
├── allocated_to_site → Site (FK, nullable)
├── allocated_to_census → Census (FK, nullable)
└── allocation_history → AllocationHistory (reverse FK)

ProcessingBatch
├── images → ImageUpload (M2M)
└── created_by → User (FK)
```

**Functionalities**:
- Image upload with metadata (title, file size, original filename)
- GTD-based workflow: CAPTURED → CLARIFIED → ORGANIZED → REFLECTED → ENGAGED
- AI species detection (6 egret species focus)
- Multi-species detection support
- Confidence scoring (0.0-1.0)
- Bounding box coordinates
- Human review workflow (APPROVED, REJECTED, OVERRIDDEN)
- Manual override capability
- Batch processing
- Allocation to census records
- Processing device tracking (CPU/GPU)
- Inference time measurement
- AI model version tracking

**Workflow Stages**:
1. **CAPTURED**: Image uploaded, waiting for processing
2. **CLARIFIED**: AI processing completed, results ready
3. **ORGANIZED**: Results categorized, ready for review
4. **REFLECTED**: Human review completed, decision made
5. **ENGAGED**: Results allocated to census data

**Egret Species** (6 focus species):
- Chinese_Egret
- Great_Egret
- Intermediate_Egret
- Little_Egret
- Western_Cattle_Egret
- Pacific_Reef_Heron

**ProcessingResult Fields**:
- `detected_species` (primary detection)
- `confidence_score` (0.0-1.0)
- `bounding_box` (JSON)
- `total_detections` (count)
- `all_detections` (JSON - all detections)
- `ai_model_used`
- `processing_device`
- `inference_time`
- `review_decision` (PENDING, APPROVED, REJECTED, OVERRIDDEN)
- `is_overridden` (boolean)
- `overridden_species`, `overridden_count`
- `allocated_to_site`, `allocated_to_census`

---

### 6. WEATHER FORECASTING

**Purpose**: Weather data integration and field work optimization

**Models**:
- `WeatherForecast` - Weather forecast data
- `FieldWorkSchedule` - Field work scheduling
- `WeatherAlert` - Weather alerts and warnings

**Key Relationships**:
```
WeatherForecast
└── site → Site (FK, nullable)

FieldWorkSchedule
├── site → Site (FK, nullable)
├── assigned_personnel → User (M2M)
├── supervisor → User (FK, nullable)
└── created_by → User (FK)

WeatherAlert
└── sites → Site (M2M)
```

**Functionalities**:
- Weather forecast storage per site
- Multiple API support (OpenWeather, WeatherAPI, AccuWeather, Meteo)
- Weather condition classification (CLEAR, CLOUDY, RAINY, STORMY, WINDY, FOGGY)
- Tide information for coastal sites
- Field work suitability scoring (0-100)
- Field work recommendations (EXCELLENT, GOOD, MODERATE, POOR, NOT_RECOMMENDED)
- Field work scheduling and optimization
- Weather alert management
- Alert severity levels (LOW, MEDIUM, HIGH, CRITICAL)
- Alert types (WEATHER, TIDE, WIND, VISIBILITY, GENERAL)
- Personnel assignment to field work
- Field work status tracking (PLANNED, CONFIRMED, IN_PROGRESS, COMPLETED, CANCELLED, POSTPONED)

**WeatherForecast Fields**:
- `temperature`, `humidity`, `wind_speed`, `wind_direction`
- `precipitation`, `precipitation_probability`
- `pressure`, `weather_code`, `cloud_cover`
- `weather_condition`
- `visibility`
- `tide_condition`, `tide_height` (coastal sites)
- `api_source`
- `api_response_data` (JSON)

**FieldWorkSchedule Fields**:
- `title`, `description`
- `planned_date`, `planned_start_time`, `planned_end_time`
- `actual_start_time`, `actual_end_time`
- `status`
- `weather_score` (0-100)
- `weather_recommendation`
- `planning_notes`, `execution_notes`, `results_summary`

**WeatherAlert Fields**:
- `title`, `description`
- `alert_type`, `severity`
- `valid_from`, `valid_until`
- `source`, `external_id`
- `metadata` (JSON)

---

## COMPLETE ERD DIAGRAM WITH ALL FIELDS

```
┌─────────────────────────────────────────────────────────────────────────────────────────────┐
│                              AVICAST SYSTEM ERD - DETAILED                                   │
└─────────────────────────────────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────────────────────────────────┐
│                              SUPER ADMIN FEATURES                                            │
└─────────────────────────────────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────────────────────────────────┐
│ USER (extends AbstractUser)                                                                  │
├─────────────────────────────────────────────────────────────────────────────────────────────┤
│ PK: id (AutoField)                                                                           │
│     employee_id (CharField, max=50, UNIQUE) [Format: YY-MMDD-NNN]                            │
│     username (CharField, max=150, nullable)                                                  │
│     first_name (CharField, max=150)                                                         │
│     last_name (CharField, max=150)                                                          │
│     email (EmailField, nullable)                                                            │
│     role (CharField, max=50) [SUPERADMIN|ADMIN|FIELD_WORKER]                                │
│     account_status (CharField, max=20) [ACTIVE|DISABLED|ARCHIVED]                           │
│     password_changed (BooleanField, default=False)                                           │
│     password_changed_date (DateTimeField, nullable)                                          │
│     password_change_required (BooleanField, default=False)                                   │
│     is_archived (BooleanField, default=False)                                                │
│     archived_date (DateTimeField, nullable)                                                 │
│     archived_by (FK → User, SET_NULL, nullable, self-reference)                             │
│     last_activity (DateTimeField, nullable)                                                  │
│     login_count (IntegerField, default=0)                                                    │
│     is_staff (BooleanField, from AbstractUser)                                               │
│     is_superuser (BooleanField, from AbstractUser)                                           │
│     is_active (BooleanField, from AbstractUser)                                              │
│     date_joined (DateTimeField, from AbstractUser)                                           │
│     last_login (DateTimeField, nullable, from AbstractUser)                                   │
└─────────────────────────────────────────────────────────────────────────────────────────────┘
                                    │
        ┌───────────────────────────┼───────────────────────────┐
        │                           │                           │
        ▼                           ▼                           ▼
┌──────────────────────┐  ┌──────────────────────┐  ┌──────────────────────┐
│ RolePermission       │  │ UserPermission       │  │ UserActivity         │
├──────────────────────┤  ├──────────────────────┤  ├──────────────────────┤
│ PK: id (AutoField)   │  │ PK: id (AutoField)    │  │ PK: id (AutoField)   │
│     role (CharField, │  │     user (OneToOne → │  │     user (FK → User)  │
│           max=50,     │  │           User)      │  │     activity_type     │
│           UNIQUE)     │  │     can_generate_    │  │           (CharField)│
│     can_generate_    │  │           reports     │  │     description      │
│           reports     │  │           (Boolean)  │  │           (TextField)│
│           (Boolean)   │  │     can_modify_      │  │     ip_address        │
│     can_modify_      │  │           species     │  │           (IPAddress)│
│           species     │  │           (Boolean)  │  │     user_agent        │
│           (Boolean)   │  │     can_add_sites    │  │           (TextField)│
│     can_add_sites    │  │           (Boolean)   │  │     severity          │
│           (Boolean)   │  │     can_add_birds    │  │           (CharField)│
│     can_add_birds    │  │           (Boolean)   │  │     metadata          │
│           (Boolean)   │  │     can_process_     │  │           (JSONField)│
│     can_process_     │  │           images      │  │     timestamp         │
│           images      │  │           (Boolean)   │  │           (DateTime)│
│           (Boolean)   │  │     can_access_      │  └──────────────────────┘
│     can_access_      │  │           weather     │
│           weather     │  │           (Boolean)   │
│           (Boolean)   │  │     can_access_      │
│     can_access_      │  │           analytics   │
│           analytics   │  │           (Boolean)   │
│           (Boolean)   │  │     can_manage_users │
│     can_manage_users │  │           (Boolean)   │
│           (Boolean)   │  │     created_by       │
│     created_at       │  │           (FK → User)│
│           (DateTime)  │  │     created_at       │
│     updated_at       │  │           (DateTime) │
│           (DateTime)  │  │     updated_at       │
└──────────────────────┘  └──────────────────────┘
                                    │
        ┌───────────────────────────┼───────────────────────────┐
        │                           │                           │
        ▼                           ▼                           ▼
┌──────────────────────┐  ┌──────────────────────┐  ┌──────────────────────┐
│ AdminActivity        │  │ SystemConfiguration  │  │ AdminNotification    │
├──────────────────────┤  ├──────────────────────┤  ├──────────────────────┤
│ PK: id (AutoField)   │  │ PK: id (AutoField)    │  │ PK: id (AutoField)   │
│     user (FK → User) │  │     key (CharField,   │  │     title            │
│     action_type      │  │           max=100,    │  │           (CharField)│
│           (CharField)│  │           UNIQUE)      │  │     message          │
│     model_name       │  │     value (TextField) │  │           (TextField)│
│           (CharField)│  │     description        │  │     notification_    │
│     object_id        │  │           (TextField) │  │           type       │
│           (CharField)│  │     data_type          │  │           (CharField)│
│     description      │  │           (CharField)  │  │     priority          │
│           (TextField)│  │     is_public         │  │           (CharField)│
│     ip_address       │  │           (Boolean)    │  │     is_read          │
│           (IPAddress)│  │     created_by        │  │           (Boolean)  │
│     user_agent       │  │           (FK → User) │  │     target_users      │
│           (TextField)│  │     updated_by        │  │           (M2M → User)│
│     metadata         │  │           (FK → User) │  │     target_roles      │
│           (JSONField)│  │     created_at        │  │           (JSONField) │
│     timestamp        │  │           (DateTime)  │  │     created_at        │
│           (DateTime) │  │     updated_at        │  │           (DateTime) │
└──────────────────────┘  └──────────────────────┘  │     expires_at        │
                                                      │           (DateTime) │
                                                      └──────────────────────┘
                                                              │
                                                              ▼
                                                      ┌──────────────────────┐
                                                      │ PasswordResetRequest │
                                                      ├──────────────────────┤
                                                      │ PK: id (UUIDField)   │
                                                      │     user (FK → User) │
                                                      │     request_type     │
                                                      │           (CharField)│
                                                      │     status           │
                                                      │           (CharField)│
                                                      │     requested_at     │
                                                      │           (DateTime) │
                                                      │     requested_by_ip  │
                                                      │           (CharField)│
                                                      │     reason           │
                                                      │           (TextField)│
                                                      │     approved_by       │
                                                      │           (FK → User) │
                                                      │     approved_at       │
                                                      │           (DateTime) │
                                                      │     reset_token       │
                                                      │           (CharField,│
                                                      │            UNIQUE)   │
                                                      │     reset_token_     │
                                                      │           expires    │
                                                      │           (DateTime) │
                                                      │     reset_completed_at│
                                                      │           (DateTime) │
                                                      │     verification_     │
                                                      │           questions   │
                                                      │           (JSONField) │
                                                      │     verification_     │
                                                      │           answers     │
                                                      │           (JSONField) │
                                                      └──────────────────────┘

┌─────────────────────────────────────────────────────────────────────────────────────────────┐
│                              MAIN SYSTEM FEATURES                                            │
└─────────────────────────────────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────────────────────────────────┐
│ SPECIES                                                                                      │
├─────────────────────────────────────────────────────────────────────────────────────────────┤
│ PK: id (UUIDField)                                                                           │
│     name (CharField, max=255, UNIQUE) [Common name]                                         │
│     scientific_name (CharField, max=255, UNIQUE)                                            │
│     family (FK → BirdFamily, SET_NULL, nullable)                                            │
│     iucn_status (CharField, max=2) [LC|NT|VU|EN|CR|EW|EX]                                  │
│     description (TextField, blank)                                                          │
│     image (ImageField, upload_to='species_images/')                                          │
│     optimized_image (ImageField, nullable) [from OptimizableImageMixin]                    │
│     thumbnail (ImageField, nullable) [from OptimizableImageMixin]                            │
│     ai_processed_image (ImageField, nullable) [from OptimizableImageMixin]                  │
│     optimization_status (CharField) [from OptimizableImageMixin]                            │
│     original_size (BigIntegerField, nullable) [from OptimizableImageMixin]                  │
│     optimized_size (BigIntegerField, nullable) [from OptimizableImageMixin]                  │
│     thumbnail_size (BigIntegerField, nullable) [from OptimizableImageMixin]                 │
│     is_archived (BooleanField, default=False)                                               │
└─────────────────────────────────────────────────────────────────────────────────────────────┘
        │                                    │
        │                                    │
        ▼                                    ▼
┌──────────────────────┐          ┌──────────────────────┐
│ BirdFamily           │          │ SpeciesAnalytics     │
├──────────────────────┤          ├──────────────────────┤
│ PK: id (UUIDField)   │          │ PK: id (AutoField)   │
│     name (CharField, │          │     species           │
│           max=100,   │          │           (OneToOne →│
│           UNIQUE)    │          │           Species)    │
│     display_name     │          │     total_count      │
│           (CharField)│          │           (PositiveInt)│
│     category         │          │     sites_with_      │
│           (CharField)│          │           presence    │
│     description      │          │           (PositiveInt)│
│           (TextField)│          │     last_observation_│
│     scientific_name  │          │           date        │
│           (CharField,│          │           (DateField) │
│            blank)    │          │     primary_habitats  │
│     is_active        │          │           (JSONField) │
│           (Boolean)  │          │     site_distribution │
│     created_at       │          │           (JSONField) │
│           (DateTime) │          │     population_trend  │
│     updated_at       │          │           (CharField) │
└──────────────────────┘          │     trend_confidence │
                                  │           (Decimal)   │
                                  │     last_updated      │
                                  │           (DateTime)  │
                                  │     created_at        │
                                  │           (DateTime)  │
                                  │     is_active         │
                                  │           (Boolean)   │
                                  └──────────────────────┘
                                          │
                                          ▼
                                  ┌──────────────────────┐
                                  │ PopulationTrend      │
                                  ├──────────────────────┤
                                  │ PK: id (AutoField)   │
                                  │     species_analytics│
                                  │           (FK →       │
                                  │           SpeciesAnalytics)│
                                  │     period_start      │
                                  │           (DateField) │
                                  │     period_end        │
                                  │           (DateField) │
                                  │     period_length_    │
                                  │           days        │
                                  │           (PositiveInt)│
                                  │     average_count     │
                                  │           (Decimal)   │
                                  │     peak_count        │
                                  │           (PositiveInt)│
                                  │     minimum_count     │
                                  │           (PositiveInt)│
                                  │     trend_direction   │
                                  │           (CharField) │
                                  │     trend_strength    │
                                  │           (CharField) │
                                  │     confidence_level  │
                                  │           (Decimal)   │
                                  │     standard_deviation│
                                  │           (Decimal)   │
                                  │     coefficient_      │
                                  │           variation   │
                                  │           (Decimal)   │
                                  │     sample_size       │
                                  │           (PositiveInt)│
                                  │     correlated_       │
                                  │           factors     │
                                  │           (JSONField) │
                                  │     seasonal_pattern  │
                                  │           (CharField) │
                                  │     analysis_date     │
                                  │           (DateTime)  │
                                  │     analyzed_by       │
                                  │           (FK → User) │
                                  │     methodology       │
                                  │           (TextField) │
                                  │     data_sources      │
                                  │           (JSONField) │
                                  └──────────────────────┘

┌─────────────────────────────────────────────────────────────────────────────────────────────┐
│ SITE                                                                                         │
├─────────────────────────────────────────────────────────────────────────────────────────────┤
│ PK: id (UUIDField)                                                                          │
│     name (CharField, max=200)                                                               │
│     site_type (CharField, max=20) [wetland|forest|grassland|urban|coastal|mountain|other]  │
│     coordinates (CharField, max=100) [lat, lon]                                             │
│     description (TextField, blank)                                                          │
│     image (ImageField, nullable)                                                            │
│     optimized_image (ImageField, nullable) [from OptimizableImageMixin]                    │
│     thumbnail (ImageField, nullable) [from OptimizableImageMixin]                           │
│     ai_processed_image (ImageField, nullable) [from OptimizableImageMixin]                 │
│     optimization_status (CharField) [from OptimizableImageMixin]                            │
│     original_size (BigIntegerField, nullable) [from OptimizableImageMixin]                  │
│     optimized_size (BigIntegerField, nullable) [from OptimizableImageMixin]                 │
│     thumbnail_size (BigIntegerField, nullable) [from OptimizableImageMixin]                 │
│     status (CharField, max=20) [active|inactive|monitoring|restricted]                     │
│     is_archived (BooleanField, default=False)                                               │
│     archived_at (DateTimeField, nullable)                                                   │
│     archived_by (FK → User, SET_NULL, nullable)                                             │
│     created_at (DateTimeField)                                                              │
│     updated_at (DateTimeField)                                                              │
│     created_by (FK → User, SET_NULL, nullable)                                              │
└─────────────────────────────────────────────────────────────────────────────────────────────┘
        │
        │
        ▼
┌──────────────────────┐
│ CensusYear           │
├──────────────────────┤
│ PK: id (UUIDField)   │
│     site (FK → Site) │
│     year (PositiveIntegerField)                                                             │
│     total_census_count (PositiveIntegerField, default=0)                                    │
│     total_birds_recorded (PositiveIntegerField, default=0)                                  │
│     total_species_recorded (PositiveIntegerField, default=0)                                │
│     is_archived (BooleanField, default=False)                                               │
│     archived_at (DateTimeField, nullable)                                                    │
│     archived_by (FK → User, SET_NULL, nullable)                                             │
│     created_at (DateTimeField)                                                              │
│     updated_at (DateTimeField)                                                              │
│ UNIQUE: (site, year)                                                                        │
└──────────────────────┘
        │
        │
        ▼
┌──────────────────────┐
│ CensusMonth           │
├──────────────────────┤
│ PK: id (UUIDField)   │
│     year (FK → CensusYear)                                                                 │
│     month (PositiveIntegerField, choices=1-12)                                              │
│     total_census_count (PositiveIntegerField, default=0)                                    │
│     total_birds_recorded (PositiveIntegerField, default=0)                                 │
│     total_species_recorded (PositiveIntegerField, default=0)                                │
│     is_archived (BooleanField, default=False)                                               │
│     archived_at (DateTimeField, nullable)                                                   │
│     archived_by (FK → User, SET_NULL, nullable)                                             │
│     created_at (DateTimeField)                                                              │
│     updated_at (DateTimeField)                                                              │
│ UNIQUE: (year, month)                                                                       │
└──────────────────────┘
        │
        │
        ▼
┌──────────────────────┐
│ Census                │
├──────────────────────┤
│ PK: id (UUIDField)   │
│     month (FK → CensusMonth)                                                               │
│     census_date (DateField)                                                                │
│     lead_observer (FK → User, SET_NULL, nullable)                                           │
│     field_team (M2M → User)                                                                 │
│     weather_conditions (CharField, max=200, blank)                                          │
│     notes (TextField, blank)                                                                │
│     total_birds (PositiveIntegerField, default=0)                                            │
│     total_species (PositiveIntegerField, default=0)                                         │
│     is_archived (BooleanField, default=False)                                               │
│     archived_at (DateTimeField, nullable)                                                   │
│     created_at (DateTimeField)                                                              │
│     updated_at (DateTimeField)                                                              │
│ UNIQUE: (month, census_date)                                                                │
└──────────────────────┘
        │
        │
        ▼
┌──────────────────────┐
│ CensusObservation    │
├──────────────────────┤
│ PK: id (UUIDField)   │
│     census (FK → Census)                                                                   │
│     species (FK → Species, nullable)                                                        │
│     species_name (CharField, max=200)                                                       │
│     family (CharField, max=100, blank)                                                      │
│     count (PositiveIntegerField, min=1)                                                     │
│     is_archived (BooleanField, default=False)                                               │
│     archived_at (DateTimeField, nullable)                                                   │
│     created_at (DateTimeField)                                                              │
│     updated_at (DateTimeField)                                                              │
└──────────────────────┘

┌─────────────────────────────────────────────────────────────────────────────────────────────┐
│ IMAGE PROCESSING                                                                            │
└─────────────────────────────────────────────────────────────────────────────────────────────┘

┌──────────────────────┐
│ ImageUpload           │
├──────────────────────┤
│ PK: id (UUIDField)   │
│     title (CharField, max=200)                                                             │
│     image_file (ImageField, upload_to='egret_images/%Y/%m/%d/')                            │
│     uploaded_by (FK → User)                                                                │
│     uploaded_at (DateTimeField)                                                            │
│     file_size (PositiveIntegerField)                                                       │
│     original_filename (CharField, max=255)                                                  │
│     upload_status (CharField, max=20) [CAPTURED|CLARIFIED|ORGANIZED|REFLECTED|ENGAGED]     │
│     processing_started_at (DateTimeField, nullable)                                        │
│     processing_completed_at (DateTimeField, nullable)                                       │
│     site_hint (CharField, max=200, blank)                                                  │
└──────────────────────┘
        │
        │ (OneToOne)
        │
        ▼
┌──────────────────────┐
│ ProcessingResult     │
├──────────────────────┤
│ PK: id (UUIDField)   │
│     image_upload (OneToOne → ImageUpload)                                                   │
│     detected_species (CharField, max=200) [6 egret species]                                │
│     confidence_score (DecimalField, max_digits=5, decimal_places=4)                        │
│     bounding_box (JSONField)                                                               │
│     total_detections (PositiveIntegerField, default=1)                                     │
│     all_detections (JSONField)                                                             │
│     ai_model_used (CharField, max=100)                                                     │
│     processing_device (CharField, max=20)                                                   │
│     inference_time (DecimalField, nullable)                                                │
│     review_decision (CharField, max=20) [PENDING|APPROVED|REJECTED|OVERRIDDEN]             │
│     reviewed_by (FK → User, SET_NULL, nullable)                                            │
│     reviewed_at (DateTimeField, nullable)                                                   │
│     review_notes (TextField, blank)                                                         │
│     is_overridden (BooleanField, default=False)                                             │
│     overridden_species (CharField, max=50, nullable)                                        │
│     overridden_count (PositiveIntegerField, nullable)                                       │
│     override_reason (TextField, blank)                                                     │
│     allocated_to_site (FK → Site, SET_NULL, nullable)                                       │
│     allocated_to_census (FK → Census, SET_NULL, nullable)                                   │
│     allocated_at (DateTimeField, nullable)                                                  │
│     allocated_by (FK → User, SET_NULL, nullable)                                            │
│     created_at (DateTimeField)                                                              │
│     updated_at (DateTimeField)                                                              │
└──────────────────────┘
        │
        │
        ▼
┌──────────────────────┐
│ AllocationHistory    │
├──────────────────────┤
│ PK: id (UUIDField)   │
│     processing_result (FK → ProcessingResult)                                               │
│     census (FK → Census)                                                                   │
│     allocated_by (FK → User, SET_NULL, nullable)                                           │
│     allocated_at (DateTimeField)                                                           │
│     bird_count (PositiveIntegerField)                                                       │
│     site (FK → Site)                                                                       │
│     observation_date (DateField)                                                            │
│     notes (TextField, blank)                                                                │
└──────────────────────┘

┌──────────────────────┐
│ ProcessingBatch       │
├──────────────────────┤
│ PK: id (UUIDField)   │
│     name (CharField, max=200)                                                               │
│     description (TextField, blank)                                                          │
│     images (M2M → ImageUpload)                                                              │
│     created_by (FK → User)                                                                 │
│     created_at (DateTimeField)                                                              │
│     total_images (PositiveIntegerField, default=0)                                          │
│     processed_images (PositiveIntegerField, default=0)                                      │
│     failed_images (PositiveIntegerField, default=0)                                         │
│     status (CharField, max=20) [QUEUED|PROCESSING|COMPLETED|FAILED|CANCELLED]              │
│     started_at (DateTimeField, nullable)                                                    │
│     completed_at (DateTimeField, nullable)                                                  │
└──────────────────────┘

┌─────────────────────────────────────────────────────────────────────────────────────────────┐
│ WEATHER FORECASTING                                                                          │
└─────────────────────────────────────────────────────────────────────────────────────────────┘

┌──────────────────────┐
│ WeatherForecast       │
├──────────────────────┤
│ PK: id (UUIDField)   │
│     site (FK → Site, nullable)                                                             │
│     forecast_date (DateField)                                                               │
│     forecast_time (TimeField)                                                               │
│     temperature (DecimalField, max_digits=4, decimal_places=1)                              │
│     humidity (IntegerField, 0-100)                                                          │
│     wind_speed (DecimalField, max_digits=4, decimal_places=1)                              │
│     wind_direction (CharField, max=10)                                                       │
│     precipitation (DecimalField, max_digits=5, decimal_places=2)                             │
│     precipitation_probability (IntegerField, 0-100, nullable)                                │
│     pressure (DecimalField, max_digits=6, decimal_places=2)                                 │
│     weather_code (IntegerField, nullable)                                                    │
│     cloud_cover (IntegerField, 0-100, nullable)                                              │
│     weather_condition (CharField, max=20) [CLEAR|CLOUDY|RAINY|STORMY|WINDY|FOGGY]           │
│     visibility (DecimalField, max_digits=4, decimal_places=1)                               │
│     tide_condition (CharField, max=20, nullable) [LOW_TIDE|RISING|HIGH_TIDE|FALLING]       │
│     tide_height (DecimalField, max_digits=4, decimal_places=2, nullable)                    │
│     api_source (CharField, max=20) [OPENWEATHER|WEATHERAPI|ACCUWEATHER|METEO]               │
│     api_response_data (JSONField)                                                            │
│     last_updated (DateTimeField)                                                             │
│     created_at (DateTimeField)                                                               │
│     updated_at (DateTimeField)                                                               │
└──────────────────────┘

┌──────────────────────┐
│ FieldWorkSchedule     │
├──────────────────────┤
│ PK: id (UUIDField)   │
│     title (CharField, max=200)                                                              │
│     description (TextField, blank)                                                          │
│     site (FK → Site, nullable)                                                               │
│     planned_date (DateField)                                                                │
│     planned_start_time (TimeField)                                                          │
│     planned_end_time (TimeField)                                                            │
│     actual_start_time (TimeField, nullable)                                                 │
│     actual_end_time (TimeField, nullable)                                                    │
│     assigned_personnel (M2M → User)                                                          │
│     supervisor (FK → User, SET_NULL, nullable)                                              │
│     status (CharField, max=20) [PLANNED|CONFIRMED|IN_PROGRESS|COMPLETED|CANCELLED|POSTPONED]│
│     weather_score (IntegerField, 0-100, nullable)                                            │
│     weather_recommendation (CharField, max=20, nullable) [EXCELLENT|GOOD|MODERATE|POOR|NOT_RECOMMENDED]│
│     planning_notes (TextField, blank)                                                        │
│     execution_notes (TextField, blank)                                                       │
│     results_summary (TextField, blank)                                                       │
│     created_at (DateTimeField)                                                               │
│     updated_at (DateTimeField)                                                               │
│     created_by (FK → User)                                                                  │
└──────────────────────┘

┌──────────────────────┐
│ WeatherAlert          │
├──────────────────────┤
│ PK: id (UUIDField)   │
│     title (CharField, max=200)                                                               │
│     description (TextField)                                                                 │
│     alert_type (CharField, max=20) [WEATHER|TIDE|WIND|VISIBILITY|GENERAL]                   │
│     severity (CharField, max=20) [LOW|MEDIUM|HIGH|CRITICAL]                                 │
│     sites (M2M → Site)                                                                      │
│     valid_from (DateTimeField)                                                               │
│     valid_until (DateTimeField)                                                             │
│     issued_at (DateTimeField)                                                                │
│     source (CharField, max=50, blank)                                                        │
│     external_id (CharField, max=100, blank)                                                 │
│     metadata (JSONField)                                                                     │
└──────────────────────┘

┌─────────────────────────────────────────────────────────────────────────────────────────────┐
│ ANALYTICS & REPORTING                                                                        │
└─────────────────────────────────────────────────────────────────────────────────────────────┘

┌──────────────────────┐
│ ReportConfiguration   │
├──────────────────────┤
│ PK: id (UUIDField)   │
│     name (CharField, max=200)                                                                │
│     report_type (CharField, max=30) [SPECIES_SUMMARY|SITE_COMPARISON|POPULATION_TRENDS|...]│
│     description (TextField, blank)                                                           │
│     include_species (JSONField)                                                              │
│     include_sites (JSONField)                                                                │
│     date_range_start (DateField, nullable)                                                   │
│     date_range_end (DateField, nullable)                                                      │
│     output_format (CharField, max=10) [HTML|PDF|EXCEL]                                       │
│     include_charts (BooleanField, default=True)                                              │
│     include_maps (BooleanField, default=True)                                                │
│     include_raw_data (BooleanField, default=False)                                            │
│     is_scheduled (BooleanField, default=False)                                                │
│     schedule_frequency (CharField, max=20, blank) [DAILY|WEEKLY|MONTHLY]                     │
│     next_generation (DateTimeField, nullable)                                                 │
│     created_by (FK → User, SET_NULL, nullable)                                                │
│     created_at (DateTimeField)                                                                │
│     updated_at (DateTimeField)                                                                │
│     is_active (BooleanField, default=True)                                                    │
└──────────────────────┘
        │
        │
        ▼
┌──────────────────────┐
│ GeneratedReport      │
├──────────────────────┤
│ PK: id (UUIDField)   │
│     configuration (FK → ReportConfiguration)                                                 │
│     title (CharField, max=200)                                                               │
│     generation_date (DateTimeField)                                                          │
│     generated_by (FK → User, SET_NULL, nullable)                                             │
│     file_path (CharField, max=500, blank)                                                    │
│     file_size_bytes (PositiveIntegerField, nullable)                                         │
│     species_included (JSONField)                                                              │
│     sites_included (JSONField)                                                               │
│     total_records (PositiveIntegerField, default=0)                                           │
│     date_range (CharField, max=100, blank)                                                    │
│     output_format (CharField, max=10) [HTML|PDF|EXCEL]                                        │
│     status (CharField, max=20) [GENERATING|COMPLETED|FAILED]                                  │
│     error_message (TextField, blank)                                                          │
└──────────────────────┘

┌──────────────────────┐
│ DataRequest           │
├──────────────────────┤
│ PK: id (AutoField)   │
│     request_type (CharField, max=50) [SPECIES_ADD|SPECIES_UPDATE|SITE_ADD|...]               │
│     title (CharField, max=200)                                                               │
│     description (TextField)                                                                  │
│     priority (CharField, max=20) [LOW|MEDIUM|HIGH|URGENT]                                    │
│     status (CharField, max=20) [PENDING|APPROVED|REJECTED|CANCELLED]                          │
│     requested_by (FK → User)                                                                 │
│     approved_by (FK → User, SET_NULL, nullable)                                              │
│     requested_at (DateTimeField)                                                              │
│     updated_at (DateTimeField)                                                                │
│     approved_at (DateTimeField, nullable)                                                     │
│     request_data (JSONField)                                                                  │
│     admin_notes (TextField, blank)                                                            │
│     field_worker_notes (TextField, blank)                                                     │
│     related_species (FK → Species, SET_NULL, nullable)                                        │
└──────────────────────┘
```

---

## KEY RELATIONSHIPS SUMMARY

### User-Centric Relationships
- **User** is central to most operations
- Users can: upload images, review results, create census, manage sites, generate reports
- User activities are logged in `UserActivity` and `AdminActivity`

### Species-Family Relationship
- **Species** belongs to **BirdFamily** (optional, nullable)
- One family can have many species
- Family provides taxonomic organization

### Site-Census Hierarchy
- **Site** → **CensusYear** → **CensusMonth** → **Census** → **CensusObservation**
- Hierarchical organization for data management
- Automatic summary calculations at each level

### Image Processing Workflow
- **ImageUpload** → **ProcessingResult** → **AllocationHistory** → **Census**
- GTD-based workflow from capture to engagement
- Human review step before allocation

### Analytics Integration
- **SpeciesAnalytics** links to **Species** (OneToOne)
- **PopulationTrend** analyzes **SpeciesAnalytics** over time
- Analytics computed from **CensusObservation** data

### Weather Integration
- **WeatherForecast** linked to **Site**
- **FieldWorkSchedule** uses weather data for optimization
- **WeatherAlert** can affect multiple sites

---

## DATABASE CONSTRAINTS

### Unique Constraints
- `User.employee_id` (unique)
- `Species.name` (unique)
- `Species.scientific_name` (unique)
- `BirdFamily.name` (unique)
- `Site.name` + `CensusYear.year` (unique together)
- `CensusYear.year` + `CensusMonth.month` (unique together)
- `CensusMonth.month` + `Census.census_date` (unique together)
- `RolePermission.role` (unique)
- `UserPermission.user` (OneToOne)
- `SystemConfiguration.key` (unique)

### Foreign Key Constraints
- Most FKs use `on_delete=models.CASCADE` for data integrity
- User references use `on_delete=models.SET_NULL` to preserve audit trails
- Species family uses `on_delete=models.SET_NULL` to preserve species when family deleted

### Indexes
- UserActivity: (user, activity_type, timestamp), (activity_type, timestamp), (severity, timestamp)
- WeatherForecast: (site, forecast_date), (forecast_date, weather_condition)
- FieldWorkSchedule: (site, planned_date), (status, planned_date)
- WeatherAlert: (alert_type, severity), (valid_from, valid_until)

---

## DATA FLOW SUMMARY

1. **User Management**: Users created → Permissions assigned → Activities logged
2. **Species Management**: Species created → Assigned to families → Used in observations
3. **Site Management**: Sites created → Years/Months organized → Census records → Observations
4. **Image Processing**: Images uploaded → AI processed → Human reviewed → Allocated to census
5. **Analytics**: Observations aggregated → Analytics computed → Trends analyzed → Reports generated
6. **Weather**: Forecasts fetched → Field work optimized → Alerts generated

---

**Document Version**: 1.0  
**Last Updated**: 2025-01-XX  
**System**: AVICAST Wildlife Monitoring Platform


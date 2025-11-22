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
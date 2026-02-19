"""
GTD-based Image Processing Models
Following Getting Things Done methodology for workflow management
"""

import uuid
from django.contrib.auth import get_user_model
from django.core.validators import FileExtensionValidator
from django.db import models
from django.utils import timezone

User = get_user_model()


class EgretSpecies(models.TextChoices):
    """6 Focus egret species for identification"""
    CHINESE_EGRET = "Chinese_Egret", "Chinese Egret"
    GREAT_EGRET = "Great_Egret", "Great Egret"
    INTERMEDIATE_EGRET = "Intermediate_Egret", "Intermediate Egret"
    LITTLE_EGRET = "Little_Egret", "Little Egret"
    WESTERN_CATTLE_EGRET = "Western_Cattle_Egret", "Western Cattle Egret"
    PACIFIC_REEF_HERON = "Pacific_Reef_Heron", "Pacific Reef Heron"


class ProcessingStatus(models.TextChoices):
    """GTD Workflow Status - Following Capture → Clarify → Organize → Reflect → Engage"""
    CAPTURED = "CAPTURED", "Captured"  # Image uploaded and waiting
    CLARIFIED = "CLARIFIED", "Clarified"  # AI processing completed, results ready
    ORGANIZED = "ORGANIZED", "Organized"  # Results categorized and ready for review
    REFLECTED = "REFLECTED", "Reflected"  # Human review completed, decision made
    ENGAGED = "ENGAGED", "Engaged"  # Results allocated to census data


class ReviewDecision(models.TextChoices):
    """Human decision during Reflect stage"""
    PENDING = "PENDING", "Pending Review"
    APPROVED = "APPROVED", "Approved"
    REJECTED = "REJECTED", "Rejected"
    OVERRIDDEN = "OVERRIDDEN", "Overridden"


class ImageUpload(models.Model):
    """
    CAPTURE Stage: Collect all bird images for processing
    Following GTD inbox concept - capture everything first
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    # Basic capture information
    title = models.CharField(max_length=200, help_text="Brief description of the image")
    image_file = models.ImageField(
        upload_to="egret_images/%Y/%m/%d/",
        validators=[FileExtensionValidator(allowed_extensions=["jpg", "jpeg", "png"])],
        help_text="Upload bird image for egret species identification"
    )
    uploaded_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name="uploaded_images")
    uploaded_at = models.DateTimeField(auto_now_add=True)

    # Capture metadata
    file_size = models.PositiveIntegerField(help_text="File size in bytes")
    original_filename = models.CharField(max_length=255)

    # GTD Workflow status (maps to upload_status in database)
    upload_status = models.CharField(
        max_length=20,
        choices=ProcessingStatus.choices,
        default=ProcessingStatus.CAPTURED
    )

    # Processing information
    processing_started_at = models.DateTimeField(null=True, blank=True)
    processing_completed_at = models.DateTimeField(null=True, blank=True)

    # Location context (for later allocation)
    site_hint = models.CharField(
        max_length=200,
        blank=True,
        help_text="Optional site location hint for easier allocation"
    )

    class Meta:
        ordering = ["-uploaded_at"]
        verbose_name = "Image Upload"
        verbose_name_plural = "Image Uploads"

    def __str__(self):
        return f"{self.title} - {self.uploaded_by.employee_id}"

    def start_processing(self):
        """Mark processing as started (status remains CAPTURED during processing)"""
        self.processing_started_at = timezone.now()
        self.save(update_fields=["processing_started_at"])
        # Keep status as CAPTURED during processing - will change to CLARIFIED after AI completes

    def complete_processing(self):
        """Mark AI processing as completed - set to CLARIFIED, then immediately to ORGANIZED"""
        # First mark as CLARIFIED (AI processing completed)
        self.upload_status = ProcessingStatus.CLARIFIED
        self.processing_completed_at = timezone.now()
        self.save(update_fields=["upload_status", "processing_completed_at"])
        # Then immediately move to ORGANIZED (results ready for review)
        self.upload_status = ProcessingStatus.ORGANIZED
        self.save(update_fields=["upload_status"])

    def mark_reviewed(self, decision, reviewer, notes=""):
        """Mark as Reflect stage completed"""
        self.upload_status = ProcessingStatus.REFLECTED
        self.review_decision = decision
        self.reviewed_by = reviewer
        self.reviewed_at = timezone.now()
        self.review_notes = notes
        self.save()

    def mark_allocated(self):
        """Mark as Engage stage completed"""
        self.upload_status = ProcessingStatus.ENGAGED
        self.save(update_fields=["upload_status"])

    @property
    def processing_duration(self):
        """Calculate processing duration in seconds"""
        if self.processing_started_at and self.processing_completed_at:
            return (self.processing_completed_at - self.processing_started_at).total_seconds()
        return None

    def get_upload_status_display(self):
        """Get the display value for upload_status field"""
        return dict(self._meta.get_field('upload_status').choices)[self.upload_status]


class ProcessingResult(models.Model):
    """
    CLARIFY & ORGANIZE Stage: AI processing results and human organization
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    image_upload = models.OneToOneField(ImageUpload, on_delete=models.CASCADE, related_name="processing_result")

    # AI detection results (Clarify stage) - Enhanced for multi-species support
    detected_species = models.CharField(
        max_length=200,  # Increased to accommodate multiple species
        choices=EgretSpecies.choices,
        help_text="Primary AI-identified egret species (highest confidence)"
    )
    confidence_score = models.DecimalField(
        max_digits=5,
        decimal_places=4,
        help_text="Confidence score of primary detection (0.0 to 1.0)"
    )
    bounding_box = models.JSONField(
        help_text="Bounding box coordinates for primary detected bird"
    )
    total_detections = models.PositiveIntegerField(
        default=1,
        help_text="Total number of birds detected in image"
    )

    # Enhanced multi-species support
    all_detections = models.JSONField(
        default=list,
        help_text="Complete list of all detections with species, confidence, and bounding boxes"
    )

    # Processing metadata
    ai_model_used = models.CharField(
        max_length=100,
        default="YOLOv8_Egret_Specialist"
    )
    processing_device = models.CharField(max_length=20, default="cpu")
    inference_time = models.DecimalField(
        max_digits=6,
        decimal_places=3,
        null=True,
        blank=True,
        help_text="AI inference time in seconds"
    )

    # Human review (Reflect stage)
    review_decision = models.CharField(
        max_length=20,
        choices=ReviewDecision.choices,
        default=ReviewDecision.PENDING
    )
    reviewed_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="reviewed_images"
    )
    reviewed_at = models.DateTimeField(null=True, blank=True)
    review_notes = models.TextField(blank=True)

    # Override capability (for manual corrections)
    is_overridden = models.BooleanField(default=False)
    overridden_species = models.CharField(
        max_length=50,
        choices=EgretSpecies.choices,
        null=True,
        blank=True
    )
    overridden_count = models.PositiveIntegerField(null=True, blank=True)
    override_reason = models.TextField(blank=True)

    # Allocation (Engage stage)
    allocated_to_site = models.ForeignKey(
        "locations.Site",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="allocated_results"
    )
    allocated_to_census = models.ForeignKey(
        "locations.Census",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="allocated_results"
    )
    allocated_at = models.DateTimeField(null=True, blank=True)
    allocated_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="allocated_results"
    )

    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Processing Result"
        verbose_name_plural = "Processing Results"

    def __str__(self):
        return f"{self.image_upload.title} - {self.get_detected_species_display()}"

    def approve_result(self, reviewer, notes=""):
        """Approve AI result during Reflect stage"""
        self.review_decision = ReviewDecision.APPROVED
        self.reviewed_by = reviewer
        self.reviewed_at = timezone.now()
        self.review_notes = notes

        # Move image from ORGANIZED to REFLECTED status (ready for allocation)
        self.image_upload.upload_status = ProcessingStatus.REFLECTED
        self.image_upload.save(update_fields=["upload_status"])

        self.save(update_fields=["review_decision", "reviewed_by", "reviewed_at", "review_notes"])

    def reject_result(self, reviewer, notes=""):
        """Reject AI result during Reflect stage"""
        self.review_decision = ReviewDecision.REJECTED
        self.reviewed_by = reviewer
        self.reviewed_at = timezone.now()
        self.review_notes = notes

        # Move image from ORGANIZED to REFLECTED status (reviewed but rejected)
        self.image_upload.upload_status = ProcessingStatus.REFLECTED
        self.image_upload.save(update_fields=["upload_status"])

        self.save(update_fields=["review_decision", "reviewed_by", "reviewed_at", "review_notes"])

    def override_result(self, reviewer, new_species, new_count=None, reason=""):
        """Override AI result with manual classification"""
        self.is_overridden = True
        self.overridden_species = new_species
        self.overridden_count = new_count if new_count is not None else self.total_detections
        self.override_reason = reason
        self.review_decision = ReviewDecision.OVERRIDDEN
        self.reviewed_by = reviewer
        self.reviewed_at = timezone.now()

        # ✅ FIX: Update all_detections to reflect the override
        # When overriding, replace all_detections with a single entry for the overridden species
        # This ensures allocation uses the overridden data, not the original AI detections
        override_count = self.overridden_count if self.overridden_count is not None else self.total_detections
        
        # Convert species choice value to display name for consistency
        species_display = dict(EgretSpecies.choices).get(new_species, new_species)
        
        # Replace all_detections with override data
        # Create one detection entry per bird (if count > 1) or a single entry with count
        # For simplicity and consistency with allocation logic, create one entry per bird
        self.all_detections = [
            {
                "species": species_display,
                "confidence": 1.0,  # Override has 100% confidence (manual verification)
                "bounding_box": self.bounding_box if self.bounding_box else {},
                "id": i + 1,
                "overridden": True  # Flag to indicate this is an override
            }
            for i in range(override_count)
        ]
        
        # Also update total_detections to match override count
        self.total_detections = override_count

        # Move image from ORGANIZED to REFLECTED status (reviewed and overridden)
        self.image_upload.upload_status = ProcessingStatus.REFLECTED
        self.image_upload.save(update_fields=["upload_status"])

        self.save()

    def allocate_to_census(self, site, census, allocated_by=None):
        """Allocate approved result to census data (Engage stage)"""
        self.allocated_to_site = site
        self.allocated_to_census = census
        self.allocated_at = timezone.now()
        if allocated_by:
            self.allocated_by = allocated_by

        # Move image from REFLECTED to ENGAGED status (census record created)
        self.image_upload.upload_status = ProcessingStatus.ENGAGED
        self.image_upload.save(update_fields=["upload_status"])

        self.save(update_fields=["allocated_to_site", "allocated_to_census", "allocated_at", "allocated_by"])

    @property
    def final_species(self):
        """Get final species classification (AI or overridden)"""
        if self.is_overridden and self.overridden_species:
            return self.overridden_species
        return self.detected_species

    @property
    def final_species_display(self):
        """Get final species classification in display format"""
        if self.is_overridden and self.overridden_species:
            # For overridden species, get the display name from choices
            return dict(EgretSpecies.choices).get(self.overridden_species, self.overridden_species)
        # For AI detected species, it's already a summary string, return as-is
        return self.detected_species

    @property
    def confidence_score_display(self):
        """Get confidence score as percentage (0-100) for display"""
        if self.confidence_score is None:
            return 0.0
        return float(self.confidence_score) * 100

    @property
    def final_count(self):
        """Get final count (AI or overridden)"""
        if self.is_overridden and self.overridden_count is not None:
            return self.overridden_count
        return self.total_detections

    @property
    def is_ready_for_allocation(self):
        """Check if result can be allocated to census"""
        return (
            self.review_decision in [ReviewDecision.APPROVED, ReviewDecision.OVERRIDDEN]
            and self.final_species is not None
        )

    @property
    def needs_review(self):
        """Check if result needs human review"""
        return self.review_decision == ReviewDecision.PENDING


class ProcessingBatch(models.Model):
    """
    ORGANIZE Stage: Batch processing for multiple images
    Following GTD project concept - group related work
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    # Batch information
    name = models.CharField(max_length=200, help_text="Batch name/description")
    description = models.TextField(blank=True)

    # Batch contents
    images = models.ManyToManyField(ImageUpload, related_name="processing_batches")
    created_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name="created_batches")
    created_at = models.DateTimeField(auto_now_add=True)

    # Processing status
    total_images = models.PositiveIntegerField(default=0)
    processed_images = models.PositiveIntegerField(default=0)
    failed_images = models.PositiveIntegerField(default=0)

    # Batch status
    status = models.CharField(
        max_length=20,
        choices=[
            ("QUEUED", "Queued"),
            ("PROCESSING", "Processing"),
            ("COMPLETED", "Completed"),
            ("FAILED", "Failed"),
            ("CANCELLED", "Cancelled"),
        ],
        default="QUEUED"
    )

    # Timing
    started_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Processing Batch"
        verbose_name_plural = "Processing Batches"

    def __str__(self):
        return f"{self.name} ({self.status})"

    def start_processing(self):
        """Mark batch as processing"""
        self.status = "PROCESSING"
        self.started_at = timezone.now()
        self.save(update_fields=["status", "started_at"])

    def complete_processing(self):
        """Mark batch as completed"""
        self.status = "COMPLETED"
        self.completed_at = timezone.now()
        self.save(update_fields=["status", "completed_at"])

    def mark_failed(self):
        """Mark batch as failed"""
        self.status = "FAILED"
        self.save(update_fields=["status"])

    def update_progress(self, processed, failed):
        """Update batch progress"""
        self.processed_images = processed
        self.failed_images = failed
        self.save(update_fields=["processed_images", "failed_images"])

    @property
    def progress_percentage(self):
        """Calculate processing progress"""
        if self.total_images == 0:
            return 0
        return ((self.processed_images + self.failed_images) / self.total_images) * 100

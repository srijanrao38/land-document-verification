import uuid
from django.conf import settings
from django.db import models
from .validators import validate_document_file


DOCUMENT_TYPES = [
    ("rtc", "RTC"),
    ("sale_deed", "Sale Deed"),
    ("mutation", "Mutation Record"),
    ("survey_sketch", "Survey Sketch"),
    ("ownership_certificate", "Ownership Certificate"),
]


class TrustedDocument(models.Model):
    document_type = models.CharField(max_length=40, choices=DOCUMENT_TYPES)
    source_file = models.FileField(
        upload_to="trusted/%Y/%m/",
        validators=[validate_document_file],
    )
    owner_name = models.CharField(max_length=255)
    survey_number = models.CharField(max_length=100, db_index=True)
    village = models.CharField(max_length=150)
    taluk = models.CharField(max_length=150, blank=True)
    district = models.CharField(max_length=150, blank=True)
    land_area = models.CharField(max_length=100)
    mutation_number = models.CharField(max_length=100, blank=True)
    registration_number = models.CharField(max_length=100, blank=True)
    content_hash = models.CharField(max_length=64, blank=True, db_index=True)
    metadata = models.JSONField(default=dict, blank=True)
    version = models.PositiveIntegerField(default=1)
    is_active = models.BooleanField(default=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.survey_number} - {self.owner_name}"


class VerificationJob(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        PROCESSING = "processing", "Processing"
        COMPLETED = "completed", "Completed"
        FAILED = "failed", "Failed"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    submitted_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="verification_jobs",
    )
    document_type = models.CharField(max_length=40, choices=DOCUMENT_TYPES)
    uploaded_file = models.FileField(
        upload_to="uploads/%Y/%m/",
        validators=[validate_document_file],
    )
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING)
    extracted_text = models.TextField(blank=True)
    extracted_fields = models.JSONField(default=dict, blank=True)
    result = models.JSONField(default=dict, blank=True)
    content_hash = models.CharField(max_length=64, blank=True)
    error_message = models.TextField(blank=True)
    pipeline_version = models.CharField(max_length=30, default="1.0")
    processing_started_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["status", "created_at"], name="verify_status_created_idx")]


class LedgerEntry(models.Model):
    """Local ledger mirror. Replace its writer with HyperledgerFabricLedger in production."""

    content_hash = models.CharField(max_length=64, unique=True)
    survey_number = models.CharField(max_length=100, blank=True)
    owner_name = models.CharField(max_length=255, blank=True)
    transaction_id = models.CharField(max_length=120, unique=True)
    created_at = models.DateTimeField(auto_now_add=True)

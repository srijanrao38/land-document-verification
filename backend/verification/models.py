import uuid
from django.conf import settings
from django.db import models
from django.db.models.signals import post_save
from django.dispatch import receiver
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
    
    def save(self, *args, **kwargs):
        """Save model and calculate content hash if not present."""
        # Don't try to calculate hash here - let the post_save signal handle it
        super().save(*args, **kwargs)


@receiver(post_save, sender=TrustedDocument)
def anchor_to_blockchain(sender, instance, created, **kwargs):
    """Automatically anchor TrustedDocument hash to blockchain ledger."""
    if not instance.content_hash:
        # Calculate hash if not present
        try:
            from .services.hashing import sha256_file
            with instance.source_file.open("rb") as f:
                instance.content_hash = sha256_file(f)
            instance.save(update_fields=["content_hash"])
        except Exception:
            return
    
    # Anchor to ledger
    try:
        from .services.ledger import get_ledger
        get_ledger().anchor(instance.content_hash, instance.survey_number, instance.owner_name)
    except Exception:
        pass  # Silently ignore ledger errors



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
    owner_name = models.CharField(max_length=255, blank=True)  # Represents current/buyer name
    seller_name = models.CharField(max_length=255, blank=True)
    transaction_id = models.CharField(max_length=120, unique=True)
    previous_block_hash = models.CharField(max_length=64, blank=True)
    registrar_id = models.CharField(max_length=100, blank=True)
    verification_status = models.CharField(max_length=40, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Block {self.transaction_id[:8]} - {self.survey_number}"


class LandParcel(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    survey_number = models.CharField(max_length=100, unique=True, db_index=True)
    village = models.CharField(max_length=150)
    taluk = models.CharField(max_length=150, blank=True)
    district = models.CharField(max_length=150, blank=True)
    land_area = models.CharField(max_length=100)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.survey_number} - {self.village}"


class OwnershipTransaction(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    land_parcel = models.ForeignKey(LandParcel, on_delete=models.CASCADE, related_name="transactions")
    seller_name = models.CharField(max_length=255)
    buyer_name = models.CharField(max_length=255)
    timestamp = models.DateTimeField(auto_now_add=True)
    document_hash = models.CharField(max_length=64)
    previous_transaction_hash = models.CharField(max_length=64, blank=True)
    verification_score = models.FloatField(default=0.0)
    fraud_score = models.FloatField(default=0.0)
    registrar_id = models.CharField(max_length=100, blank=True)
    status = models.CharField(max_length=40, default="approved")

    def __str__(self):
        return f"{self.land_parcel.survey_number}: {self.seller_name} -> {self.buyer_name}"


class TransferRequest(models.Model):
    class Status(models.TextChoices):
        PENDING_VERIFICATION = "pending_verification", "Pending Verification"
        PENDING_REGISTRAR_APPROVAL = "pending_registrar_approval", "Pending Registrar Approval"
        APPROVED = "approved", "Approved"
        REJECTED = "rejected", "Rejected"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    survey_number = models.CharField(max_length=100, db_index=True)
    seller_name = models.CharField(max_length=255)
    buyer_name = models.CharField(max_length=255)
    uploaded_file = models.FileField(
        upload_to="transfers/%Y/%m/",
        validators=[validate_document_file],
    )
    status = models.CharField(max_length=40, choices=Status.choices, default=Status.PENDING_VERIFICATION)
    verification_result = models.JSONField(default=dict, blank=True)
    registrar_notes = models.TextField(blank=True)
    content_hash = models.CharField(max_length=64, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"Transfer {self.survey_number}: {self.seller_name} -> {self.buyer_name}"


ROLE_CHOICES = [
    ("lawyer", "Lawyer / Legal Advocate"),
    ("sub_registrar", "Sub-Registrar Government Officer"),
]


class UserProfile(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="profile")
    role = models.CharField(max_length=40, choices=ROLE_CHOICES, default="lawyer")
    full_name = models.CharField(max_length=255, blank=True)
    official_id = models.CharField(max_length=100, blank=True)

    def __str__(self):
        return f"{self.user.username} ({self.role})"


# Generated for the initial MVP schema.
import django.core.validators
import django.db.models.deletion
import uuid
from django.db import migrations, models


class Migration(migrations.Migration):
    initial = True
    dependencies = []
    operations = [
        migrations.CreateModel(
            name="LedgerEntry",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("content_hash", models.CharField(max_length=64, unique=True)),
                ("survey_number", models.CharField(blank=True, max_length=100)),
                ("owner_name", models.CharField(blank=True, max_length=255)),
                ("transaction_id", models.CharField(max_length=120, unique=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
            ],
        ),
        migrations.CreateModel(
            name="TrustedDocument",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("document_type", models.CharField(choices=[("rtc", "RTC"), ("sale_deed", "Sale Deed"), ("mutation", "Mutation Record"), ("survey_sketch", "Survey Sketch"), ("ownership_certificate", "Ownership Certificate")], max_length=40)),
                ("source_file", models.FileField(blank=True, upload_to="trusted/%Y/%m/", validators=[django.core.validators.FileExtensionValidator(["pdf", "png", "jpg", "jpeg"])])),
                ("owner_name", models.CharField(max_length=255)),
                ("survey_number", models.CharField(db_index=True, max_length=100)),
                ("village", models.CharField(max_length=150)),
                ("taluk", models.CharField(blank=True, max_length=150)),
                ("district", models.CharField(blank=True, max_length=150)),
                ("land_area", models.CharField(max_length=100)),
                ("mutation_number", models.CharField(blank=True, max_length=100)),
                ("registration_number", models.CharField(blank=True, max_length=100)),
                ("content_hash", models.CharField(blank=True, db_index=True, max_length=64)),
                ("metadata", models.JSONField(blank=True, default=dict)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
            ],
        ),
        migrations.CreateModel(
            name="VerificationJob",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("document_type", models.CharField(choices=[("rtc", "RTC"), ("sale_deed", "Sale Deed"), ("mutation", "Mutation Record"), ("survey_sketch", "Survey Sketch"), ("ownership_certificate", "Ownership Certificate")], max_length=40)),
                ("uploaded_file", models.FileField(upload_to="uploads/%Y/%m/", validators=[django.core.validators.FileExtensionValidator(["pdf", "png", "jpg", "jpeg"])])),
                ("status", models.CharField(choices=[("pending", "Pending"), ("processing", "Processing"), ("completed", "Completed"), ("failed", "Failed")], default="pending", max_length=20)),
                ("extracted_text", models.TextField(blank=True)),
                ("extracted_fields", models.JSONField(blank=True, default=dict)),
                ("result", models.JSONField(blank=True, default=dict)),
                ("content_hash", models.CharField(blank=True, max_length=64)),
                ("error_message", models.TextField(blank=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("completed_at", models.DateTimeField(blank=True, null=True)),
            ],
            options={"ordering": ["-created_at"]},
        ),
    ]


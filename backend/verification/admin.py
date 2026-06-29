from django.contrib import admin
from .models import LedgerEntry, TrustedDocument, VerificationJob


@admin.register(TrustedDocument)
class TrustedDocumentAdmin(admin.ModelAdmin):
    list_display = ("survey_number", "owner_name", "village", "document_type", "version", "is_active", "updated_at")
    search_fields = ("survey_number", "owner_name", "village")
    list_filter = ("document_type", "is_active", "district")


@admin.register(VerificationJob)
class VerificationJobAdmin(admin.ModelAdmin):
    list_display = ("id", "document_type", "status", "submitted_by", "pipeline_version", "created_at", "completed_at")
    readonly_fields = ("extracted_text", "extracted_fields", "result", "content_hash", "processing_started_at", "completed_at")
    list_filter = ("status", "document_type", "pipeline_version")


admin.site.register(LedgerEntry)

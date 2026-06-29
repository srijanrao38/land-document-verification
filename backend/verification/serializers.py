from django.db import transaction
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers

from .models import DOCUMENT_TYPES, LedgerEntry, TrustedDocument, VerificationJob
from .services.hashing import sha256_file
from .services.ledger import get_ledger
from .services.pipeline import VerificationPipeline
from .services.signing import verification_seal
from .validators import validate_document_file


class TrustedDocumentSerializer(serializers.ModelSerializer):
    is_active = serializers.BooleanField(required=False, default=True)

    class Meta:
        model = TrustedDocument
        fields = [
            "id", "document_type", "source_file", "owner_name", "survey_number",
            "village", "taluk", "district", "land_area", "mutation_number",
            "registration_number", "content_hash", "metadata", "version", "is_active",
            "created_at", "updated_at",
        ]
        read_only_fields = ["content_hash", "version", "created_at", "updated_at"]

    @transaction.atomic
    def create(self, validated_data):
        document = super().create(validated_data)
        with document.source_file.open("rb") as source:
            document.content_hash = sha256_file(source)
        document.save(update_fields=["content_hash"])
        get_ledger().anchor(document.content_hash, document.survey_number, document.owner_name)
        return document

    @transaction.atomic
    def update(self, instance, validated_data):
        file_changed = "source_file" in validated_data
        document = super().update(instance, validated_data)
        if file_changed:
            with document.source_file.open("rb") as source:
                document.content_hash = sha256_file(source)
            document.version += 1
            document.save(update_fields=["content_hash", "version"])
            get_ledger().anchor(document.content_hash, document.survey_number, document.owner_name)
        return document


class VerificationCreateSerializer(serializers.Serializer):
    document_type = serializers.ChoiceField(choices=DOCUMENT_TYPES)
    uploaded_file = serializers.FileField()
    input_fields = serializers.JSONField(required=False, default=dict, write_only=True)

    def validate_uploaded_file(self, file):
        try:
            validate_document_file(file)
        except DjangoValidationError as exc:
            raise serializers.ValidationError(exc.messages) from exc
        return file

    def validate_input_fields(self, value):
        allowed = {"owner_name", "survey_number", "village", "taluk", "district", "land_area", "mutation_number", "registration_number"}
        unknown = sorted(set(value) - allowed)
        if unknown:
            raise serializers.ValidationError(f"Unknown fields: {', '.join(unknown)}")
        return value

    def create(self, validated_data):
        supplied_fields = validated_data.pop("input_fields", {})
        request = self.context.get("request")
        if request and request.user.is_authenticated:
            validated_data["submitted_by"] = request.user
        job = VerificationJob.objects.create(**validated_data)
        return VerificationPipeline().run(job, supplied_fields)


class VerificationJobSerializer(serializers.ModelSerializer):
    integrity_seal = serializers.SerializerMethodField()

    def get_integrity_seal(self, obj):
        return verification_seal(obj) if obj.status == VerificationJob.Status.COMPLETED else None

    class Meta:
        model = VerificationJob
        fields = [
            "id", "document_type", "status", "extracted_fields",
            "result", "content_hash", "integrity_seal", "pipeline_version", "error_message",
            "created_at", "processing_started_at", "completed_at",
        ]


class LedgerEntrySerializer(serializers.ModelSerializer):
    class Meta:
        model = LedgerEntry
        fields = ["content_hash", "survey_number", "owner_name", "transaction_id", "created_at"]

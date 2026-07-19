import json
from pathlib import Path
from unittest.mock import patch

from django.core.files.uploadedfile import SimpleUploadedFile
from django.contrib.auth import get_user_model
from django.test import override_settings
from rest_framework.test import APITestCase

from verification.models import LedgerEntry, TrustedDocument


@override_settings(MEDIA_ROOT=Path(__file__).resolve().parents[3] / "test-media")
class VerificationAPITests(APITestCase):
    document_bytes = b"%PDF-1.4\nsame trusted document bytes"

    def setUp(self):
        self.admin = get_user_model().objects.create_user("admin", password="test", is_staff=True)
        self.client.force_authenticate(self.admin)
        response = self.client.post(
            "/api/trusted-documents/",
            {
                "document_type": "rtc",
                "source_file": SimpleUploadedFile("trusted.pdf", self.document_bytes, "application/pdf"),
                "owner_name": "Nithin Kumar",
                "survey_number": "125",
                "village": "Kadri",
                "land_area": "2 Acres",
            },
            format="multipart",
        )
        self.assertEqual(response.status_code, 201, response.data)
        self.client.force_authenticate(user=None)

    def test_trusted_document_is_hashed_and_anchored(self):
        trusted = TrustedDocument.objects.get()
        self.assertEqual(len(trusted.content_hash), 64)
        self.assertTrue(LedgerEntry.objects.filter(content_hash=trusted.content_hash).exists())

    @patch("verification.services.pipeline.OCRService.extract")
    def test_independently_extracted_upload_can_be_verified(self, extract):
        extract.return_value = (
            "Owner Name: Nithin Kumar\nSurvey No: 125\nVillage: Kadri\nArea: 2 Acres",
            0.98,
            "pdf_text",
        )
        response = self.client.post(
            "/api/verifications/",
            {
                "document_type": "rtc",
                "uploaded_file": SimpleUploadedFile("upload.pdf", self.document_bytes, "application/pdf"),
            },
            format="multipart",
        )
        self.assertEqual(response.status_code, 201, response.data)
        self.assertEqual(response.data["status"], "completed")
        self.assertEqual(response.data["result"]["verdict"], "already_exists", response.data["result"])
        self.assertTrue(response.data["result"]["blockchain"]["verified"])
        self.assertEqual(response.data["result"]["knowledge_base"]["similarity"], 1.0)

    @patch("verification.services.pipeline.OCRService.extract")
    def test_assisted_fields_always_require_manual_review(self, extract):
        extract.return_value = ("", 0.0, "paddleocr_not_installed")
        response = self.client.post(
            "/api/verifications/",
            {
                "document_type": "rtc",
                "uploaded_file": SimpleUploadedFile("upload.pdf", b"%PDF-1.4\ndifferent bytes for testing assisted fields", "application/pdf"),
                "input_fields": json.dumps({
                    "owner_name": "Nithin Kumar", "survey_number": "125",
                    "village": "Kadri", "land_area": "2 Acres",
                }),
            },
            format="multipart",
        )
        self.assertEqual(response.status_code, 201, response.data)
        self.assertEqual(response.data["result"]["verdict"], "manual_review")
        self.assertIn("User-assisted fields", response.data["result"]["decision"]["reasons"][0])

    def test_rejects_unsupported_file_type(self):
        response = self.client.post(
            "/api/verifications/",
            {
                "document_type": "rtc",
                "uploaded_file": SimpleUploadedFile("payload.exe", b"nope"),
            },
            format="multipart",
        )
        self.assertEqual(response.status_code, 400)

    def test_rejects_disguised_non_pdf(self):
        response = self.client.post(
            "/api/verifications/",
            {"document_type": "rtc", "uploaded_file": SimpleUploadedFile("payload.pdf", b"not a pdf")},
            format="multipart",
        )
        self.assertEqual(response.status_code, 400)

    def test_capabilities_are_explicit(self):
        response = self.client.get("/api/capabilities/")
        self.assertEqual(response.status_code, 200)
        self.assertIn("ledger", response.data)
        self.assertIn("boundary_detection", response.data)

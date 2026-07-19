import tempfile
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from verification.models import (
    LandParcel, OwnershipTransaction, TransferRequest, TrustedDocument, LedgerEntry
)
from verification.services.transfer import TransferPipeline


class TransferWorkflowTests(APITestCase):
    def setUp(self):
        # Create a genesis trusted document
        self.pdf_content = b"%PDF-1.4 Mock PDF Content"
        self.uploaded_file = SimpleUploadedFile(
            "genesis_deed.pdf", self.pdf_content, content_type="application/pdf"
        )
        self.genesis_doc = TrustedDocument.objects.create(
            document_type="sale_deed",
            source_file=self.uploaded_file,
            owner_name="Ravi Kumar",
            survey_number="SN-45",
            village="Gokula",
            taluk="Bengaluru",
            district="Bengaluru",
            land_area="2 Acres",
            registration_number="REG-123",
        )

    def test_pipeline_valid_transfer_eligibility(self):
        # Seller name matches the genesis owner
        transfer_file = SimpleUploadedFile(
            "transfer_deed.pdf", self.pdf_content, content_type="application/pdf"
        )
        request = TransferRequest.objects.create(
            survey_number="SN-45",
            seller_name="Ravi Kumar",
            buyer_name="Priya Patel",
            uploaded_file=transfer_file,
        )
        # Execute pipeline
        pipeline = TransferPipeline()
        updated_request = pipeline.run(request)

        self.assertEqual(updated_request.status, TransferRequest.Status.PENDING_REGISTRAR_APPROVAL)
        self.assertTrue(updated_request.verification_result["seller_matched"])
        self.assertEqual(updated_request.verification_result["current_owner"], "Ravi Kumar")

    def test_pipeline_invalid_transfer_eligibility(self):
        # Seller name does NOT match the genesis owner
        transfer_file = SimpleUploadedFile(
            "transfer_deed.pdf", self.pdf_content, content_type="application/pdf"
        )
        request = TransferRequest.objects.create(
            survey_number="SN-45",
            seller_name="Arjun Rao",  # Incorrect seller
            buyer_name="Priya Patel",
            uploaded_file=transfer_file,
        )
        pipeline = TransferPipeline()
        updated_request = pipeline.run(request)

        self.assertEqual(updated_request.status, TransferRequest.Status.REJECTED)
        self.assertFalse(updated_request.verification_result["seller_matched"])
        self.assertIn("does not match registered current owner", updated_request.registrar_notes)

    def test_approval_workflow(self):
        # Create a pending request
        transfer_file = SimpleUploadedFile(
            "transfer_deed.pdf", self.pdf_content, content_type="application/pdf"
        )
        request = TransferRequest.objects.create(
            survey_number="SN-45",
            seller_name="Ravi Kumar",
            buyer_name="Priya Patel",
            uploaded_file=transfer_file,
            status=TransferRequest.Status.PENDING_REGISTRAR_APPROVAL,
            content_hash="mockdocumenthash1234567890",
            verification_result={
                "verification_score": 95.0,
                "fraud_score": 2.0,
                "extracted_fields": {
                    "village": "Gokula",
                    "land_area": "2 Acres"
                }
            }
        )

        approve_url = reverse("transfer-approve", kwargs={"pk": request.pk})
        response = self.client.post(approve_url, {
            "registrar_notes": "All documents verified.",
            "registrar_id": "REG-OFFICER-01"
        })

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        
        # Verify TransferRequest status updated
        request.refresh_from_db()
        self.assertEqual(request.status, TransferRequest.Status.APPROVED)
        self.assertEqual(request.registrar_notes, "All documents verified.")

        # Verify LandParcel created
        parcel = LandParcel.objects.get(survey_number="SN-45")
        self.assertEqual(parcel.village, "Gokula")

        # Verify OwnershipTransaction committed to database
        tx = OwnershipTransaction.objects.get(land_parcel=parcel)
        self.assertEqual(tx.seller_name, "Ravi Kumar")
        self.assertEqual(tx.buyer_name, "Priya Patel")
        self.assertEqual(tx.document_hash, "mockdocumenthash1234567890")
        self.assertEqual(tx.registrar_id, "REG-OFFICER-01")

        # Verify LedgerEntry anchored
        ledger = LedgerEntry.objects.get(content_hash="mockdocumenthash1234567890")
        self.assertEqual(ledger.owner_name, "Priya Patel")
        self.assertEqual(ledger.seller_name, "Ravi Kumar")
        self.assertEqual(ledger.registrar_id, "REG-OFFICER-01")

    def test_provenance_explorer_endpoint(self):
        # Pre-seed parcel and an approved transaction
        parcel = LandParcel.objects.create(
            survey_number="SN-45",
            village="Gokula",
            land_area="2 Acres"
        )
        OwnershipTransaction.objects.create(
            land_parcel=parcel,
            seller_name="Ravi Kumar",
            buyer_name="Priya Patel",
            document_hash="txhash1",
            previous_transaction_hash="0"*64,
            status="approved"
        )

        # Retrieve provenance chain
        url = reverse("provenance-chain", kwargs={"survey_number": "SN-45"})
        response = self.client.get(url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        data = response.json()
        
        self.assertEqual(data["survey_number"], "SN-45")
        self.assertEqual(data["current_owner"], "Priya Patel")
        self.assertEqual(data["total_transfers"], 1)
        self.assertEqual(len(data["history"]), 2) # Genesis block + 1 Transfer
        self.assertEqual(data["history"][0]["type"], "genesis")
        self.assertEqual(data["history"][1]["type"], "transfer")

import os
import tempfile
from unittest.mock import MagicMock
from django.test import TestCase
from django.core.files.uploadedfile import SimpleUploadedFile
from verification.models import TrustedDocument
from verification.services.duplicate import DuplicateOwnershipDetector
from verification.services.fraud import FraudDetector
from verification.services.boundary import BoundaryVerifier
from verification.services.training import KnowledgeBaseTrainer
from verification.services.ledger import LocalChainLedger


class AIServicesTests(TestCase):
    def setUp(self):
        # Create a trusted document to seed the duplicate detection and autoencoder database
        self.document_bytes = b"%PDF-1.4\nsample trusted document bytes"
        self.td = TrustedDocument.objects.create(
            document_type="rtc",
            source_file=SimpleUploadedFile("trusted.pdf", self.document_bytes, "application/pdf"),
            owner_name="Ramesh Gowda",
            survey_number="45",
            village="Mandya",
            land_area="3 Acres",
            is_active=True
        )

    def test_duplicate_ownership_detector_exact_match(self):
        detector = DuplicateOwnershipDetector()
        # Searching for the exact name should find the candidate
        result = detector.detect(fields={"owner_name": "Ramesh Gowda"})
        self.assertEqual(result["status"], "completed")
        self.assertTrue(result["detected"])
        self.assertGreaterEqual(len(result["matches"]), 1)
        self.assertEqual(result["matches"][0]["owner_name"], "Ramesh Gowda")

    def test_duplicate_ownership_detector_no_match(self):
        detector = DuplicateOwnershipDetector()
        # Searching for a totally different name should return false/empty matches
        result = detector.detect(fields={"owner_name": "John Doe"})
        self.assertEqual(result["status"], "completed")
        self.assertFalse(result["detected"])

    def test_autoencoder_fraud_detector_normal(self):
        detector = FraudDetector()
        
        fields = {
            "owner_name": "Ramesh Gowda",
            "survey_number": "45",
            "village": "Mandya",
            "land_area": "3 Acres",
            "taluk": "",
            "district": "",
            "mutation_number": "",
            "registration_number": ""
        }
        comparisons = {
            "owner_name": {"score": 1.0},
            "survey_number": {"score": 1.0},
            "village": {"score": 1.0},
            "land_area": {"score": 1.0},
        }

        result = detector.assess(fields, self.td, comparisons)
        
        self.assertEqual(result["status"], "completed")
        self.assertEqual(result["level"], "low")
        self.assertLess(result["score"], 0.3)
        self.assertTrue(result["model_trained"])

    def test_autoencoder_fraud_detector_anomalous(self):
        detector = FraudDetector()
        
        fields = {
            "owner_name": "Different Name",
            "survey_number": "99",
            "village": "Different Village",
            "land_area": "10 Acres",
            "taluk": "Some Taluk",
            "district": "Some District",
            "mutation_number": "M123",
            "registration_number": "R456",
        }
        comparisons = {
            "owner_name": {"score": 0.0},
            "survey_number": {"score": 0.0},
            "village": {"score": 0.0},
            "land_area": {"score": 0.0},
        }

        result = detector.assess(fields, self.td, comparisons)
        
        self.assertEqual(result["status"], "completed")
        # Should be classified as medium or high risk due to reconstruction anomaly and mismatch signals
        self.assertIn(result["level"], ("medium", "high"))
        self.assertGreaterEqual(result["score"], 0.3)
        self.assertTrue(any(sig["code"] == "autoencoder_anomaly" for sig in result["signals"]))

    def test_boundary_verifier_not_applicable(self):
        verifier = BoundaryVerifier()
        # If document type is rtc, it should be not applicable
        result = verifier.verify("rtc", "some_path.png")
        self.assertEqual(result["status"], "not_applicable")
        self.assertIsNone(result["matched"])

    def test_boundary_verifier_yolo_not_configured(self):
        verifier = BoundaryVerifier(weights_path="nonexistent_model.pt")
        # If file is not present, it should skip execution cleanly
        result = verifier.verify("survey_sketch", "some_path.png", self.td)
        self.assertEqual(result["status"], "not_run")
        self.assertIn("YOLO weights not found", result["reason"])

    def test_trainer_builds_embedding_index_for_trusted_documents(self):
        trainer = KnowledgeBaseTrainer()
        artifact = trainer.train_from_documents([self.td], persist=False)
        self.assertTrue(artifact["ready"])
        self.assertEqual(artifact["document_count"], 1)
        self.assertGreaterEqual(artifact["embedding_dim"], 1)

    def test_local_chain_ledger_creates_verifiable_entries(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            ledger = LocalChainLedger(storage_path=os.path.join(tmpdir, "ledger.jsonl"))
            entry = ledger.anchor("hash-123", "125", "Ramesh Gowda")
            self.assertEqual(entry.content_hash, "hash-123")
            self.assertTrue(os.path.exists(os.path.join(tmpdir, "ledger.jsonl")))
            self.assertEqual(ledger.lookup("hash-123").transaction_id, entry.transaction_id)

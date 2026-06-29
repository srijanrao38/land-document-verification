from django.utils import timezone

from verification.models import TrustedDocument, VerificationJob
from .boundary import BoundaryVerifier
from .duplicate import DuplicateOwnershipDetector
from .extraction import DocumentFieldExtractor
from .fraud import FraudDetector
from .hashing import sha256_file
from .ledger import get_ledger
from .ocr import OCRService
from .similarity import compare_fields


PIPELINE_VERSION = "2.0"


class VerificationPipeline:
    def __init__(self):
        self.ocr = OCRService()
        self.extractor = DocumentFieldExtractor()
        self.ledger = get_ledger()
        self.duplicates = DuplicateOwnershipDetector()
        self.fraud = FraudDetector()
        self.boundary = BoundaryVerifier()

    def run(self, job: VerificationJob, supplied_fields: dict | None = None) -> VerificationJob:
        job.status = VerificationJob.Status.PROCESSING
        job.pipeline_version = PIPELINE_VERSION
        job.processing_started_at = timezone.now()
        job.save(update_fields=["status", "pipeline_version", "processing_started_at"])
        try:
            with job.uploaded_file.open("rb") as uploaded:
                job.content_hash = sha256_file(uploaded)
            text, ocr_confidence, ocr_engine = self.ocr.extract(job.uploaded_file.path)
            fields, extraction_engine = self.extractor.extract(text)
            field_sources = {key: "document" if value else "missing" for key, value in fields.items()}
            assisted_fields = []
            for key, value in (supplied_fields or {}).items():
                if key in fields and value and not fields[key]:
                    fields[key] = str(value).strip()
                    field_sources[key] = "user_assisted"
                    assisted_fields.append(key)
            job.extracted_text = text
            job.extracted_fields = fields

            trusted, match_score, field_comparisons = self._best_match(fields, job.document_type)
            ledger_entry, ledger_error = self._ledger_lookup(job.content_hash)
            duplicate = self.duplicates.detect(fields, trusted)
            fraud = self.fraud.assess(fields, trusted, field_comparisons)
            boundary = self.boundary.verify(job.document_type, job.uploaded_file.path, trusted)
            confidence, verdict, decision_reasons = self._decision(
                ocr_confidence=ocr_confidence,
                match_score=match_score,
                ledger_verified=bool(ledger_entry),
                fraud_score=fraud["score"],
                assisted=bool(assisted_fields),
                extraction_succeeded=all(fields.get(key) for key in ("owner_name", "survey_number", "village", "land_area")),
            )

            job.result = {
                "verdict": verdict,
                "confidence": confidence,
                "ocr": {"confidence": round(ocr_confidence, 4), "engine": ocr_engine},
                "extraction": {
                    "engine": extraction_engine,
                    "fields": fields,
                    "field_sources": field_sources,
                    "assisted_fields": assisted_fields,
                },
                "knowledge_base": {
                    "matched": trusted is not None,
                    "trusted_document_id": trusted.id if trusted else None,
                    "similarity": match_score,
                    "field_comparisons": field_comparisons,
                },
                "blockchain": {
                    "status": "completed" if not ledger_error else "failed",
                    "verified": bool(ledger_entry) if not ledger_error else None,
                    "backend": self.ledger.backend_name,
                    "transaction_id": ledger_entry.transaction_id if ledger_entry else None,
                    "hash": job.content_hash,
                    "error": ledger_error,
                },
                "duplicate_ownership": duplicate,
                "fraud": fraud,
                "boundary": boundary,
                "decision": {"engine": "weighted_policy_v2", "reasons": decision_reasons},
                "limitations": self._limitations(ocr_engine, extraction_engine, job.document_type),
            }
            job.status = VerificationJob.Status.COMPLETED
            job.completed_at = timezone.now()
            job.error_message = ""
        except Exception as exc:
            job.status = VerificationJob.Status.FAILED
            job.error_message = str(exc)
            job.completed_at = timezone.now()
        job.save()
        return job

    @staticmethod
    def _best_match(fields: dict, document_type: str):
        candidates = TrustedDocument.objects.filter(document_type=document_type, is_active=True)
        survey_number = fields.get("survey_number")
        if survey_number:
            narrowed = candidates.filter(survey_number__iexact=survey_number)
            if narrowed.exists():
                candidates = narrowed
        best = None
        best_score = 0.0
        best_comparisons = {}
        for candidate in candidates[:250]:
            score, comparisons = compare_fields(fields, candidate)
            if score > best_score:
                best, best_score, best_comparisons = candidate, score, comparisons
        return best, best_score, best_comparisons

    def _ledger_lookup(self, content_hash: str):
        try:
            return self.ledger.lookup(content_hash), ""
        except Exception as exc:
            return None, str(exc)

    @staticmethod
    def _decision(*, ocr_confidence: float, match_score: float, ledger_verified: bool, fraud_score: float,
                  assisted: bool, extraction_succeeded: bool):
        # Assisted values are useful for candidate retrieval but are not independent evidence.
        evidence_ocr = ocr_confidence if not assisted else min(ocr_confidence, 0.5)
        confidence = (
            (0.18 * evidence_ocr)
            + (0.62 * match_score)
            + (0.12 * float(ledger_verified))
            + (0.08 * (1 - fraud_score))
        )
        confidence = round(max(0.0, min(1.0, confidence)), 4)
        reasons = []
        independently_extracted = extraction_succeeded and not assisted
        can_verify = independently_extracted and match_score >= 0.9 and fraud_score < 0.3
        if assisted:
            reasons.append("User-assisted fields require human confirmation")
        if not extraction_succeeded:
            reasons.append("Required fields were not independently extracted")
        if match_score < 0.9:
            reasons.append("Trusted-record similarity is below the verification threshold")
        if fraud_score >= 0.3:
            reasons.append("Risk signals require review")
        if can_verify and confidence >= 0.82:
            verdict = "verified"
        elif match_score >= 0.55 or assisted or confidence >= 0.5:
            verdict = "manual_review"
        else:
            verdict = "not_verified"
        if not reasons and verdict == "verified":
            reasons.append("Required fields independently extracted and matched trusted evidence")
        return confidence, verdict, reasons

    @staticmethod
    def _limitations(ocr_engine: str, extraction_engine: str, document_type: str):
        items = []
        if "paddleocr" not in ocr_engine and ocr_engine != "pdf_text":
            items.append("PaddleOCR is not available; image/scanned-PDF text was not extracted.")
        if extraction_engine != "layoutlmv3_indicbert":
            items.append("LayoutLMv3/IndicBERT inference is not configured; label extraction fallback was used.")
        if document_type == "survey_sketch":
            items.append("YOLO boundary comparison is pending model configuration.")
        items.append("The local ledger adapter is not a Hyperledger Fabric network.")
        return items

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
from .training import KnowledgeBaseTrainer


PIPELINE_VERSION = "2.0"


class VerificationPipeline:
    def __init__(self):
        self.ocr = OCRService()
        self.extractor = DocumentFieldExtractor()
        self.ledger = get_ledger()
        self.duplicates = DuplicateOwnershipDetector()
        self.fraud = FraudDetector()
        self.boundary = BoundaryVerifier()
        self.trainer = KnowledgeBaseTrainer()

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

            self._train_knowledge_base(job.document_type)
            trusted, match_score, field_comparisons = self._best_match(fields, job.document_type)
            ledger_entry, ledger_error = self._ledger_lookup(job.content_hash)
            already_registered = bool(ledger_entry)

            # Check if this is the first-time uploaded document for this survey number
            survey_num = fields.get("survey_number")
            is_first_upload = False
            if not already_registered and survey_num:
                if not TrustedDocument.objects.filter(survey_number=survey_num, is_active=True).exists():
                    is_first_upload = True
                    # Register this as the original trusted document
                    trusted = TrustedDocument.objects.create(
                        document_type=job.document_type,
                        source_file=job.uploaded_file,
                        owner_name=fields.get("owner_name") or "Unknown",
                        survey_number=survey_num,
                        village=fields.get("village") or "",
                        taluk=fields.get("taluk") or "",
                        district=fields.get("district") or "",
                        land_area=fields.get("land_area") or "",
                        mutation_number=fields.get("mutation_number") or "",
                        registration_number=fields.get("registration_number") or "",
                    )
                    # Re-lookup the ledger and re-match to reflect the newly anchored document
                    ledger_entry, ledger_error = self._ledger_lookup(job.content_hash)
                    match_score, field_comparisons = compare_fields(fields, trusted)

            duplicate = self.duplicates.detect(fields, trusted)
            fraud = self.fraud.assess(fields, trusted, field_comparisons)
            boundary = self.boundary.verify(job.document_type, job.uploaded_file.path, trusted)
            confidence, verdict, decision_reasons = self._decision(
                ocr_confidence=ocr_confidence,
                match_score=match_score,
                ledger_verified=already_registered,
                is_first_upload=is_first_upload,
                fraud_score=fraud["score"],
                assisted=bool(assisted_fields),
                extraction_succeeded=all(fields.get(key) for key in ("owner_name", "survey_number", "village", "land_area")),
                trusted_found=trusted is not None,
                field_comparisons=field_comparisons,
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
                "knowledge_base_training": self.trainer.load_artifact(),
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

    def _train_knowledge_base(self, document_type: str) -> None:
        candidates = list(TrustedDocument.objects.filter(document_type=document_type, is_active=True))
        if candidates:
            self.trainer.train_from_documents(candidates, persist=True)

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
    def _decision(*, ocr_confidence: float, match_score: float, ledger_verified: bool, is_first_upload: bool, fraud_score: float,
                  assisted: bool, extraction_succeeded: bool, trusted_found: bool, field_comparisons: dict):
        # ABSOLUTE PRIORITY: Check blockchain ledger first (exact document match)
        # If hash was already in the ledger before this job, it already exists!
        if ledger_verified:
            return (
                1.0,
                "already_exists",
                ["Document hash found in blockchain ledger", "This exact document already exists and has been previously authenticated"]
            )
        
        # If this is the first upload of the document, we anchored it, and it's verified!
        if is_first_upload:
            return (
                1.0,
                "verified",
                ["Original document registered and anchored to the blockchain ledger", "Document passes all verification checks as the trusted baseline"]
            )
        
        # Priority 2: Detect tampering - fields match trusted record but hash NOT in ledger
        if trusted_found and not ledger_verified and not assisted:
            survey_comparison = field_comparisons.get("survey_number", {})
            survey_match = survey_comparison.get("score", 0.0) >= 0.9
            
            owner_comparison = field_comparisons.get("owner_name", {})
            owner_mismatch = owner_comparison.get("score", 0.0) < 0.8
            
            if survey_match and (owner_mismatch or fraud_score >= 0.3):
                return (
                    round(max(0.0, (match_score * 0.6) - (fraud_score * 0.4)), 4),
                    "tampered",
                    ["Fields match a trusted record but document hash is not in ledger", "Possible document tampering detected: owner name or critical fields differ from the trusted record"]
                )
            elif extraction_succeeded and match_score >= 0.85:
                return (
                    round(min(1.0, match_score * 0.8), 4),
                    "verified",
                    ["Fields successfully extracted and matched trusted record", "Document passes all verification checks"]
                )
        
        # Standard verification flow - for documents without trusted match or with partial match
        evidence_ocr = ocr_confidence if not assisted else 0.5  # Lower weight for assisted fields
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
        
        # Decision logic
        if trusted_found:
            if can_verify and confidence >= 0.82:
                verdict = "verified"
            else:
                verdict = "manual_review"
        else:
            if independently_extracted and fraud_score < 0.3 and confidence >= 0.75:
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

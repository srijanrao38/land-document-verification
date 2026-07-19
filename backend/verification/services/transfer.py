import os
import uuid
from django.utils import timezone
from verification.models import LandParcel, OwnershipTransaction, TransferRequest, TrustedDocument
from .hashing import sha256_file
from .ocr import OCRService
from .extraction import DocumentFieldExtractor
from .fraud import FraudDetector
from .similarity import compare_fields


class TransferPipeline:
    def __init__(self):
        self.ocr = OCRService()
        self.extractor = DocumentFieldExtractor()
        self.fraud = FraudDetector()

    def run(self, request: TransferRequest) -> TransferRequest:
        request.status = TransferRequest.Status.PENDING_VERIFICATION
        request.save(update_fields=["status"])

        try:
            # 1. Compute file SHA-256 hash
            with request.uploaded_file.open("rb") as f:
                request.content_hash = sha256_file(f)
            request.save(update_fields=["content_hash"])

            # 2. Extract text and fields
            text, ocr_confidence, ocr_engine = self.ocr.extract(request.uploaded_file.path)
            fields, extraction_engine = self.extractor.extract(text)

            # Ensure fields has survey_number/seller_name if not already populated
            if not fields.get("survey_number"):
                fields["survey_number"] = request.survey_number
            if not fields.get("owner_name"):
                fields["owner_name"] = request.seller_name
            if not fields.get("buyer_name"):
                fields["buyer_name"] = request.buyer_name

            extracted_survey = fields["survey_number"]
            extracted_seller = fields["owner_name"]
            extracted_buyer = fields["buyer_name"]

            # 3. Ownership Eligibility Verification
            survey_number = request.survey_number or extracted_survey
            parcel = LandParcel.objects.filter(survey_number=survey_number).first()
            genesis_doc = TrustedDocument.objects.filter(survey_number=survey_number).order_by("created_at").first()

            if not parcel and genesis_doc:
                # Initialize LandParcel from genesis document
                parcel = LandParcel.objects.create(
                    survey_number=survey_number,
                    village=genesis_doc.village,
                    taluk=genesis_doc.taluk,
                    district=genesis_doc.district,
                    land_area=genesis_doc.land_area
                )

            current_owner = None
            if parcel:
                # Query relational database for latest approved transaction
                latest_tx = OwnershipTransaction.objects.filter(
                    land_parcel=parcel,
                    status="approved"
                ).order_by("-timestamp").first()

                if latest_tx:
                    current_owner = latest_tx.buyer_name
                elif genesis_doc:
                    current_owner = genesis_doc.owner_name
            elif genesis_doc:
                current_owner = genesis_doc.owner_name

            # If no genesis doc and no parcel exist, we cannot proceed
            if not current_owner:
                raise ValueError(f"No genesis record or active land parcel found for Survey Number {survey_number}.")

            # Validate seller name matches resolved current owner
            seller_name_cleaned = request.seller_name.lower().strip()
            current_owner_cleaned = current_owner.lower().strip()

            eligibility_passed = (seller_name_cleaned == current_owner_cleaned)

            # Run fraud/anomaly checks
            if genesis_doc:
                match_score, field_comparisons = compare_fields(fields, genesis_doc)
                fraud_result = self.fraud.assess(fields, genesis_doc, field_comparisons)
            else:
                match_score = 1.0
                field_comparisons = {}
                fraud_result = {"score": 0.0, "anomalies": []}

            verification_score = round(match_score * 100, 2)
            fraud_score = round(fraud_result.get("score", 0.0) * 100, 2)

            result = {
                "ocr_confidence": ocr_confidence,
                "ocr_engine": ocr_engine,
                "extracted_fields": fields,
                "verification_score": verification_score,
                "fraud_score": fraud_score,
                "fraud_anomalies": fraud_result.get("anomalies", []),
                "current_owner": current_owner,
                "seller_matched": eligibility_passed,
                "eligibility_verified": eligibility_passed,
            }

            request.verification_result = result

            if not eligibility_passed:
                request.status = TransferRequest.Status.REJECTED
                request.registrar_notes = f"Ownership Eligibility Verification failed. Seller name on deed '{request.seller_name}' does not match registered current owner '{current_owner}'."
                request.completed_at = timezone.now()
            else:
                request.status = TransferRequest.Status.PENDING_REGISTRAR_APPROVAL

        except Exception as exc:
            request.status = TransferRequest.Status.REJECTED
            request.verification_result = {
                "error": str(exc)
            }
            request.registrar_notes = f"Validation exception: {str(exc)}"
            request.completed_at = timezone.now()

        request.save(update_fields=["status", "verification_result", "registrar_notes", "completed_at"])
        return request

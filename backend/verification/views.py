from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from django.db import transaction
from django.utils import timezone
from rest_framework import generics, status
from rest_framework.permissions import AllowAny, IsAdminUser
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from .models import (
    TrustedDocument, VerificationJob, LandParcel,
    OwnershipTransaction, TransferRequest
)
from .permissions import CanAccessVerification
from .services.capabilities import runtime_capabilities
from .services.pipeline import VerificationPipeline
from .serializers import (
    TrustedDocumentSerializer,
    VerificationCreateSerializer,
    VerificationJobSerializer,
    TransferRequestSerializer,
    TransferRequestCreateSerializer,
    OwnershipTransactionSerializer,
)


class HealthView(APIView):
    permission_classes = [AllowAny]
    def get(self, request):
        return Response({"status": "ok", "service": "land-document-verification"})


class CapabilitiesView(APIView):
    permission_classes = [AllowAny]
    def get(self, request):
        return Response(runtime_capabilities())


class TrustedDocumentListCreateView(generics.ListCreateAPIView):
    queryset = TrustedDocument.objects.all().order_by("-created_at")
    serializer_class = TrustedDocumentSerializer
    permission_classes = [IsAdminUser]


class VerificationListCreateView(generics.CreateAPIView):
    queryset = VerificationJob.objects.none()
    serializer_class = VerificationCreateSerializer
    authentication_classes = []
    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "verification_upload"

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        job = serializer.save()
        output = VerificationJobSerializer(job, context=self.get_serializer_context())
        return Response(output.data, status=status.HTTP_201_CREATED)


class VerificationDetailView(generics.RetrieveAPIView):
    queryset = VerificationJob.objects.all()
    serializer_class = VerificationJobSerializer
    permission_classes = [CanAccessVerification]


class VerificationReportView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    def get(self, request, pk):
        job = get_object_or_404(VerificationJob, pk=pk)
        if job.status != VerificationJob.Status.COMPLETED:
            return Response({"detail": "Report is available after verification completes."}, status=409)
        try:
            from .reports import build_verification_report
        except ImportError:
            return Response({"detail": "PDF runtime is not installed. Install backend requirements."}, status=503)

        pdf_bytes = build_verification_report(job)
        response = HttpResponse(pdf_bytes, content_type="application/pdf")
        disposition_type = "inline" if request.GET.get("inline") == "true" else "attachment"
        response["Content-Disposition"] = f'{disposition_type}; filename="verification-report-{job.id}.pdf"'
        return response


class VerificationRetryView(APIView):
    authentication_classes = []
    permission_classes = [CanAccessVerification]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "verification_upload"
    def post(self, request, pk):
        job = get_object_or_404(VerificationJob, pk=pk)
        self.check_object_permissions(request, job)
        if job.status == VerificationJob.Status.PROCESSING:
            return Response({"detail": "Verification is already processing."}, status=409)
        job = VerificationPipeline().run(job, request.data.get("input_fields") or {})
        return Response(VerificationJobSerializer(job, context={"request": request}).data)


class TransferRequestListCreateView(generics.ListCreateAPIView):
    queryset = TransferRequest.objects.all().order_by("-created_at")
    authentication_classes = []
    permission_classes = [AllowAny]
    pagination_class = None

    def get_serializer_class(self):
        if self.request.method == "POST":
            return TransferRequestCreateSerializer
        return TransferRequestSerializer

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        transfer_request = serializer.save()
        output = TransferRequestSerializer(transfer_request, context=self.get_serializer_context())
        return Response(output.data, status=status.HTTP_201_CREATED)


class TransferRequestDetailView(generics.RetrieveAPIView):
    queryset = TransferRequest.objects.all()
    serializer_class = TransferRequestSerializer
    authentication_classes = []
    permission_classes = [AllowAny]


class TransferRequestApproveView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    @transaction.atomic
    def post(self, request, pk):
        transfer_request = get_object_or_404(TransferRequest, pk=pk)
        if transfer_request.status != TransferRequest.Status.PENDING_REGISTRAR_APPROVAL:
            return Response(
                {"detail": f"Cannot approve request in '{transfer_request.status}' status."},
                status=status.HTTP_409_CONFLICT
            )

        notes = request.data.get("registrar_notes", "")
        registrar_id = request.data.get("registrar_id", "REG-01")

        # 1. Fetch or create LandParcel
        parcel, _ = LandParcel.objects.get_or_create(
            survey_number=transfer_request.survey_number,
            defaults={
                "village": transfer_request.verification_result.get("extracted_fields", {}).get("village") or "Unknown",
                "land_area": transfer_request.verification_result.get("extracted_fields", {}).get("land_area") or "Unknown",
            }
        )

        # Get previous transaction hash if any
        latest_tx = OwnershipTransaction.objects.filter(
            land_parcel=parcel,
            status="approved"
        ).order_by("-timestamp").first()
        prev_hash = latest_tx.document_hash if latest_tx else "0" * 64

        # 2. Commit OwnershipTransaction to DB
        tx = OwnershipTransaction.objects.create(
            land_parcel=parcel,
            seller_name=transfer_request.seller_name,
            buyer_name=transfer_request.buyer_name,
            document_hash=transfer_request.content_hash,
            previous_transaction_hash=prev_hash,
            verification_score=transfer_request.verification_result.get("verification_score", 100.0),
            fraud_score=transfer_request.verification_result.get("fraud_score", 0.0),
            registrar_id=registrar_id,
            status="approved",
        )

        # 3. Anchor to blockchain ledger
        from .services.ledger import get_ledger
        get_ledger().anchor(
            content_hash=transfer_request.content_hash,
            survey_number=transfer_request.survey_number,
            owner_name=transfer_request.buyer_name,
            seller_name=transfer_request.seller_name,
            previous_block_hash=prev_hash,
            registrar_id=registrar_id,
            verification_status="approved",
        )

        # 4. Update transfer request status
        transfer_request.status = TransferRequest.Status.APPROVED
        transfer_request.registrar_notes = notes
        transfer_request.completed_at = timezone.now()
        transfer_request.save()

        return Response(TransferRequestSerializer(transfer_request).data)


class TransferRequestRejectView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    def post(self, request, pk):
        transfer_request = get_object_or_404(TransferRequest, pk=pk)
        if transfer_request.status not in (
            TransferRequest.Status.PENDING_REGISTRAR_APPROVAL,
            TransferRequest.Status.PENDING_VERIFICATION
        ):
            return Response(
                {"detail": f"Cannot reject request in '{transfer_request.status}' status."},
                status=status.HTTP_409_CONFLICT
            )

        notes = request.data.get("registrar_notes", "")
        transfer_request.status = TransferRequest.Status.REJECTED
        transfer_request.registrar_notes = notes
        transfer_request.completed_at = timezone.now()
        transfer_request.save()

        return Response(TransferRequestSerializer(transfer_request).data)


class TransferRequestReportView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    def get(self, request, pk):
        transfer_request = get_object_or_404(TransferRequest, pk=pk)
        if transfer_request.status not in (TransferRequest.Status.APPROVED, TransferRequest.Status.REJECTED):
            return Response({"detail": "Report is available after decision is made."}, status=409)

        from .transfer_reports import build_ownership_transfer_verification_report
        pdf_data = build_ownership_transfer_verification_report(transfer_request)
        response = HttpResponse(pdf_data, content_type="application/pdf")
        safe_survey = str(transfer_request.survey_number).replace("/", "_").replace("\\", "_")
        disposition_type = "inline" if request.GET.get("inline") == "true" else "attachment"
        response["Content-Disposition"] = f'{disposition_type}; filename="transfer-report-{safe_survey}.pdf"'
        return response


class ProvenanceChainView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    def get(self, request, survey_number):
        parcel = LandParcel.objects.filter(survey_number=survey_number).first()
        genesis_doc = TrustedDocument.objects.filter(survey_number=survey_number).order_by("created_at").first()

        if not parcel and genesis_doc:
            parcel = LandParcel.objects.create(
                survey_number=survey_number,
                village=genesis_doc.village,
                taluk=genesis_doc.taluk,
                district=genesis_doc.district,
                land_area=genesis_doc.land_area
            )

        from .models import LedgerEntry
        blocks = LedgerEntry.objects.filter(survey_number=survey_number).order_by("created_at")
        txs = OwnershipTransaction.objects.filter(land_parcel=parcel, status="approved").order_by("timestamp") if parcel else OwnershipTransaction.objects.none()

        current_owner = genesis_doc.owner_name if genesis_doc else "Unknown"
        if txs.exists():
            current_owner = txs.last().buyer_name
        elif blocks.exists():
            current_owner = blocks.last().owner_name

        total_transfers = txs.count()

        history = []
        if genesis_doc:
            genesis_ledger = LedgerEntry.objects.filter(content_hash=genesis_doc.content_hash).first()
            history.append({
                "type": "genesis",
                "owner_name": genesis_doc.owner_name,
                "seller_name": "N/A (Genesis)",
                "buyer_name": genesis_doc.owner_name,
                "survey_number": survey_number,
                "timestamp": genesis_doc.created_at,
                "document_hash": genesis_doc.content_hash,
                "blockchain_hash": genesis_ledger.transaction_id if genesis_ledger else "genesis-local-hash",
                "verification_score": 100.0,
                "fraud_score": 0.0,
                "registrar_approval_status": "approved",
                "registrar_id": "System",
            })

        for tx in txs:
            block = blocks.filter(content_hash=tx.document_hash).first()
            history.append({
                "type": "transfer",
                "owner_name": tx.buyer_name,
                "seller_name": tx.seller_name,
                "buyer_name": tx.buyer_name,
                "survey_number": survey_number,
                "timestamp": tx.timestamp,
                "document_hash": tx.document_hash,
                "blockchain_hash": block.transaction_id if block else "pending-blockchain-anchor",
                "verification_score": tx.verification_score,
                "fraud_score": tx.fraud_score,
                "registrar_approval_status": tx.status,
                "registrar_id": tx.registrar_id,
            })

        return Response({
            "survey_number": survey_number,
            "current_owner": current_owner,
            "total_transfers": total_transfers,
            "parcel_details": {
                "village": parcel.village if parcel else (genesis_doc.village if genesis_doc else ""),
                "taluk": parcel.taluk if parcel else (genesis_doc.taluk if genesis_doc else ""),
                "district": parcel.district if parcel else (genesis_doc.district if genesis_doc else ""),
                "land_area": parcel.land_area if parcel else (genesis_doc.land_area if genesis_doc else ""),
            },
            "history": history
        })

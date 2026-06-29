from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from rest_framework import generics, status
from rest_framework.permissions import AllowAny, IsAdminUser
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from .models import TrustedDocument, VerificationJob
from .permissions import CanAccessVerification
from .services.capabilities import runtime_capabilities
from .services.pipeline import VerificationPipeline
from .serializers import (
    TrustedDocumentSerializer,
    VerificationCreateSerializer,
    VerificationJobSerializer,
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
    permission_classes = [CanAccessVerification]
    def get(self, request, pk):
        job = get_object_or_404(VerificationJob, pk=pk)
        self.check_object_permissions(request, job)
        if job.status != VerificationJob.Status.COMPLETED:
            return Response({"detail": "Report is available after verification completes."}, status=409)
        try:
            from .reports import build_verification_report
        except ImportError:
            return Response({"detail": "PDF runtime is not installed. Install backend requirements."}, status=503)
        response = HttpResponse(build_verification_report(job), content_type="application/pdf")
        response["Content-Disposition"] = f'attachment; filename="verification-{job.id}.pdf"'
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

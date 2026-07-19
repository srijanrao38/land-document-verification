from django.urls import path
from .views import (
    HealthView,
    CapabilitiesView,
    TrustedDocumentListCreateView,
    VerificationDetailView,
    VerificationListCreateView,
    VerificationReportView,
    VerificationRetryView,
    TransferRequestListCreateView,
    TransferRequestDetailView,
    TransferRequestApproveView,
    TransferRequestRejectView,
    TransferRequestReportView,
    ProvenanceChainView,
)

urlpatterns = [
    path("health/", HealthView.as_view(), name="health"),
    path("capabilities/", CapabilitiesView.as_view(), name="capabilities"),
    path("trusted-documents/", TrustedDocumentListCreateView.as_view(), name="trusted-documents"),
    path("verifications/", VerificationListCreateView.as_view(), name="verifications"),
    path("verifications/<uuid:pk>/", VerificationDetailView.as_view(), name="verification-detail"),
    path("verifications/<uuid:pk>/report/", VerificationReportView.as_view(), name="verification-report"),
    path("verifications/<uuid:pk>/retry/", VerificationRetryView.as_view(), name="verification-retry"),
    
    path("transfers/", TransferRequestListCreateView.as_view(), name="transfers"),
    path("transfers/<uuid:pk>/", TransferRequestDetailView.as_view(), name="transfer-detail"),
    path("transfers/<uuid:pk>/approve/", TransferRequestApproveView.as_view(), name="transfer-approve"),
    path("transfers/<uuid:pk>/reject/", TransferRequestRejectView.as_view(), name="transfer-reject"),
    path("transfers/<uuid:pk>/report/", TransferRequestReportView.as_view(), name="transfer-report"),
    path("provenance/<path:survey_number>/", ProvenanceChainView.as_view(), name="provenance-chain"),
]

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
from .auth_views import RegisterView, LoginView, MeView

urlpatterns = [
    # Auth endpoints
    path("auth/register/", RegisterView.as_view(), name="auth-register"),
    path("auth/login/", LoginView.as_view(), name="auth-login"),
    path("auth/me/", MeView.as_view(), name="auth-me"),

    # Application endpoints
    path("health/", HealthView.as_view(), name="health"),
    path("capabilities/", CapabilitiesView.as_view(), name="capabilities"),
    path("trusted-documents/", TrustedDocumentListCreateView.as_view(), name="trusted-documents"),
    path("verifications/", VerificationListCreateView.as_view(), name="verifications"),
    path("verifications/<uuid:pk>/", VerificationDetailView.as_view(), name="verification-detail"),
    path("verifications/<uuid:pk>/report/", VerificationReportView.as_view(), name="verification-report"),
    path("verifications/<uuid:pk>/report.pdf", VerificationReportView.as_view(), name="verification-report-pdf"),
    path("verifications/<uuid:pk>/retry/", VerificationRetryView.as_view(), name="verification-retry"),
    
    path("transfers/", TransferRequestListCreateView.as_view(), name="transfers"),
    path("transfers/<uuid:pk>/", TransferRequestDetailView.as_view(), name="transfer-detail"),
    path("transfers/<uuid:pk>/approve/", TransferRequestApproveView.as_view(), name="transfer-approve"),
    path("transfers/<uuid:pk>/reject/", TransferRequestRejectView.as_view(), name="transfer-reject"),
    path("transfers/<uuid:pk>/report/", TransferRequestReportView.as_view(), name="transfer-report"),
    path("transfers/<uuid:pk>/report.pdf", TransferRequestReportView.as_view(), name="transfer-report-pdf"),
    path("provenance/<path:survey_number>/", ProvenanceChainView.as_view(), name="provenance-chain"),
]

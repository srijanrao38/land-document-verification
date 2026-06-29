from django.urls import path
from .views import (
    HealthView,
    CapabilitiesView,
    TrustedDocumentListCreateView,
    VerificationDetailView,
    VerificationListCreateView,
    VerificationReportView,
    VerificationRetryView,
)


urlpatterns = [
    path("health/", HealthView.as_view(), name="health"),
    path("capabilities/", CapabilitiesView.as_view(), name="capabilities"),
    path("trusted-documents/", TrustedDocumentListCreateView.as_view(), name="trusted-documents"),
    path("verifications/", VerificationListCreateView.as_view(), name="verifications"),
    path("verifications/<uuid:pk>/", VerificationDetailView.as_view(), name="verification-detail"),
    path("verifications/<uuid:pk>/report/", VerificationReportView.as_view(), name="verification-report"),
    path("verifications/<uuid:pk>/retry/", VerificationRetryView.as_view(), name="verification-retry"),
]

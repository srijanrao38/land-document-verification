"""
End-to-end ownership transfer test using the Ramlal Godara sale deed.
This script:
  1. Creates a TransferRequest via the API
  2. Runs the AI verification pipeline
  3. Approves the transfer as Registrar
  4. Queries the provenance chain
"""
import os, sys, json
from pathlib import Path

sys.path.insert(0, str(Path("d:/land-doc/backend").resolve()))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

import django
django.setup()

from django.test import RequestFactory
from django.core.files.uploadedfile import SimpleUploadedFile
from verification.models import TransferRequest, OwnershipTransaction, TrustedDocument, LandParcel
from verification.services.transfer import TransferPipeline
from verification.views import TransferRequestApproveView

# The sale deed PDF
PDF_PATH = Path(r"C:\Users\SRIJAN S RAO\.gemini\antigravity\brain\73a8b922-456b-40e2-8afc-4232d563a9b6\artifacts\sale_deed_ramlal.pdf")

def main():
    print("=" * 60)
    print("END-TO-END OWNERSHIP TRANSFER PIPELINE")
    print("=" * 60)

    # Verify genesis document exists
    genesis = TrustedDocument.objects.filter(survey_number="232").first()
    if not genesis:
        print("ERROR: No genesis TrustedDocument for survey 232. Run seed_ramlal_deed.py first.")
        return
    print(f"\n[1] Genesis Document Found:")
    print(f"    Survey Number: {genesis.survey_number}")
    print(f"    Owner: {genesis.owner_name}")
    print(f"    Village: {genesis.village}")

    # Step 1: Create Transfer Request
    print(f"\n[2] Creating Transfer Request...")
    with open(PDF_PATH, "rb") as f:
        pdf_bytes = f.read()

    uploaded = SimpleUploadedFile("sale_deed_ramlal.pdf", pdf_bytes, content_type="application/pdf")
    transfer = TransferRequest.objects.create(
        survey_number="232",
        seller_name="Ramlal Pemaram Godara",
        buyer_name="Bharatsingh Hakimsingh Rajput",
        uploaded_file=uploaded,
    )
    print(f"    Transfer ID: {transfer.id}")
    print(f"    Status: {transfer.status}")

    # Step 2: Run AI Verification Pipeline
    print(f"\n[3] Running AI Verification Pipeline...")
    pipeline = TransferPipeline()
    transfer = pipeline.run(transfer)
    print(f"    Status after pipeline: {transfer.status}")
    if transfer.verification_result:
        vr = transfer.verification_result
        print(f"    Seller Matched: {vr.get('seller_matched')}")
        print(f"    Verification Score: {vr.get('verification_score')}%")
        print(f"    Fraud Score: {vr.get('fraud_score')}%")
        print(f"    Extracted Fields: {json.dumps(vr.get('extracted_fields', {}), indent=6)}")
        if vr.get('fraud_anomalies'):
            print(f"    Anomalies: {vr['fraud_anomalies']}")

    if transfer.status != TransferRequest.Status.PENDING_REGISTRAR_APPROVAL:
        print(f"\n    STOPPED: Transfer was not approved for registrar review.")
        print(f"    Notes: {transfer.registrar_notes}")
        return

    # Step 3: Registrar Approval
    print(f"\n[4] Registrar Approving Transfer...")
    factory = RequestFactory()
    request = factory.post(
        f"/api/transfers/{transfer.id}/approve/",
        data=json.dumps({
            "registrar_id": "REG-OFFICER-01",
            "registrar_notes": "Verified deed matches registry metadata, transfer approved."
        }),
        content_type="application/json"
    )
    view = TransferRequestApproveView.as_view()
    response = view(request, pk=transfer.id)
    print(f"    Approval Response Status: {response.status_code}")

    transfer.refresh_from_db()
    print(f"    Transfer Status: {transfer.status}")
    print(f"    Registrar Notes: {transfer.registrar_notes}")

    # Step 4: Verify Ownership Transaction
    parcel = LandParcel.objects.filter(survey_number="232").first()
    if parcel:
        tx = OwnershipTransaction.objects.filter(land_parcel=parcel, status="approved").last()
        if tx:
            print(f"\n[5] Ownership Transaction Recorded:")
            print(f"    Seller: {tx.seller_name}")
            print(f"    Buyer: {tx.buyer_name}")
            print(f"    Document Hash: {tx.document_hash[:40]}...")
            print(f"    Registrar: {tx.registrar_id}")
            print(f"    Timestamp: {tx.timestamp}")

    # Step 5: Check provenance
    print(f"\n[6] Current Land Parcel State:")
    print(f"    Survey Number: {parcel.survey_number}")
    print(f"    Village: {parcel.village}")
    print(f"    District: {parcel.district}")
    
    latest_tx = OwnershipTransaction.objects.filter(
        land_parcel=parcel, status="approved"
    ).order_by("-timestamp").first()
    current_owner = latest_tx.buyer_name if latest_tx else genesis.owner_name
    print(f"    Current Owner: {current_owner}")

    print(f"\n{'=' * 60}")
    print(f"END-TO-END TEST COMPLETE")
    print(f"{'=' * 60}")

if __name__ == "__main__":
    main()

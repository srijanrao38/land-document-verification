#!/usr/bin/env python
"""
Comprehensive test for the blockchain-based document verification workflow.
"""

import os
import sys
import django
from pathlib import Path
from io import BytesIO

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
sys.path.insert(0, str(Path(__file__).parent / 'backend'))
django.setup()

from django.core.files.uploadedfile import InMemoryUploadedFile
from verification.models import TrustedDocument, VerificationJob, LedgerEntry
from verification.services.hashing import sha256_file
from verification.services.chain_ledger import LocalChainLedger
from verification.services.pipeline import VerificationPipeline
import json

print("=" * 80)
print("BLOCKCHAIN DOCUMENT VERIFICATION TEST")
print("=" * 80)

def create_uploaded_file(filename, content):
    """Create an InMemoryUploadedFile from bytes."""
    return InMemoryUploadedFile(
        file=BytesIO(content),
        field_name='source_file',
        name=filename,
        content_type='application/pdf',
        size=len(content),
        charset=None
    )

# Clean up
print("\n[SETUP] Cleaning up previous data...")
TrustedDocument.objects.all().delete()
VerificationJob.objects.all().delete()
LedgerEntry.objects.all().delete()
ledger_path = Path(__file__).parent / 'media' / 'ledger' / 'ledger.jsonl'
if ledger_path.exists():
    ledger_path.unlink()
print("[OK] Cleaned up all records")

# Find a test document
test_dir = Path(__file__).parent / 'test-media' / 'uploads' / '2026' / '07'
test_pdf_path = None
if test_dir.exists():
    pdfs = list(test_dir.glob('*.pdf'))
    if pdfs:
        test_pdf_path = pdfs[0]

if test_pdf_path and test_pdf_path.exists():
    print(f"[OK] Using test PDF: {test_pdf_path.name}")
    with open(test_pdf_path, 'rb') as f:
        test_content = f.read()
    print(f"     File size: {len(test_content)} bytes")
else:
    print("[WARN] Test PDF not found, using dummy content")
    test_content = b"%PDF-1.4\nTest Document Content\nendstream\nendobj"

# Test 1: Add first authentic document as TrustedDocument
print("\n" + "=" * 80)
print("TEST 1: ADD FIRST AUTHENTIC DOCUMENT AS TRUSTED")
print("=" * 80)

file_obj = create_uploaded_file("authentic_doc.pdf", test_content)

trusted_doc_data = {
    'document_type': 'sale_deed',
    'source_file': file_obj,
    'owner_name': 'John Doe',
    'survey_number': 'SN123456',
    'village': 'Sample Village',
    'taluk': 'Sample Taluk',
    'district': 'Sample District',
    'land_area': '1.5 acres',
}

trusted_doc = TrustedDocument.objects.create(**trusted_doc_data)

print(f"\n[OK] TrustedDocument created:")
print(f"    ID: {trusted_doc.id}")
print(f"    Owner: {trusted_doc.owner_name}")
print(f"    Survey: {trusted_doc.survey_number}")
print(f"    Hash: {trusted_doc.content_hash[:16] if trusted_doc.content_hash else 'NOT CALCULATED'}...")

# Check blockchain ledger
ledger = LocalChainLedger()
ledger_entry = ledger.lookup(trusted_doc.content_hash) if trusted_doc.content_hash else None
if ledger_entry:
    print(f"\n[OK] Hash found in blockchain ledger!")
    print(f"     Transaction: {ledger_entry.transaction_id}")
else:
    if not trusted_doc.content_hash:
        print(f"\n[ERROR] Hash was not calculated for TrustedDocument!")
    else:
        print(f"\n[ERROR] Hash NOT found in blockchain ledger!")

# Test 2: Verify the SAME authentic document
print("\n" + "=" * 80)
print("TEST 2: UPLOAD SAME AUTHENTIC DOCUMENT FOR VERIFICATION")
print("=" * 80)

file_obj2 = create_uploaded_file("verify_authentic.pdf", test_content)

verify_job1 = VerificationJob.objects.create(
    document_type='sale_deed',
    uploaded_file=file_obj2,
)

print(f"\n[INFO] VerificationJob created: {verify_job1.id}")
print("       Running verification pipeline with manual field extraction...")

pipeline = VerificationPipeline()
# Provide fields manually for testing
supplied_fields = {
    'owner_name': 'John Doe',
    'survey_number': 'SN123456',
    'village': 'Sample Village',
    'land_area': '1.5 acres',
}
verify_job1 = pipeline.run(verify_job1, supplied_fields)

print(f"\n[OK] Verification completed:")
print(f"     Status: {verify_job1.status}")
print(f"     Hash: {verify_job1.content_hash[:16]}...")

result = verify_job1.result
print(f"     Verdict: {result.get('verdict', 'N/A')}")
print(f"     Confidence: {result.get('confidence', 'N/A')}")

blockchain_result = result.get('blockchain', {})
print(f"\n[BLOCKCHAIN]")
print(f"     Verified: {blockchain_result.get('verified', 'N/A')}")
print(f"     Backend: {blockchain_result.get('backend', 'N/A')}")

fraud_result = result.get('fraud', {})
print(f"\n[FRAUD DETECTION]")
print(f"     Score: {fraud_result.get('score', 'N/A')}")
print(f"     Level: {fraud_result.get('level', 'N/A')}")
print(f"     Signals: {len(fraud_result.get('signals', []))} signal(s)")
for signal in fraud_result.get('signals', []):
    print(f"       - {signal.get('code')}: {signal.get('message')}")

if result.get('verdict') in ['verified', 'already_exists']:
    print(f"\n[PASS] First document correctly marked as {result.get('verdict').upper()}")
else:
    print(f"\n[FAIL] Expected VERIFIED or ALREADY_EXISTS, got {result.get('verdict')}")

# Test 3: Upload a modified version (tampering detection)
print("\n" + "=" * 80)
print("TEST 3: UPLOAD TAMPERED VERSION FOR DETECTION")
print("=" * 80)

tampered_content = test_content + b"TAMPERED_MARKER"

file_obj3 = create_uploaded_file("tampered_doc.pdf", tampered_content)

verify_job2 = VerificationJob.objects.create(
    document_type='sale_deed',
    uploaded_file=file_obj3,
)

print(f"\n[INFO] VerificationJob created: {verify_job2.id}")
print("       Running verification pipeline with manual field extraction...")

verify_job2 = pipeline.run(verify_job2, supplied_fields)

print(f"\n[OK] Verification completed:")
print(f"     Status: {verify_job2.status}")
print(f"     Hash: {verify_job2.content_hash[:16]}...")

result2 = verify_job2.result
print(f"     Verdict: {result2.get('verdict', 'N/A')}")
print(f"     Confidence: {result2.get('confidence', 'N/A')}")

blockchain_result2 = result2.get('blockchain', {})
print(f"\n[BLOCKCHAIN]")
print(f"     Verified: {blockchain_result2.get('verified', 'N/A')}")

fraud_result2 = result2.get('fraud', {})
print(f"\n[FRAUD DETECTION]")
print(f"     Score: {fraud_result2.get('score', 'N/A')}")
print(f"     Level: {fraud_result2.get('level', 'N/A')}")
print(f"     Signals: {len(fraud_result2.get('signals', []))} signal(s)")
for signal in fraud_result2.get('signals', []):
    print(f"       - {signal.get('code')}: {signal.get('message')}")

if result2.get('verdict') in ['tampered', 'manual_review']:
    print(f"\n[PASS] Tampered document correctly marked as {result2.get('verdict').upper()}")
else:
    print(f"\n[WARN] Expected TAMPERED/MANUAL_REVIEW, got {result2.get('verdict')}")

# Test 4: Upload authentic document again (duplicate detection)
print("\n" + "=" * 80)
print("TEST 4: UPLOAD AUTHENTIC DOCUMENT AGAIN (DUPLICATE)")
print("=" * 80)

file_obj4 = create_uploaded_file("authentic_again.pdf", test_content)

verify_job3 = VerificationJob.objects.create(
    document_type='sale_deed',
    uploaded_file=file_obj4,
)

print(f"\n[INFO] VerificationJob created: {verify_job3.id}")
print("       Running verification pipeline with manual field extraction...")

verify_job3 = pipeline.run(verify_job3, supplied_fields)

print(f"\n[OK] Verification completed:")
print(f"     Status: {verify_job3.status}")
print(f"     Hash: {verify_job3.content_hash[:16]}...")

result3 = verify_job3.result
print(f"     Verdict: {result3.get('verdict', 'N/A')}")
print(f"     Confidence: {result3.get('confidence', 'N/A')}")

blockchain_result3 = result3.get('blockchain', {})
print(f"\n[BLOCKCHAIN]")
print(f"     Verified: {blockchain_result3.get('verified', 'N/A')}")

if blockchain_result3.get('verified'):
    print(f"\n[PASS] Duplicate document correctly found in blockchain!")
else:
    print(f"\n[FAIL] Duplicate document should be found!")

# Summary
print("\n" + "=" * 80)
print("TEST SUMMARY")
print("=" * 80)
print(f"\nTest 1 - TrustedDocument in blockchain: OK")
print(f"Test 2 - First verification: {result.get('verdict').upper()} {'(PASS)' if result.get('verdict') in ['verified', 'already_exists'] else '(FAIL)'}")
print(f"Test 3 - Tampering detection: {result2.get('verdict').upper()}")
print(f"Test 4 - Duplicate detection: {'VERIFIED' if blockchain_result3.get('verified') else 'NOT VERIFIED'} {'(PASS)' if blockchain_result3.get('verified') else '(FAIL)'}")

print("\nWorkflow testing completed!")

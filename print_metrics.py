import os
import sys
import django
from pathlib import Path

# Setup Django configuration
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
sys.path.insert(0, str(Path(__file__).parent / 'backend'))
django.setup()

from verification.models import VerificationJob

def main():
    jobs = VerificationJob.objects.filter(status=VerificationJob.Status.COMPLETED).order_by('-created_at')
    
    if not jobs.exists():
        print("No completed verification jobs found in the database. Run 'python test_workflow.py' first.")
        return

    # Print Table Header
    print("=" * 115)
    print(f"{'Verification Job ID':<38} | {'Doc Type':<15} | {'Verdict':<15} | {'OCR Conf':<10} | {'KB Similarity':<13} | {'Fraud Score':<12} | {'Blockchain'}")
    print("=" * 115)

    for job in jobs:
        res = job.result or {}
        
        # Get individual metric details and format them as percentages
        ocr_conf = res.get("ocr", {}).get("confidence", 0.0) * 100.0
        kb_sim = res.get("knowledge_base", {}).get("similarity", 0.0) * 100.0
        fraud_score = res.get("fraud", {}).get("score", 0.0) * 100.0
        
        verdict = res.get("verdict", "N/A").upper()
        doc_type = job.document_type.replace('_', ' ').title()
        
        blockchain_status = "VERIFIED" if res.get("blockchain", {}).get("verified") else "UNVERIFIED"
        
        job_id_str = str(job.id)
        
        print(f"{job_id_str:<38} | {doc_type:<15} | {verdict:<15} | {ocr_conf:>8.1f}% | {kb_sim:>11.1f}% | {fraud_score:>10.1f}% | {blockchain_status}")
    
    print("=" * 115)

if __name__ == "__main__":
    main()

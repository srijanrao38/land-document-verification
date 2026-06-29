import hashlib
import hmac
import json
from django.conf import settings


def verification_seal(job) -> str:
    """Tamper-evident application seal; not a government digital signature."""
    payload = json.dumps({
        "id": str(job.id),
        "hash": job.content_hash,
        "result": job.result,
        "completed_at": job.completed_at.isoformat() if job.completed_at else None,
    }, sort_keys=True, separators=(",", ":"), default=str).encode("utf-8")
    return hmac.new(settings.SECRET_KEY.encode("utf-8"), payload, hashlib.sha256).hexdigest()


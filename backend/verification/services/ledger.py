import json
import os
import uuid
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen
from verification.models import LedgerEntry


class LocalLedger:
    """Development implementation of the future Hyperledger Fabric gateway."""

    backend_name = "local_ledger"

    def lookup(self, content_hash: str) -> LedgerEntry | None:
        return LedgerEntry.objects.filter(content_hash=content_hash).first()

    def anchor(self, content_hash: str, survey_number: str, owner_name: str) -> LedgerEntry:
        entry, _ = LedgerEntry.objects.get_or_create(
            content_hash=content_hash,
            defaults={
                "survey_number": survey_number,
                "owner_name": owner_name,
                "transaction_id": f"local-{uuid.uuid4()}",
            },
        )
        return entry


class HyperledgerFabricGateway:
    """HTTP adapter for a separately deployed Fabric gateway service with resilient local fallback."""

    backend_name = "hyperledger_fabric_gateway"

    def __init__(self, base_url: str, token: str = ""):
        self.base_url = base_url.rstrip("/")
        self.token = token
        self._local_fallback = LocalLedger()

    def lookup(self, content_hash: str):
        try:
            payload = self._request("GET", f"/documents/{content_hash}")
            if not payload:
                return None
            return RemoteLedgerEntry(payload)
        except Exception as exc:
            # Log error and query local database ledger
            print(f"Fabric Gateway lookup failed: {exc}. Falling back to local ledger.")
            local_entry = self._local_fallback.lookup(content_hash)
            if local_entry:
                return RemoteLedgerEntry({
                    "content_hash": local_entry.content_hash,
                    "survey_number": local_entry.survey_number,
                    "owner_name": local_entry.owner_name,
                    "transaction_id": f"{local_entry.transaction_id} (fallback)",
                })
            return None

    def anchor(self, content_hash: str, survey_number: str, owner_name: str):
        try:
            payload = self._request("POST", "/documents", {
                "content_hash": content_hash,
                "survey_number": survey_number,
                "owner_name": owner_name,
            })
            return RemoteLedgerEntry(payload)
        except Exception as exc:
            # Log error and anchor in local database ledger
            print(f"Fabric Gateway anchor failed: {exc}. Falling back to local ledger.")
            local_entry = self._local_fallback.anchor(content_hash, survey_number, owner_name)
            return RemoteLedgerEntry({
                "content_hash": local_entry.content_hash,
                "survey_number": local_entry.survey_number,
                "owner_name": local_entry.owner_name,
                "transaction_id": f"{local_entry.transaction_id} (fallback)",
            })

    def _request(self, method: str, path: str, body: dict | None = None):
        headers = {"Accept": "application/json"}
        data = None
        if body is not None:
            data = json.dumps(body).encode("utf-8")
            headers["Content-Type"] = "application/json"
        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"
        request = Request(f"{self.base_url}{path}", data=data, headers=headers, method=method)
        try:
            with urlopen(request, timeout=8) as response:
                return json.loads(response.read().decode("utf-8"))
        except HTTPError as exc:
            if exc.code == 404:
                return None
            raise RuntimeError(f"Fabric gateway returned HTTP {exc.code}") from exc
        except URLError as exc:
            raise RuntimeError("Fabric gateway is unavailable") from exc
        except json.JSONDecodeError as exc:
            raise RuntimeError("Invalid JSON payload from Fabric gateway") from exc


class RemoteLedgerEntry:
    def __init__(self, payload: dict):
        self.content_hash = payload.get("content_hash", "")
        self.survey_number = payload.get("survey_number", "")
        self.owner_name = payload.get("owner_name", "")
        self.transaction_id = payload.get("transaction_id", "")


def get_ledger():
    gateway_url = os.getenv("FABRIC_GATEWAY_URL", "").strip()
    if gateway_url:
        return HyperledgerFabricGateway(gateway_url, os.getenv("FABRIC_GATEWAY_TOKEN", ""))
    return LocalLedger()

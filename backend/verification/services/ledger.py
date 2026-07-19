import json
import os
import uuid
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen
from verification.models import LedgerEntry
from .chain_ledger import LocalChainLedger


class LocalLedger:
    """Development implementation of the future Hyperledger Fabric gateway."""

    backend_name = "local_ledger"

    def __init__(self):
        self._chain_ledger = LocalChainLedger()

    def lookup(self, content_hash: str) -> LedgerEntry | None:
        db_entry = LedgerEntry.objects.filter(content_hash=content_hash).first()
        if db_entry:
            return db_entry
        return self._chain_ledger.lookup(content_hash)

    def anchor(
        self,
        content_hash: str,
        survey_number: str,
        owner_name: str,
        seller_name: str = "",
        previous_block_hash: str = "",
        registrar_id: str = "",
        verification_status: str = "approved"
    ) -> LedgerEntry:
        entry, _ = LedgerEntry.objects.get_or_create(
            content_hash=content_hash,
            defaults={
                "survey_number": survey_number,
                "owner_name": owner_name,  # Buyer name
                "seller_name": seller_name,
                "previous_block_hash": previous_block_hash,
                "registrar_id": registrar_id,
                "verification_status": verification_status,
                "transaction_id": f"local-{uuid.uuid4()}",
            },
        )
        self._chain_ledger.anchor(
            content_hash=content_hash,
            survey_number=survey_number,
            owner_name=owner_name,
            seller_name=seller_name,
            previous_block_hash=previous_block_hash,
            registrar_id=registrar_id,
            verification_status=verification_status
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
                    "seller_name": getattr(local_entry, "seller_name", ""),
                    "previous_block_hash": getattr(local_entry, "previous_block_hash", ""),
                    "registrar_id": getattr(local_entry, "registrar_id", ""),
                    "verification_status": getattr(local_entry, "verification_status", ""),
                    "transaction_id": f"{local_entry.transaction_id} (fallback)",
                })
            return None

    def anchor(
        self,
        content_hash: str,
        survey_number: str,
        owner_name: str,
        seller_name: str = "",
        previous_block_hash: str = "",
        registrar_id: str = "",
        verification_status: str = "approved"
    ):
        try:
            payload = self._request("POST", "/documents", {
                "content_hash": content_hash,
                "survey_number": survey_number,
                "owner_name": owner_name,  # Buyer name
                "seller_name": seller_name,
                "previous_block_hash": previous_block_hash,
                "registrar_id": registrar_id,
                "verification_status": verification_status,
            })
            return RemoteLedgerEntry(payload)
        except Exception as exc:
            # Log error and anchor in local database ledger
            print(f"Fabric Gateway anchor failed: {exc}. Falling back to local ledger.")
            local_entry = self._local_fallback.anchor(
                content_hash=content_hash,
                survey_number=survey_number,
                owner_name=owner_name,
                seller_name=seller_name,
                previous_block_hash=previous_block_hash,
                registrar_id=registrar_id,
                verification_status=verification_status
            )
            return RemoteLedgerEntry({
                "content_hash": local_entry.content_hash,
                "survey_number": local_entry.survey_number,
                "owner_name": local_entry.owner_name,
                "seller_name": getattr(local_entry, "seller_name", ""),
                "previous_block_hash": getattr(local_entry, "previous_block_hash", ""),
                "registrar_id": getattr(local_entry, "registrar_id", ""),
                "verification_status": getattr(local_entry, "verification_status", ""),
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
        self.seller_name = payload.get("seller_name", "")
        self.previous_block_hash = payload.get("previous_block_hash", "")
        self.registrar_id = payload.get("registrar_id", "")
        self.verification_status = payload.get("verification_status", "")
        self.transaction_id = payload.get("transaction_id", "")


def get_ledger():
    gateway_url = os.getenv("FABRIC_GATEWAY_URL", "").strip()
    if gateway_url:
        return HyperledgerFabricGateway(gateway_url, os.getenv("FABRIC_GATEWAY_TOKEN", ""))
    return LocalLedger()

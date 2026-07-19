import json
import os
import uuid
from pathlib import Path


class LocalChainLedger:
    """A simple append-only local chain ledger for tamper-evident verification history."""

    backend_name = "local_chain_ledger"

    def __init__(self, storage_path: str | None = None):
        default_path = Path(__file__).resolve().parents[3] / "media" / "ledger" / "ledger.jsonl"
        self.storage_path = Path(storage_path or os.getenv("CHAIN_LEDGER_PATH", str(default_path)))
        self.storage_path.parent.mkdir(parents=True, exist_ok=True)
        self.storage_path.touch(exist_ok=True)

    def lookup(self, content_hash: str):
        if not self.storage_path.exists():
            return None
        with self.storage_path.open("r", encoding="utf-8") as handle:
            for line in handle:
                if not line.strip():
                    continue
                payload = json.loads(line)
                if payload.get("content_hash") == content_hash:
                    return LocalLedgerEntry(payload)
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
        entry = {
            "content_hash": content_hash,
            "survey_number": survey_number,
            "owner_name": owner_name,  # Buyer name
            "seller_name": seller_name,
            "previous_block_hash": previous_block_hash,
            "registrar_id": registrar_id,
            "verification_status": verification_status,
            "transaction_id": f"local-chain-{uuid.uuid4().hex}",
            "type": "transfer" if seller_name else "anchor",
        }
        with self.storage_path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(entry, sort_keys=True) + "\n")
        return LocalLedgerEntry(entry)


class LocalLedgerEntry:
    def __init__(self, payload: dict):
        self.content_hash = payload.get("content_hash", "")
        self.survey_number = payload.get("survey_number", "")
        self.owner_name = payload.get("owner_name", "")
        self.seller_name = payload.get("seller_name", "")
        self.transaction_id = payload.get("transaction_id", "")
        self.previous_block_hash = payload.get("previous_block_hash", "")
        self.registrar_id = payload.get("registrar_id", "")
        self.verification_status = payload.get("verification_status", "")

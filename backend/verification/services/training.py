import hashlib
import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable

import numpy as np


class KnowledgeBaseTrainer:
    """Build a lightweight, deterministic embedding artifact from trusted documents."""

    def __init__(self, storage_dir: str | None = None):
        base_dir = Path(storage_dir or os.getenv("KB_ARTIFACT_DIR", str(Path(__file__).resolve().parents[2] / "artifacts")))
        self.storage_dir = Path(base_dir)
        self.storage_dir.mkdir(parents=True, exist_ok=True)
        self.artifact_path = self.storage_dir / "knowledge_base_artifact.json"

    def train_from_documents(self, documents: Iterable[object], persist: bool = True) -> dict:
        docs = list(documents)
        if not docs:
            artifact = {
                "ready": False,
                "document_count": 0,
                "embedding_dim": 0,
                "artifact_path": str(self.artifact_path),
                "note": "No trusted documents were available for training.",
            }
            if persist:
                self._write_artifact(artifact)
            return artifact

        vocabulary = self._build_vocabulary(docs)
        embeddings = []
        records = []
        for document in docs:
            vector = self._build_vector(document, vocabulary)
            embeddings.append(vector)
            records.append({
                "id": getattr(document, "id", None),
                "document_type": getattr(document, "document_type", None),
                "owner_name": getattr(document, "owner_name", ""),
                "survey_number": getattr(document, "survey_number", ""),
                "village": getattr(document, "village", ""),
                "land_area": getattr(document, "land_area", ""),
            })

        artifact = {
            "ready": True,
            "document_count": len(docs),
            "embedding_dim": len(vocabulary),
            "artifact_path": str(self.artifact_path),
            "vocabulary": vocabulary,
            "embeddings": embeddings,
            "records": records,
            "created_at": datetime.now(timezone.utc).isoformat(),
        }
        if persist:
            self._write_artifact(artifact)
        return artifact

    def load_artifact(self) -> dict:
        if not self.artifact_path.exists():
            return {"ready": False, "document_count": 0, "embedding_dim": 0, "artifact_path": str(self.artifact_path)}
        try:
            return json.loads(self.artifact_path.read_text(encoding="utf-8"))
        except Exception:
            return {"ready": False, "document_count": 0, "embedding_dim": 0, "artifact_path": str(self.artifact_path)}

    def score_document(self, query_fields: dict, document: object) -> float:
        artifact = self.load_artifact()
        if not artifact.get("ready"):
            return 0.0
        vocabulary = artifact.get("vocabulary", [])
        query_vector = self._build_vector_from_fields(query_fields, vocabulary)
        document_vector = self._build_vector(document, vocabulary)
        if not np.any(query_vector) or not np.any(document_vector):
            return 0.0
        similarity = float(np.dot(query_vector, document_vector) / (np.linalg.norm(query_vector) * np.linalg.norm(document_vector) + 1e-9))
        return round(float(max(0.0, min(1.0, similarity))), 4)

    def _build_vocabulary(self, documents: Iterable[object]) -> list[str]:
        tokens = set()
        for document in documents:
            for token in self._iter_tokens(document):
                tokens.add(token)
        return sorted(tokens)

    def _build_vector(self, document: object, vocabulary: list[str]) -> list[float]:
        return self._build_vector_from_fields(self._document_fields(document), vocabulary)

    def _build_vector_from_fields(self, fields: dict, vocabulary: list[str]) -> list[float]:
        vector = np.zeros(len(vocabulary), dtype=float)
        if not vocabulary:
            return vector.tolist()
        for field_name, value in fields.items():
            if not value:
                continue
            text = str(value).strip().casefold()
            for token in self._tokenize(text):
                if token in vocabulary:
                    vector[vocabulary.index(token)] += 1.0
        return vector.tolist()

    def _document_fields(self, document: object) -> dict:
        return {
            "owner_name": getattr(document, "owner_name", ""),
            "survey_number": getattr(document, "survey_number", ""),
            "village": getattr(document, "village", ""),
            "taluk": getattr(document, "taluk", ""),
            "district": getattr(document, "district", ""),
            "land_area": getattr(document, "land_area", ""),
            "mutation_number": getattr(document, "mutation_number", ""),
            "registration_number": getattr(document, "registration_number", ""),
        }

    def _iter_tokens(self, document: object) -> list[str]:
        fields = self._document_fields(document)
        tokens = []
        for value in fields.values():
            if value:
                tokens.extend(self._tokenize(str(value).strip().casefold()))
        return tokens

    def _tokenize(self, text: str) -> list[str]:
        cleaned = []
        for chunk in [part for part in text.replace("/", " ").replace("-", " ").split() if part]:
            digest = hashlib.sha256(chunk.encode("utf-8")).hexdigest()[:10]
            cleaned.append(digest)
        return cleaned

    def _write_artifact(self, artifact: dict) -> None:
        self.artifact_path.write_text(json.dumps(artifact, indent=2, ensure_ascii=False), encoding="utf-8")

import os
import numpy as np
from verification.models import TrustedDocument
from .similarity import text_similarity

_model_cache = None

def get_sentence_transformer():
    global _model_cache
    if _model_cache is None:
        from sentence_transformers import SentenceTransformer
        model_name = os.getenv("SENTENCE_BERT_MODEL_NAME", "paraphrase-multilingual-MiniLM-L12-v2")
        model_path = os.getenv("SENTENCE_BERT_MODEL_PATH", model_name)
        _model_cache = SentenceTransformer(model_path, local_files_only=True)
    return _model_cache


class DuplicateOwnershipDetector:
    """Sentence-BERT and FAISS-based duplicate ownership detection."""

    engine_name = "sentence_bert_faiss"

    def detect(self, fields: dict, matched_document=None) -> dict:
        owner = fields.get("owner_name", "").strip()
        if not owner:
            return self._not_run("Owner name was not extracted")

        try:
            import faiss
            model = get_sentence_transformer()
        except Exception:
            return self._fallback_detect(owner, matched_document)

        try:
            candidates = list(TrustedDocument.objects.filter(is_active=True))
            if not candidates:
                return {
                    "status": "completed",
                    "detected": False,
                    "engine": self.engine_name,
                    "matches": [],
                    "note": "No active trusted documents found in knowledge base.",
                }

            # Embed owner names for candidates
            candidate_names = [c.owner_name for c in candidates]
            candidate_embeddings = model.encode(candidate_names, convert_to_numpy=True)
            
            # Normalize embeddings for cosine similarity
            faiss.normalize_L2(candidate_embeddings)
            
            # Build FAISS index
            dimension = candidate_embeddings.shape[1]
            index = faiss.IndexFlatIP(dimension)
            index.add(candidate_embeddings)
            
            # Embed query owner
            query_embedding = model.encode([owner], convert_to_numpy=True)
            faiss.normalize_L2(query_embedding)
            
            # Search FAISS index
            k = min(len(candidates), 5)
            scores, indices = index.search(query_embedding, k)
            
            matches = []
            for score, idx in zip(scores[0], indices[0]):
                if idx < 0 or idx >= len(candidates):
                    continue
                candidate = candidates[idx]
                similarity = float(score)
                # Apply a similarity threshold (e.g. 0.75) and exclude the matched_document
                if similarity >= 0.75 and (not matched_document or candidate.pk != matched_document.pk):
                    matches.append({
                        "trusted_document_id": candidate.pk,
                        "owner_name": candidate.owner_name,
                        "survey_number": candidate.survey_number,
                        "similarity": round(similarity, 4),
                    })
            
            matches.sort(key=lambda item: item["similarity"], reverse=True)
            
            return {
                "status": "completed",
                "detected": bool(matches),
                "engine": self.engine_name,
                "matches": matches[:5],
                "note": "Sentence-BERT + FAISS candidate search. A similar name is a review signal.",
            }
            
        except Exception as exc:
            print(f"Sentence-BERT + FAISS execution failed: {exc}")
            return self._fallback_detect(owner, matched_document)

    def _fallback_detect(self, owner: str, matched_document=None) -> dict:
        candidates = TrustedDocument.objects.filter(is_active=True)
        matches = []
        for candidate in candidates[:500]:
            similarity = text_similarity(owner, candidate.owner_name)
            if similarity >= 0.75 and (not matched_document or candidate.pk != matched_document.pk):
                matches.append({
                    "trusted_document_id": candidate.pk,
                    "owner_name": candidate.owner_name,
                    "survey_number": candidate.survey_number,
                    "similarity": similarity,
                })
        matches.sort(key=lambda item: item["similarity"], reverse=True)
        return {
            "status": "completed",
            "detected": bool(matches),
            "engine": "normalized_text_similarity",
            "matches": matches[:5],
            "note": "Fallback normalized text similarity engine. Sentence-BERT/FAISS unavailable.",
        }

    def _not_run(self, reason: str) -> dict:
        return {"status": "not_run", "detected": None, "engine": self.engine_name, "matches": [], "reason": reason}

import sys
import os
from pathlib import Path
from .training import KnowledgeBaseTrainer

def check_installed(name: str) -> bool:
    try:
        __import__(name)
        return True
    except Exception:
        return False


def runtime_capabilities() -> dict:
    yolo_path = os.getenv("YOLO_WEIGHTS_PATH", "")
    artifact = KnowledgeBaseTrainer().load_artifact()
    fabric_url = os.getenv("FABRIC_GATEWAY_URL", "").strip()
    return {
        "ocr": {
            "paddleocr_installed": check_installed("paddleocr"),
            "pdf_text_installed": check_installed("pypdf"),
        },
        "document_understanding": {
            "layoutlmv3_configured": bool(os.getenv("LAYOUTLM_MODEL_PATH")),
            "indicbert_configured": bool(os.getenv("INDICBERT_MODEL_PATH")),
            "fallback": "label_fallback",
        },
        "knowledge_base_training": {
            "ready": bool(artifact.get("ready")),
            "document_count": artifact.get("document_count", 0),
            "embedding_dim": artifact.get("embedding_dim", 0),
            "artifact_path": artifact.get("artifact_path"),
            "engine": "deterministic_trusted_document_embeddings",
        },
        "duplicate_detection": {
            "sentence_transformers_installed": check_installed("sentence_transformers"),
            "faiss_installed": check_installed("faiss"),
            "fallback": "normalized_text_similarity",
        },
        "fraud_detection": {
            "autoencoder_configured": bool(os.getenv("AUTOENCODER_MODEL_PATH")),
            "reconstruction_baseline": True,
            "fallback": "explainable_rules_v1",
        },
        "boundary_detection": {
            "opencv_installed": check_installed("cv2"),
            "ultralytics_installed": check_installed("ultralytics"),
            "yolo_configured": bool(yolo_path and Path(yolo_path).is_file()),
            "fallback": "not_run_without_weights",
        },
        "ledger": {
            "backend": "hyperledger_fabric_gateway" if fabric_url else "local_ledger",
            "fabric_configured": bool(fabric_url),
            "local_chain_enabled": True,
        },
    }

import importlib.util
import os
from pathlib import Path


def runtime_capabilities() -> dict:
    yolo_path = os.getenv("YOLO_WEIGHTS_PATH", "")
    return {
        "ocr": {
            "paddleocr_installed": importlib.util.find_spec("paddleocr") is not None,
            "pdf_text_installed": importlib.util.find_spec("pypdf") is not None,
        },
        "document_understanding": {
            "layoutlmv3_configured": bool(os.getenv("LAYOUTLM_MODEL_PATH")),
            "indicbert_configured": bool(os.getenv("INDICBERT_MODEL_PATH")),
            "fallback": "label_fallback",
        },
        "duplicate_detection": {
            "sentence_transformers_installed": importlib.util.find_spec("sentence_transformers") is not None,
            "faiss_installed": importlib.util.find_spec("faiss") is not None,
            "fallback": "normalized_text_similarity",
        },
        "fraud_detection": {"autoencoder_configured": bool(os.getenv("AUTOENCODER_MODEL_PATH")), "fallback": "explainable_rules_v1"},
        "boundary_detection": {"yolo_configured": bool(yolo_path and Path(yolo_path).is_file())},
        "ledger": {"backend": "hyperledger_fabric_gateway" if os.getenv("FABRIC_GATEWAY_URL") else "local_ledger"},
    }


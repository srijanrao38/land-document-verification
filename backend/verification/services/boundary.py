from __future__ import annotations

import os
import tempfile
from pathlib import Path


class BoundaryVerifier:
    """Runs YOLO for boundary verification, supporting default weights and PDF-to-image rendering."""

    def __init__(self, weights_path: str | None = None):
        self.weights_path = weights_path or os.getenv("YOLO_WEIGHTS_PATH", "")

    def verify(self, document_type: str, uploaded_path: str, trusted_document=None) -> dict:
        if document_type != "survey_sketch":
            return {"status": "not_applicable", "matched": None, "engine": None}
        
        # Determine model path
        default_local_weights = Path(__file__).resolve().parent.parent.parent / "yolov8n.pt"
        if self.weights_path:
            model_path = self.weights_path
        elif default_local_weights.is_file():
            model_path = str(default_local_weights)
        else:
            model_path = "yolov8n.pt"

        is_preset = model_path in ("yolov8n.pt", "yolov8s.pt", "yolov8m.pt", "yolov8l.pt", "yolov8x.pt")
        
        if not is_preset and not Path(model_path).is_file():
            return {"status": "not_run", "matched": None, "engine": "yolov8", "reason": f"YOLO weights not found at {model_path}"}
        
        if not trusted_document or not trusted_document.source_file:
            return {"status": "not_run", "matched": None, "engine": "yolov8", "reason": "No trusted survey sketch was matched"}
        
        try:
            from ultralytics import YOLO
        except ImportError:
            return {"status": "not_run", "matched": None, "engine": "yolov8", "reason": "Ultralytics runtime is not installed"}

        temp_uploaded_img = None
        temp_trusted_img = None
        
        try:
            # Render PDF pages to images if needed
            if uploaded_path.lower().endswith(".pdf"):
                try:
                    import fitz
                    with fitz.open(uploaded_path) as doc:
                        if doc.page_count > 0:
                            page = doc[0]
                            pixmap = page.get_pixmap(matrix=fitz.Matrix(2, 2))
                            fd, temp_uploaded_img = tempfile.mkstemp(suffix=".png")
                            os.close(fd)
                            pixmap.save(temp_uploaded_img)
                            uploaded_path = temp_uploaded_img
                except Exception as e:
                    return {"status": "failed", "matched": None, "engine": "yolov8", "reason": f"PDF render failed: {e}"}

            try:
                trusted_path = trusted_document.source_file.path
            except (AttributeError, NotImplementedError):
                return {"status": "failed", "matched": None, "engine": "yolov8", "reason": "Trusted document file path is invalid or unreadable"}

            if trusted_path.lower().endswith(".pdf"):
                try:
                    import fitz
                    with fitz.open(trusted_path) as doc:
                        if doc.page_count > 0:
                            page = doc[0]
                            pixmap = page.get_pixmap(matrix=fitz.Matrix(2, 2))
                            fd, temp_trusted_img = tempfile.mkstemp(suffix=".png")
                            os.close(fd)
                            pixmap.save(temp_trusted_img)
                            trusted_path = temp_trusted_img
                except Exception as e:
                    return {"status": "failed", "matched": None, "engine": "yolov8", "reason": f"Trusted PDF render failed: {e}"}

            # Run YOLO inference
            model = YOLO(model_path)
            uploaded = self._class_counts(model, uploaded_path)
            trusted = self._class_counts(model, trusted_path)
            
            classes = set(uploaded) | set(trusted)
            total = sum(max(uploaded.get(name, 0), trusted.get(name, 0)) for name in classes)
            difference = sum(abs(uploaded.get(name, 0) - trusted.get(name, 0)) for name in classes)
            similarity = round(1 - (difference / total), 4) if total else 0.0
            
            return {
                "status": "completed",
                "matched": similarity >= 0.8,
                "engine": "yolov8",
                "similarity": similarity,
                "uploaded_objects": uploaded,
                "trusted_objects": trusted,
            }
            
        except Exception as exc:
            return {"status": "failed", "matched": None, "engine": "yolov8", "reason": str(exc)}
            
        finally:
            # Clean up temp image files
            if temp_uploaded_img and os.path.exists(temp_uploaded_img):
                try:
                    os.remove(temp_uploaded_img)
                except Exception:
                    pass
            if temp_trusted_img and os.path.exists(temp_trusted_img):
                try:
                    os.remove(temp_trusted_img)
                except Exception:
                    pass

    @staticmethod
    def _class_counts(model, path: str) -> dict:
        counts = {}
        results = model.predict(path, verbose=False)
        for result in results:
            if result.boxes is not None and getattr(result.boxes, "cls", None) is not None:
                for class_id in result.boxes.cls.tolist():
                    idx = int(class_id)
                    if hasattr(result, "names") and isinstance(result.names, dict) and idx in result.names:
                        name = result.names[idx]
                    else:
                        name = str(idx)
                    counts[name] = counts.get(name, 0) + 1
        return counts

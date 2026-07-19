import os
from pathlib import Path


class OCRService:
    """Extracts text from PDFs and images, using PaddleOCR when it is installed."""

    def extract(self, path: str) -> tuple[str, float, str]:
        suffix = Path(path).suffix.lower()
        if suffix == ".pdf":
            text = self._extract_pdf(path)
            if text.strip():
                return text, 0.99, "pdf_text"
            return self._extract_scanned_pdf(path)
        return self._extract_image(path)

    @staticmethod
    def _extract_pdf(path: str) -> str:
        try:
            from pypdf import PdfReader
        except ImportError:
            return ""
        try:
            reader = PdfReader(path)
            return "\n".join(page.extract_text() or "" for page in reader.pages)
        except Exception:
            return ""

    def _extract_image(self, path: str) -> tuple[str, float, str]:
        try:
            from paddleocr import PaddleOCR
        except ImportError:
            return "", 0.0, "paddleocr_not_installed"
        try:
            lang = os.getenv("PADDLE_OCR_LANG", "kannada")
            try:
                ocr = PaddleOCR(
                    lang=lang,
                    use_doc_orientation_classify=True,
                    use_doc_unwarping=True,
                    enable_mkldnn=False,
                )
            except ValueError:
                ocr = PaddleOCR(
                    lang="en",
                    use_doc_orientation_classify=True,
                    use_doc_unwarping=True,
                    enable_mkldnn=False,
                )
            if hasattr(ocr, "ocr"):
                result = ocr.ocr(path)
            else:
                result = ocr.predict(path)
        except Exception as exc:
            return "", 0.0, f"paddleocr_failed:{type(exc).__name__}"
        return self._collect_result(result, "paddleocr")

    def _extract_scanned_pdf(self, path: str) -> tuple[str, float, str]:
        try:
            import fitz
            import numpy as np
            from paddleocr import PaddleOCR
        except ImportError:
            return "", 0.0, "paddleocr_or_pymupdf_not_installed"
        try:
            lang = os.getenv("PADDLE_OCR_LANG", "kannada")
            try:
                ocr = PaddleOCR(
                    lang=lang,
                    use_doc_orientation_classify=True,
                    use_doc_unwarping=True,
                    enable_mkldnn=False,
                )
            except ValueError:
                ocr = PaddleOCR(
                    lang="en",
                    use_doc_orientation_classify=True,
                    use_doc_unwarping=True,
                    enable_mkldnn=False,
                )
            pages = []
            with fitz.open(path) as document:
                for page in document:
                    pixmap = page.get_pixmap(matrix=fitz.Matrix(2, 2), alpha=False)
                    image = np.frombuffer(pixmap.samples, dtype=np.uint8).reshape(pixmap.height, pixmap.width, pixmap.n)
                    if hasattr(ocr, "ocr"):
                        res = ocr.ocr(image)
                        if res:
                            pages.extend(res)
                    else:
                        pages.extend(ocr.predict(image))
            return self._collect_result(pages, "paddleocr_scanned_pdf")
        except Exception as exc:
            return "", 0.0, f"paddleocr_scanned_pdf_failed:{type(exc).__name__}"

    @staticmethod
    def _collect_result(result, engine: str) -> tuple[str, float, str]:
        if not result:
            return "", 0.0, engine
        texts: list[str] = []
        scores: list[float] = []
        
        # Standard PaddleOCR output is a list of pages, each being a list of [box, (text, score)]
        if isinstance(result, list):
            for page in result:
                if not page:
                    continue
                # If page is list of line items
                if isinstance(page, list):
                    for line in page:
                        if isinstance(line, list) and len(line) == 2 and isinstance(line[1], tuple):
                            text, score = line[1]
                            texts.append(str(text))
                            scores.append(float(score))
                        elif isinstance(line, tuple) and len(line) == 2:
                            text, score = line
                            texts.append(str(text))
                            scores.append(float(score))
                elif isinstance(page, dict):
                    body = page.get("res", page)
                    texts.extend(body.get("rec_texts", []))
                    scores.extend(float(score) for score in body.get("rec_scores", []))
                    
        confidence = sum(scores) / len(scores) if scores else 0.0
        return "\n".join(texts), confidence, engine

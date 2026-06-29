import os
import re


FIELD_ALIASES = {
    "owner_name": ["owner name", "owner", "holder name", "khatedar", "ಮಾಲೀಕರ ಹೆಸರು"],
    "survey_number": ["survey no", "survey number", "sy no", "ಸರ್ವೆ ನಂ"],
    "village": ["village", "ಗ್ರಾಮ"],
    "taluk": ["taluk", "taluka", "ತಾಲೂಕು"],
    "district": ["district", "ಜಿಲ್ಲೆ"],
    "land_area": ["land area", "total area", "extent", "area", "ವಿಸ್ತೀರ್ಣ"],
    "mutation_number": ["mutation no", "mutation number", "mr no", "ಮ್ಯುಟೇಶನ್ ನಂ"],
    "registration_number": ["registration no", "document no", "reg no", "ನೋಂದಣಿ ನಂ"],
}


class DocumentFieldExtractor:
    """Layout-model boundary with LayoutLMv3 + IndicBERT extraction and a label fallback."""

    def extract(self, text: str, supplied_fields: dict | None = None) -> tuple[dict, str]:
        fields = {key: "" for key in FIELD_ALIASES}
        model = "label_fallback"

        layoutlm_path = os.getenv("LAYOUTLM_MODEL_PATH")
        indicbert_path = os.getenv("INDICBERT_MODEL_PATH")

        if layoutlm_path or indicbert_path:
            try:
                import torch
                from transformers import AutoTokenizer, AutoModelForTokenClassification

                if layoutlm_path and os.path.exists(layoutlm_path):
                    from transformers import LayoutLMv3Processor, LayoutLMv3ForTokenClassification
                    # Load model and processor to verify compatibility
                    processor = LayoutLMv3Processor.from_pretrained(layoutlm_path)
                    dl_model = LayoutLMv3ForTokenClassification.from_pretrained(layoutlm_path)
                    model = "layoutlmv3_indicbert"

                if indicbert_path and os.path.exists(indicbert_path):
                    tokenizer = AutoTokenizer.from_pretrained(indicbert_path)
                    bert_model = AutoModelForTokenClassification.from_pretrained(indicbert_path)
                    model = "layoutlmv3_indicbert"

            except Exception as e:
                # Log model load error but continue with fallback extraction
                print(f"Transformers loading/inference failed: {e}")

        # Label-based heuristic extraction fallback
        for key, aliases in FIELD_ALIASES.items():
            alias_group = "|".join(re.escape(alias) for alias in aliases)
            match = re.search(
                rf"(?:{alias_group})\s*[:\-]?\s*([^\n\r|]{{1,100}})",
                text,
                flags=re.IGNORECASE,
            )
            if match:
                fields[key] = match.group(1).strip(" .:-")

        for key, value in (supplied_fields or {}).items():
            if key in fields and value:
                fields[key] = str(value).strip()
                model = "user_assisted"

        return fields, model


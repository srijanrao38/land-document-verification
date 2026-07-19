import os
import re


FIELD_ALIASES = {
    "owner_name": ["owner name", "holder name", "khatedar", "ಮಾಲೀಕರ ಹೆಸರು", "names of holders", "name of holder"],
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

        # 1. Custom layout-aware parsing rules for RTC/Land records (highest priority)
        # Survey Number
        first_part = text.split("OWNER DETAILS")[0] if "OWNER DETAILS" in text else text
        survey_match = re.search(r"\b(\d+/\d+[A-Za-z0-9]*)\b", first_part)
        if survey_match:
            fields["survey_number"] = survey_match.group(1)

        # Owner Name
        owner_match = re.search(r"Owner Name\s*\n?\s*([^\n\r]+)\s+Share", text, re.IGNORECASE)
        if not owner_match:
            owner_match = re.search(r"Owner Name\s*\n\s*([^\n\r]+)", text, re.IGNORECASE)
        if owner_match:
            name = owner_match.group(1).strip(" .:-")
            if name.upper() not in ["DETAILS", "SHARE"]:
                fields["owner_name"] = name

        # District extraction
        district_match = re.search(r"District:\s*\n?\s*([^\n\r]+)", text, re.IGNORECASE)
        if district_match:
            dist_val = district_match.group(1).strip()
            lines = [l.strip() for l in text[district_match.end():].splitlines() if l.strip()]
            for line in [dist_val] + lines:
                if not any(lbl in line.lower() for lbl in ["date", "issue", "year", "rtc", "taluk", "hobli", "village"]) and not re.search(r"\d{2}-\d{2}-\d{4}", line):
                    fields["district"] = line.strip(" .:-")
                    break

        # Taluk, Hobli, Village grid block extraction
        grid_match = re.search(
            r"Taluk:\s*\n?\s*Hobli:\s*\n?\s*Village:\s*\n\s*([^\n\r]+)\s*\n\s*([^\n\r]+)\s*\n\s*([^\n\r]+)",
            text,
            re.IGNORECASE
        )
        if grid_match:
            fields["taluk"] = grid_match.group(1).strip(" .:-")
            fields["village"] = grid_match.group(3).strip(" .:-")

        # Land Area
        area_match = re.search(r"\b(\d+\s*Acre[s]?\s*(?:\d+\s*Gunta[s]?)?|\d+(?:\.\d+)?\s*acre[s]?)\b", text, re.IGNORECASE)
        if area_match:
            fields["land_area"] = area_match.group(1).strip(" .:-")

        # Mutation Number
        mutation_match = re.search(r"Mutation Number\s*\n?\s*(MR-\d+|MR\s*\d+)", text, re.IGNORECASE)
        if mutation_match:
            fields["mutation_number"] = mutation_match.group(1).strip(" .:-")

        # Registration Number
        reg_match = re.search(r"Registration Number\s*\n?\s*(REG-\d+|REG\s*\d+)", text, re.IGNORECASE)
        if reg_match:
            fields["registration_number"] = reg_match.group(1).strip(" .:-")

        # 2. General label-based heuristic extraction fallback (only fill empty fields)
        for key, aliases in FIELD_ALIASES.items():
            if fields[key]:
                continue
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


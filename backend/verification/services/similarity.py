import re
from difflib import SequenceMatcher


COMPARE_FIELDS = (
    "owner_name",
    "survey_number",
    "village",
    "taluk",
    "district",
    "land_area",
    "mutation_number",
    "registration_number",
)

FIELD_WEIGHTS = {
    "owner_name": 0.22,
    "survey_number": 0.24,
    "village": 0.13,
    "taluk": 0.06,
    "district": 0.06,
    "land_area": 0.18,
    "mutation_number": 0.06,
    "registration_number": 0.05,
}


def normalize(value: object) -> str:
    return re.sub(r"[^\w\u0C80-\u0CFF]+", " ", str(value or "").casefold()).strip()


def text_similarity(left: object, right: object) -> float:
    a, b = normalize(left), normalize(right)
    if not a or not b:
        return 0.0
    return round(SequenceMatcher(None, a, b).ratio(), 4)


def compare_fields(extracted: dict, trusted) -> tuple[float, dict]:
    comparisons = {}
    numerator = denominator = 0.0
    for field in COMPARE_FIELDS:
        expected = getattr(trusted, field, "")
        actual = extracted.get(field, "")
        # Optional absent fields should not unfairly reduce the score.
        if not expected:
            continue
        score = text_similarity(actual, expected)
        weight = FIELD_WEIGHTS[field]
        comparisons[field] = {"uploaded": actual, "trusted": expected, "score": score}
        numerator += score * weight
        denominator += weight
    return round(numerator / denominator if denominator else 0.0, 4), comparisons


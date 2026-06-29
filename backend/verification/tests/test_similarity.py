from django.test import SimpleTestCase
from verification.services.extraction import DocumentFieldExtractor
from verification.services.similarity import text_similarity


class SimilarityTests(SimpleTestCase):
    def test_normalizes_case_and_punctuation(self):
        self.assertEqual(text_similarity("Nithin Kumar", "NITHIN-KUMAR"), 1.0)

    def test_name_abbreviation_is_similar_but_not_exact(self):
        score = text_similarity("Nithin K.", "Nithin Kumar")
        self.assertGreater(score, 0.7)
        self.assertLess(score, 1.0)

    def test_extracts_labeled_fields(self):
        text = "Owner Name: Nithin Kumar\nSurvey No: 125\nVillage: Kadri\nArea: 2 Acres"
        fields, engine = DocumentFieldExtractor().extract(text)
        self.assertEqual(fields["owner_name"], "Nithin Kumar")
        self.assertEqual(fields["survey_number"], "125")
        self.assertEqual(engine, "label_fallback")


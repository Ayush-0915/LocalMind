import unittest

from phase5.scripts.knowledge_router import (
    classify_question,
    classify_with_rules,
)


class TestKnowledgeRouter(unittest.TestCase):

    def test_general_question(self):
        self.assertIsNone(
            classify_with_rules("What is cloud computing?")
        )

    def test_pdf_question(self):
        self.assertEqual(
            classify_with_rules(
                "Explain sentiment lexicon from my notes"
            ),
            "PDF"
        )

    def test_hybrid_question(self):
        self.assertEqual(
            classify_with_rules(
                "Explain sentiment lexicon from my notes "
                "and give a real-world example"
            ),
            "HYBRID"
        )

    def test_hinglish_pdf_question(self):
        self.assertEqual(
            classify_with_rules(
                "Sentiment lexicon meri notes se samjhao"
            ),
            "PDF"
        )

    def test_general_question_with_examples(self):
        self.assertIsNone(
            classify_with_rules(
                "Explain sentiment lexicon and give practical examples"
            )
        )

    def test_hinglish_hybrid_question(self):
        self.assertEqual(
            classify_with_rules(
                "Meri notes se sentiment lexicon samjhao "
                "aur real-life examples bhi do"
            ),
            "HYBRID"
        )

    def test_local_model_fallback(self):
        def fake_api_post(endpoint, payload, timeout=300):
            self.assertEqual(endpoint, "/api/generate")
            return {
                "response": (
                    '{"mode":"GENERAL",'
                    '"reason":"General conceptual question"}'
                )
            }

        result = classify_question(
            "What is machine learning?",
            fake_api_post
        )

        self.assertEqual(result["mode"], "GENERAL")
        self.assertEqual(result["method"], "phi3")

    def test_invalid_model_response(self):
        def fake_api_post(endpoint, payload, timeout=300):
            return {"response": '{"mode":"UNKNOWN"}'}

        with self.assertRaises(RuntimeError):
            classify_question(
                "Tell me something interesting",
                fake_api_post
            )


if __name__ == "__main__":
    unittest.main(verbosity=2)

import json
import unittest
from pathlib import Path


class KnowledgeBaseTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        path = Path(__file__).parent / "data" / "knowledge_base.json"
        with path.open("r", encoding="utf-8") as file:
            cls.records = json.load(file)

    def test_knowledge_base_has_expanded_coverage(self):
        self.assertGreaterEqual(len(self.records), 15)

    def test_every_record_has_retrieval_fields(self):
        for record in self.records:
            self.assertTrue(record.get("topic"))
            self.assertTrue(record.get("category"))
            self.assertTrue(record.get("keywords"))
            self.assertTrue(record.get("guidance"))

    def test_required_safety_and_learning_topics_exist(self):
        topics = {record["topic"] for record in self.records}
        self.assertIn("Cyberbullying Patterns", topics)
        self.assertIn("Emotional Awareness Online", topics)
        self.assertIn("Misinformation & Rumors", topics)
        self.assertIn("Online Grooming and Exploitation", topics)
        self.assertIn("Deepfakes and Synthetic Media", topics)


if __name__ == "__main__":
    unittest.main()

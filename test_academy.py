import unittest

from modules.academy import LESSONS, score_quiz, validate_generated_quiz


class AcademyTests(unittest.TestCase):
    def test_curated_lessons_have_questions_and_references(self):
        self.assertGreaterEqual(len(LESSONS), 5)
        for lesson in LESSONS:
            self.assertTrue(lesson["title"])
            self.assertTrue(lesson["sections"])
            self.assertGreaterEqual(len(lesson["questions"]), 3)
            self.assertTrue(lesson["references"])
            for question in lesson["questions"]:
                self.assertEqual(len(question["options"]), 4)
                self.assertIn(question["correct_index"], range(4))

    def test_score_quiz_returns_percentage_and_feedback(self):
        questions = LESSONS[0]["questions"]
        answers = [question["correct_index"] for question in questions]
        result = score_quiz(questions, answers)
        self.assertEqual(result["score"], 100)
        self.assertEqual(result["correct"], len(questions))
        self.assertEqual(len(result["feedback"]), len(questions))

    def test_incorrect_answers_are_scored(self):
        questions = LESSONS[0]["questions"]
        answers = [(question["correct_index"] + 1) % 4 for question in questions]
        result = score_quiz(questions, answers)
        self.assertEqual(result["score"], 0)
        self.assertEqual(result["correct"], 0)

    def test_generated_quiz_is_validated(self):
        payload = {
            "title": "Privacy practice",
            "questions": [
                {
                    "question": f"Question {i}?",
                    "options": ["A", "B", "C", "D"],
                    "correct_index": 1,
                    "explanation": "This is the safer choice because it protects privacy.",
                }
                for i in range(5)
            ],
        }
        clean = validate_generated_quiz(payload)
        self.assertEqual(len(clean["questions"]), 5)
        self.assertEqual(clean["questions"][0]["correct_index"], 1)

    def test_generated_quiz_rejects_ambiguous_answer_key(self):
        payload = {
            "title": "Invalid",
            "questions": [
                {
                    "question": f"Question {i}?",
                    "options": ["A", "B", "C", "D"],
                    "correct_index": 5,
                    "explanation": "Explanation",
                }
                for i in range(5)
            ],
        }
        with self.assertRaises(ValueError):
            validate_generated_quiz(payload)


if __name__ == "__main__":
    unittest.main()

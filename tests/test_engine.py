import unittest

from engine import join_speech_fragments, study_items


class ExtractionTests(unittest.TestCase):
    def test_adjacent_speech_fragments_form_complete_timestamped_evidence(self):
        original = [
            {"text": "A compiler is a program", "start": 0.2, "end": 1.6},
            {"text": "that translates source code.", "start": 1.8, "end": 2.7},
            {"text": "It can generate machine instructions", "start": 3.0, "end": 4.5},
            {"text": "The processor runs those instructions.", "start": 7.2, "end": 8.5},
        ]
        result = study_items(join_speech_fragments(original))
        self.assertEqual(len(result["segments"]), 3)
        card = result["cards"][0]
        self.assertEqual(card["front"], "How does the lecture define a compiler?")
        self.assertEqual(card["back"], "a program that translates source code")
        evidence = result["segments"][0]
        self.assertEqual(card["source"], evidence["id"])
        self.assertEqual((evidence["start"], evidence["end"]), (0.2, 2.7))
        self.assertEqual(original[0]["end"], 1.6)

    def test_content_words_are_prioritized_and_page_wrapping_is_rejoined(self):
        result = study_items([{"page": 1, "text": (
            "Electric charge is a property of matter that\n"
            "causes electric interactions. Magnets can repel something."
        )}])
        definition, cloze = result["cards"]
        self.assertIn("causes electric interactions", definition["back"])
        self.assertNotEqual(cloze["back"].casefold(), "something")
        self.assertIn("something", cloze["front"])

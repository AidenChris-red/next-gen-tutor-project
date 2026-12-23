import unittest
from tutor import build_prompt

class PromptTests(unittest.TestCase):
    def test_content(self): self.assertIn("주제: Git\n", build_prompt(" Git ", " branch? "))
    def test_level(self): self.assertIn("중급", build_prompt("x", "y", "intermediate"))
    def test_empty(self): self.assertRaises(ValueError, build_prompt, " ", "q")
    def test_invalid_level(self): self.assertRaises(ValueError, build_prompt, "x", "y", "other")

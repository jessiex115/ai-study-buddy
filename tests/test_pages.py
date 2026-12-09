import os
from pathlib import Path
from types import SimpleNamespace

import unittest
from unittest.mock import patch

from streamlit.testing.v1 import AppTest


REF = "pages/1_AI_Usage_Reflection.py"
LIT = "pages/2_AI_Literacy_Modules.py"
CHALLENGES = "pages/3_AI_Challenges_and_Activities.py"
FORUM = "pages/4_Community_Forum.py"
ABOUT = "pages/5_About.py"


def button(at, label):
    return next(widget for widget in at.button if widget.label == label)


def notices(at, kind):
    return "\n".join(str(el.value) for el in getattr(at, kind))


class PrototypeAudit(unittest.TestCase):
    def setUp(self):
        env = patch.dict(os.environ)
        env.start()
        self.addCleanup(env.stop)
        for name in ("STUDYBUDDY_DEMO_USER", "GOOGLE_API_KEY", "GEMINI_API_KEY"):
            os.environ.pop(name, None)

    def start(self, page="Home.py"):
        app = AppTest.from_file(str(Path.cwd() / "Home.py"), default_timeout=10)
        app.secrets["google"] = {"api_key": ""}
        app.run()
        return self.page(app, page) if page != "Home.py" else app

    def page(self, at, path):
        at.switch_page(path).run()
        self.assertFalse(at.exception, notices(at, "exception"))
        return at

    def click(self, at, label):
        button(at, label).click().run()
        self.assertFalse(at.exception, notices(at, "exception"))
        return at

    def reflection(self, module):
        return self.click(self.start(REF), module)

    def test_home_and_all_sidebar_pages(self):
        for page, title in {
            REF: "AI Usage Reflection",
            LIT: "AI Literacy Learning Modules",
            CHALLENGES: "AI Challenges & Activities",
            FORUM: "Community Forum",
            ABOUT: "About AI Study Buddy",
        }.items():
            at = self.start(page)
            self.assertIn(title, notices(at, "title"))
        self.assertIn("Welcome to AI Study Buddy", notices(self.start(), "markdown"))

    def test_home_quick_navigation_dispatch(self):
        at = self.start()
        button(at, "AI Usage Reflection").click().run()
        self.assertFalse(at.exception, notices(at, "exception"))
        self.assertIn("AI Usage Reflection", notices(at, "title"))

    def test_journal_validation_save_and_session_reset(self):
        at = self.reflection("Usage Experience Journal")
        self.click(at, "Save Entry")
        self.assertIn("complete all three", notices(at, "warning"))
        for field, value in zip(at.text_area, ("Draft an outline", "Study assistant", "Asked for a hint")):
            field.set_value(value)
        self.click(at, "Save Entry")
        self.assertIn("entry saved", notices(at, "success"))
        self.assertEqual(len(at.session_state["journal_entries"]), 1)
        self.assertEqual(self.start(REF).session_state["journal_entries"], [])
        self.click(at, "Your Personal Report")
        self.assertIn("Draft an outline", notices(at, "markdown"))

    def test_predefined_assessment_validation_score_and_reset(self):
        at = self.reflection("Usage Habit Assessment")
        self.click(at, "Use Predefined Questions (Instant)")
        self.assertEqual(len(at.radio), 8)
        self.click(at, "Submit Assessment")
        self.assertIn("answer every question", notices(at, "warning"))
        for radio in at.radio:
            radio.set_value(radio.options[3])
        self.click(at, "Submit Assessment")
        self.assertIn("Assessment submitted", notices(at, "success"))
        self.click(at, "Your Personal Report")
        self.assertEqual(at.metric[0].value, "24/24")
        self.click(at, "Usage Habit Assessment")
        self.assertTrue(all(radio.value == radio.options[3] for radio in at.radio))
        self.click(at, "Reset Assessment")
        self.assertEqual(list(at.radio), [])

    def test_api_without_credentials_uses_assessment_fallback(self):
        at = self.reflection("Usage Habit Assessment")
        with patch("google.genai.Client") as client:
            self.click(at, "Test Gemini Connection")
            self.assertIn("did not complete", notices(at, "warning"))
            self.click(at, "Generate Questions with Gemini")
            self.assertIn("Predefined (Gemini API failed)", notices(at, "info"))
            self.assertEqual(len(at.radio), 8)
            client.assert_not_called()

    def test_mocked_gemini_success_and_ordered_schema(self):
        at = self.reflection("Usage Habit Assessment")
        at.secrets["google"] = {"api_key": "fixture-only"}
        from test_llm import questions
        items = questions()["questions"]
        import json
        with patch("google.genai.Client") as client:
            request = client.return_value.models.generate_content
            request.side_effect = [SimpleNamespace(text='{"status":"OK"}'), SimpleNamespace(text=json.dumps({"questions": items}))]
            self.click(at, "Test Gemini Connection")
            self.assertIn("API returned a response", notices(at, "success"))
            self.click(at, "Generate Questions with Gemini")
            self.assertIn("API generation succeeded", notices(at, "success"))
            self.assertEqual(len(at.radio), 8)
            self.assertEqual(request.call_count, 2)
            self.assertEqual(request.call_args.kwargs["model"], "gemini-3.5-flash-lite")
            self.assertEqual(client.call_args.kwargs["http_options"].timeout, 20000)

    def test_mocked_gemini_failure_paths(self):
        for response, expected in [
            (SimpleNamespace(text="invalid JSON"), "Gemini format failed"),
            (SimpleNamespace(text=" "), "empty Gemini response"),
            (TimeoutError("test-only"), "Gemini API failed"),
        ]:
            with self.subTest(expected=expected):
                at = self.reflection("Usage Habit Assessment")
                at.secrets["google"] = {"api_key": "fixture-only"}
                with patch("google.genai.Client") as client:
                    request = client.return_value.models.generate_content
                    if isinstance(response, Exception):
                        request.side_effect = response
                    else:
                        request.return_value = response
                    self.click(at, "Generate Questions with Gemini")
                    self.assertEqual(request.call_count, 2 if isinstance(response, TimeoutError) else 1)
                self.assertIn(expected, notices(at, "info"))
                self.assertEqual(len(at.radio), 8)

    def test_reports_with_and_without_provider(self):
        at = self.reflection("Your Personal Report")
        self.click(at, "Generate Comprehensive Feedback")
        self.assertIn("save a journal entry or submit", notices(at, "warning"))
        self.click(at, "Usage Experience Journal")
        for field, value in zip(at.text_area, ("Read a chapter", "Study assistant", "Checked the source")):
            field.set_value(value)
        self.click(at, "Save Entry")
        self.click(at, "Your Personal Report")
        self.click(at, "Generate Comprehensive Feedback")
        self.assertIn("still work without Gemini", notices(at, "info"))
        at.secrets["google"] = {"api_key": "fixture-only"}
        with patch("google.genai.Client") as client:
            request = client.return_value.models.generate_content
            from test_llm import report
            import json
            request.return_value = SimpleNamespace(text=json.dumps(report("Checked the source")))
            self.click(at, "Generate Comprehensive Feedback")
            request.assert_called_once()
            self.assertIn("Checked the source", request.call_args.kwargs["contents"])
            self.assertIn("Checked the source", notices(at, "text"))

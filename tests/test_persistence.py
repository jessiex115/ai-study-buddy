from pathlib import Path
import os
import subprocess
import sys
from uuid import uuid4

import psycopg
import pytest
from psycopg import sql
from pydantic import ValidationError
from streamlit.testing.v1 import AppTest

from studybuddy.database import migrate
from studybuddy.reflection import FALLBACK_QUESTIONS, JournalEntry, assessment_score
from studybuddy.repository import ReflectionRepository
from studybuddy.service import report_context


@pytest.fixture
def database(monkeypatch):
    if os.environ.get("STUDYBUDDY_TEST_POSTGRES") != "1":
        pytest.skip("Enable the disposable PostgreSQL integration database.")
    name = "studybuddy_test_" + uuid4().hex
    with psycopg.connect(autocommit=True) as admin:
        admin.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(name)))
        try:
            monkeypatch.setenv("PGDATABASE", name)
            monkeypatch.setenv("STUDYBUDDY_DEMO_USER", "demo-a")
            migrate()
            migrate()
            yield ReflectionRepository()
        finally:
            admin.execute(sql.SQL("DROP DATABASE {}").format(sql.Identifier(name)))


def test_models_and_context():
    with pytest.raises(ValidationError):
        JournalEntry(task=" ", tool="tool", usage="example")
    with pytest.raises(ValueError):
        assessment_score(FALLBACK_QUESTIONS, {})
    text, _ = report_context([{"task":"old"}, {"task":"recent", "usage":"example", "tool":"fixture"}], [], {})
    assert "recent" in text and "old" not in text


def test_ownership_and_atomic_writes(database, monkeypatch):
    alice = database
    op = uuid4()
    entry = JournalEntry(task="Synthetic task", tool="fixture", usage="private fixture")
    alice.save_entry(op, entry)
    alice.save_entry(op, entry)
    assert len(alice.entries()) == 1
    answers = {f"q{i}": q["options"][0] for i, q in enumerate(FALLBACK_QUESTIONS)}
    alice.submit(op, "Predefined", FALLBACK_QUESTIONS, answers)
    alice.submit(op, "Predefined", FALLBACK_QUESTIONS, answers)
    assert len(alice.assessments()) == 1
    subprocess.run([sys.executable, "-c", "from studybuddy.repository import ReflectionRepository as R; "
                    "assert len(R().entries()) == len(R().assessments()) == 1"], check=True)
    monkeypatch.setenv("STUDYBUDDY_DEMO_USER", "demo-b")
    bob = ReflectionRepository()
    assert bob.entries() == bob.assessments() == []
    assert not bob.delete_entry(op)
    bob.save_entry(op, JournalEntry(task="Other", tool="fixture", usage="private"))
    bob.submit(op, "Other", FALLBACK_QUESTIONS, answers)
    assert alice.entries()[0]["task"] == "Synthetic task"
    assert alice.assessments()[0]["source"] == "Predefined"
    with alice.connect() as conn:
        events = conn.execute("SELECT * FROM learning_events").fetchall()
        assert len(events) == 4
        assert set(events[0]) == {"id", "learner_id", "event_type", "operation_id", "created_at"}
    def failing_event(conn, operation, kind):
        conn.execute("SELECT 1/0")
    monkeypatch.setattr(alice, "_event", failing_event)
    with pytest.raises(psycopg.errors.DivisionByZero):
        alice.save_entry(uuid4(), entry)
    assert len(alice.entries()) == 1
    assert alice.delete_entry(op)
    assert len(bob.entries()) == 1


def click(app, label):
    next(b for b in app.button if b.label == label).click().run()
    assert not app.exception


def reflection():
    app = AppTest.from_file(Path.cwd() / "Home.py", default_timeout=10).run()
    return app.switch_page("pages/1_AI_Usage_Reflection.py").run()


def test_persistent_ui(database):
    app = reflection()
    click(app, "Usage Experience Journal")
    for field, value in zip(app.text_area, ("Synthetic task", "fixture", "asked for evidence")):
        field.set_value(value)
    click(app, "Save Entry")
    click(app, "Save Entry")
    click(app, "Usage Habit Assessment")
    click(app, "Use Predefined Questions (Instant)")
    for radio in app.radio:
        radio.set_value(radio.options[2])
    click(app, "Submit Assessment")
    click(app, "Submit Assessment")
    restored = reflection()
    click(restored, "Your Personal Report")
    assert restored.metric[0].value == "16/24"
    assert len(restored.session_state["journal_entries"]) == len(database.assessments()) == 1
    restored.switch_page("pages/2_AI_Literacy_Modules.py").run()
    click(restored, "AI Ethics")
    restored.switch_page("pages/1_AI_Usage_Reflection.py").run()
    assert restored.session_state["reflection_module"] == "report"
    assert restored.session_state["selected_module"] == "module2"
    with database.connect() as conn:
        assert len(conn.execute("SELECT DISTINCT event_type FROM learning_events").fetchall()) == 4


def test_connection_error(monkeypatch):
    monkeypatch.setenv("PGHOST", "/missing-studybuddy-socket")
    monkeypatch.setenv("STUDYBUDDY_DEMO_USER", "demo-a")
    app = reflection()
    assert "unavailable" in app.error[0].value
    assert not app.exception


def test_unknown_identity(monkeypatch):
    monkeypatch.setenv("STUDYBUDDY_DEMO_USER", "unknown")
    with pytest.raises(ValueError):
        ReflectionRepository()

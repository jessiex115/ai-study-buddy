"""AI Study Buddy - AI Usage Reflection.

Three modules: Journal, Assessment, Report.
Uses Google Gemini only on explicit user clicks; includes an instant fallback quiz.
Local synthetic learners can persist reflection data in PostgreSQL.
"""

import os
from time import perf_counter
from datetime import datetime
from html import escape

import streamlit as st
from uuid import uuid4
from pydantic import ValidationError
import psycopg
from studybuddy.service import report_context
from studybuddy import llm
from studybuddy.provider import Gemini, Request, Settings
from studybuddy.reflection import FALLBACK_QUESTIONS, JournalEntry, assessment_score
from studybuddy.repository import ReflectionRepository




st.set_page_config(page_title="AI Usage Reflection", layout="wide")
st.markdown(
    """
    <style>
      .reflection-card {
        padding: 1.2rem; border-radius: 10px; background-color: #f8f9fa;
        margin-bottom: 1rem; border-left: 4px solid #1e88e5; color: #222;
      }
    </style>
    """,
    unsafe_allow_html=True,
)


# -------------------------- Gemini helpers --------------------------

def run_task(operation: str, evidence: list[str] | None = None):
    key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
    if not key:
        try:
            key = st.secrets.get("google", {}).get("api_key", "")
        except FileNotFoundError:
            key = ""
    try:
        settings = Settings.load()
    except ValidationError:
        st.error("Invalid LLM settings. Check the server configuration.")
        st.stop()
    return llm.run(Request(operation=operation, evidence=evidence or []), Gemini(key), settings,
                   repo.record_llm if repo else None)


def show_diagnostics(category: str, context: str) -> None:
    st.warning(f"{context} did not complete. Reason: {category}.")


def init_session_state():
    defaults = {
        "reflection_module": None,
        "journal_task": "",
        "journal_tool": "",
        "journal_usage": "",
        "journal_entries": [],
        "habit_questions": [],
        "question_source": "",
        "assessment_issue": None,
        "report_issue": None,
        "api_test_issue": None,
        "api_test_result": "",
        "last_assessment_seconds": None,
        "last_report_seconds": None,
        "user_answers": {},
        "assessment_submitted": False,
        "assessment_version": 0,
        "feedback_text": "",
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


def set_questions(questions: list[dict], source: str, issue=None):
    operation = uuid4()
    if repo:
        db_action(repo.event, operation, "assessment_started")
    st.session_state.assessment_operation = operation
    st.session_state.habit_questions = questions
    st.session_state.question_source = source
    st.session_state.assessment_issue = issue
    st.session_state.user_answers = {}
    st.session_state.assessment_submitted = False
    st.session_state.assessment_version += 1
    st.session_state.feedback_text = ""
    st.session_state.report_issue = None


def db_action(action, *args):
    try:
        return action(*args)
    except psycopg.Error:
        st.error("Reflection storage is unavailable. Check the database and migrations, then retry.")
        st.stop()


init_session_state()
repo = None
history = []
if os.environ.get("STUDYBUDDY_DEMO_USER") is not None:
    try:
        repo = ReflectionRepository()
    except ValueError:
        st.error("Choose a supported synthetic learner in the server configuration.")
        st.stop()
    st.session_state.journal_entries = db_action(repo.entries)
    history = db_action(repo.assessments)
    if "restored" not in st.session_state:
        if history:
            latest = history[0]
            st.session_state.habit_questions = latest["questions"]
            st.session_state.user_answers = latest["answers"]
            st.session_state.question_source = latest["source"]
            st.session_state.assessment_submitted = True
            st.session_state.assessment_operation = latest["id"]
        st.session_state.restored = True

st.title("AI Usage Reflection")
st.write("Reflect on how you use AI for learning and receive feedback based on your responses.")
st.caption(f"Local PostgreSQL demo with synthetic learner {repo.owner}." if repo else "Temporary session storage.")
st.caption("Use synthetic examples. Generating AI feedback sends the latest entry and submitted assessment to Gemini.")
st.markdown("---")

modules = [
    ("Usage Experience Journal", "experience", "Record how you learn with AI"),
    ("Usage Habit Assessment", "assessment", "Reflect on AI habits"),
    ("Your Personal Report", "report", "See your feedback"),
]
for col, (name, key, help_text) in zip(st.columns(3), modules):
    with col:
        if st.button(name, key=f"module_{key}", help=help_text, use_container_width=True):
            if repo and key == "report":
                db_action(repo.event, uuid4(), "report_viewed")
            st.session_state.reflection_module = key
            st.rerun()
st.markdown("---")


# ----------------------------- Journal ------------------------------
if st.session_state.reflection_module == "experience":
    st.header("Usage Experience Journal")
    with st.form("journal_form"):
        st.text_area("1. What learning task did you use AI for?", key="journal_task", placeholder="e.g., reading a long academic article, writing the abstract of an essay, debugging my code")
        st.text_area("2. Which AI tool did you use?", key="journal_tool", placeholder="e.g., ChatGPT, Google Gemini, Claude")
        st.text_area("3. How did you use it?", key="journal_usage", placeholder="e.g., I asked AI to summarize key ideas, brainstorm an outline, or explain a difficult concept")
        save = st.form_submit_button("Save Entry")

    if save:
        task = st.session_state.journal_task.strip()
        tool = st.session_state.journal_tool.strip()
        usage = st.session_state.journal_usage.strip()
        if all((task, tool, usage)):
            try:
                entry = JournalEntry(task=task, tool=tool, usage=usage)
            except ValidationError:
                st.warning("Limit task, tool, and usage to 2000, 200, and 4000 characters respectively.")
                st.stop()
            if st.session_state.get("journal_draft") != entry:
                st.session_state.journal_draft = entry
                st.session_state.journal_operation = uuid4()
            if repo:
                db_action(repo.save_entry, st.session_state.journal_operation, entry)
                st.session_state.journal_entries = db_action(repo.entries)
            elif not any(row.get("id") == st.session_state.journal_operation for row in st.session_state.journal_entries):
                st.session_state.journal_entries.append(dict(entry.model_dump(), id=st.session_state.journal_operation,
                                                             date=datetime.now().strftime("%Y-%m-%d %H:%M")))
            st.session_state.feedback_text = ""
            st.session_state.report_issue = None
            st.success("Journal entry saved.")
        else:
            st.warning("Please complete all three fields.")

    if st.session_state.journal_entries:
        st.subheader("Your Journal Entries")
        for idx, entry in enumerate(reversed(st.session_state.journal_entries), start=1):
            entry_no = len(st.session_state.journal_entries) - idx + 1
            with st.expander(f"Entry {entry_no} — {entry['date']}"):
                st.markdown(
                    '<div class="reflection-card">'
                    f'<p><strong>Task:</strong> {escape(entry["task"])}</p>'
                    f'<p><strong>Tool:</strong> {escape(entry["tool"])}</p>'
                    f'<p><strong>Usage:</strong> {escape(entry["usage"])}</p>'
                    "</div>", unsafe_allow_html=True,
                )

                if repo and st.button("Delete entry", key=f"delete_{entry['id']}"):
                    db_action(repo.delete_entry, entry["id"])
                    st.session_state.feedback_text = ""
                    st.rerun()


# ---------------------------- Assessment ----------------------------
elif st.session_state.reflection_module == "assessment":
    st.header("Usage Habit Assessment")
    st.caption("For personal reflection only; this is not a validated AI-literacy assessment.")

    if not st.session_state.habit_questions:
        st.write("Choose how you'd like to start:")
        left, middle, right = st.columns(3)
        with left:
            test_api = st.button("Test Gemini Connection", use_container_width=True)
        with middle:
            use_gemini = st.button("Generate Questions with Gemini", type="primary", use_container_width=True)
        with right:
            use_predefined = st.button("Use Predefined Questions (Instant)", use_container_width=True)

        if st.session_state.api_test_result:
            st.success(st.session_state.api_test_result)
        if st.session_state.api_test_issue:
            show_diagnostics(st.session_state.api_test_issue, "Connection test")

        if test_api:
            st.session_state.api_test_result = ""
            st.session_state.api_test_issue = None
            with st.spinner("Testing Gemini..."):
                result, trace = run_task("probe")
                if result:
                    st.session_state.api_test_result = "Gemini API returned a response."
                else:
                    st.session_state.api_test_issue = trace.category
            st.rerun()

        if use_predefined:
            set_questions(FALLBACK_QUESTIONS, "Predefined (chosen by user)")
            st.rerun()

        if use_gemini:
            started = perf_counter()
            with st.spinner("Generating questions..."):
                result, trace = run_task("assessment")
                if result:
                    set_questions(result.snapshots(), "Gemini AI (generated successfully)")
                else:
                    reason = {"empty_response": "empty Gemini response", "invalid_structure": "Gemini format failed",
                              "invalid_semantics": "Gemini format failed"}.get(trace.category, "Gemini API failed")
                    set_questions(FALLBACK_QUESTIONS, f"Predefined ({reason})", trace.category)
            st.session_state.last_assessment_seconds = perf_counter() - started
            st.rerun()

    else:
        # Explicit persisted source instead of comparing generated text to fallback text.
        if st.session_state.question_source.startswith("Gemini AI"):
            st.success("Question source: Gemini AI — API generation succeeded.")
        else:
            st.info(f"Question source: {st.session_state.question_source or 'Unknown'}")
        if st.session_state.assessment_issue:
            show_diagnostics(st.session_state.assessment_issue, "Assessment generation")
        if st.session_state.last_assessment_seconds is not None:
            st.caption(f"Last Gemini generation attempt: {st.session_state.last_assessment_seconds:.1f}s")
        st.caption(f"{len(st.session_state.habit_questions)} questions. Select an answer for each.")

        with st.form("assessment_form"):
            for idx, question in enumerate(st.session_state.habit_questions):
                st.markdown(f"**{idx + 1}. {question['text']}**")
                widget_key = f"habit_{st.session_state.assessment_version}_{idx}"
                saved = st.session_state.user_answers.get(f"q{idx}")
                if widget_key not in st.session_state and saved is not None:
                    st.session_state[widget_key] = saved
                st.radio("Your answer", options=question["options"], key=widget_key, index=None)
            submitted = st.form_submit_button("Submit Assessment")
            reset = st.form_submit_button("Reset Assessment")

        if reset:
            st.session_state.habit_questions = []
            st.session_state.user_answers = {}
            st.session_state.assessment_submitted = False
            st.session_state.assessment_issue = None
            st.session_state.question_source = ""
            st.session_state.feedback_text = ""
            st.session_state.report_issue = None
            st.session_state.assessment_version += 1
            st.rerun()

        if submitted:
            answers = {
                f"q{i}": st.session_state.get(f"habit_{st.session_state.assessment_version}_{i}")
                for i in range(len(st.session_state.habit_questions))
            }
            if any(answer is None for answer in answers.values()):
                st.warning("Please answer every question before submitting.")
            else:
                if repo:
                    if st.session_state.assessment_submitted and answers != st.session_state.user_answers:
                        st.warning("Reset the assessment to submit a new attempt.")
                        st.stop()
                    db_action(repo.submit, st.session_state.assessment_operation, st.session_state.question_source,
                              st.session_state.habit_questions, answers)
                st.session_state.user_answers = answers
                st.session_state.assessment_submitted = True
                st.session_state.feedback_text = ""
                st.session_state.report_issue = None
                st.success("Assessment submitted. Open Your Personal Report.")
        elif st.session_state.assessment_submitted:
            st.success("Your submitted assessment is saved.")


# ------------------------------- Report ------------------------------
elif st.session_state.reflection_module == "report":
    st.header("AI Usage Pattern Report")
    st.subheader("Your Journal Entries Summary")
    if st.session_state.journal_entries:
        latest = st.session_state.journal_entries[-1]
        st.write(f"Most recent entry: {latest['date']}")
        st.write(f"Task: {latest['task']}")
        st.write(f"Tool: {latest['tool']}")
        st.write(f"Usage: {latest['usage']}")
        st.write(f"Total entries: {len(st.session_state.journal_entries)}")
    else:
        st.info("No journal entries yet. You can still generate a report from a submitted assessment.")

    if history:
        st.subheader("Assessment history")
        for attempt in history:
            with st.expander(f"{attempt['created_at']} — informal reflection score {attempt['score']}/24"):
                st.caption(f"{attempt['source']} · {attempt['version']}")
                for index, item in enumerate(attempt["questions"]):
                    st.write(item["text"], attempt["answers"][f"q{index}"])
    report_questions = []
    report_answers = {}
    if history:
        report_questions = history[0]["questions"]
        report_answers = history[0]["answers"]
    elif st.session_state.assessment_submitted:
        report_questions = st.session_state.habit_questions
        report_answers = st.session_state.user_answers

    has_assessment = bool(report_questions)
    if has_assessment:
        st.subheader("Your Assessment Results")
        total_score = assessment_score(report_questions, report_answers)
        for idx, question in enumerate(report_questions):
            st.markdown(f"**{idx + 1}. {question['text']}**")
            st.write(f"Your answer: {report_answers[f'q{idx}']}")
        st.metric("Informal AI Usage Reflection Score", f"{total_score}/{3 * len(report_questions)}")
        st.caption("This is an informal self-reported reflection score. It is not a validated measure of AI literacy ability.")
    else:
        st.info("No submitted assessment yet. Complete Usage Habit Assessment to include it.")

    if st.button("Generate Comprehensive Feedback", type="primary"):
        if not (st.session_state.journal_entries or has_assessment):
            st.warning("Please save a journal entry or submit an assessment first.")
        else:
            journal_context, assessment_context = report_context(
                st.session_state.journal_entries,
                report_questions,
                report_answers,
            )
            started = perf_counter()
            evidence = []
            if st.session_state.journal_entries:
                evidence.append(journal_context)
            if has_assessment:
                evidence.append(assessment_context)
            with st.spinner("Generating personalized feedback..."):
                result, trace = run_task("report", evidence)
                st.session_state.feedback_text = result.model_dump() if result else {}
                st.session_state.report_issue = None if result else trace.category
            st.session_state.last_report_seconds = perf_counter() - started

    if st.session_state.last_report_seconds is not None:
        st.caption(f"Last Gemini report attempt: {st.session_state.last_report_seconds:.1f}s")
    if st.session_state.report_issue:
        show_diagnostics(st.session_state.report_issue, "Personal report")
        st.info("Your journal summary and assessment results above still work without Gemini.")
    if st.session_state.feedback_text:
        st.subheader("Personalized Feedback Report (Gemini AI)")
        for field, values in st.session_state.feedback_text.items():
            st.markdown(f"**{field.replace('_', ' ').title()}**")
            for item in values if isinstance(values, list) else [values]:
                st.text(item)

else:
    st.info("Choose one of the three modules above to get started.")

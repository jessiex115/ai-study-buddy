"""Reflection questionnaire and validated learner submissions."""
import json
import re
from pydantic import BaseModel, Field, ConfigDict

QUESTION_COUNT = 8

def parse_questions(raw_text: str) -> list[dict]:
    """Validate the LLM output. The LLM must supply exactly eight A-D questions."""
    clean = raw_text.strip()
    if clean.startswith("```"):
        clean = re.sub(r"^```(?:json)?\s*", "", clean, flags=re.IGNORECASE)
        clean = re.sub(r"\s*```\s*$", "", clean)
    data = json.loads(clean)
    if isinstance(data, dict):
        data = data.get("questions")
    if not isinstance(data, list) or len(data) != QUESTION_COUNT:
        raise ValueError(f"Expected exactly {QUESTION_COUNT} questions")

    validated = []
    for item in data:
        if not isinstance(item, dict):
            raise ValueError("Each question must be an object")
        text = item.get("question")
        options = item.get("options")
        if not isinstance(text, str) or not text.strip():
            raise ValueError("Question text missing")
        if not isinstance(options, list) or len(options) != 4:
            raise ValueError("Exactly four answer options are required")
        for letter, option in zip("ABCD", options):
            if not isinstance(option, str) or not re.match(rf"^{letter}\.\s+\S", option):
                raise ValueError("Options must start with A., B., C., D. in order")
        validated.append({"text": text.strip(), "options": options})
    return validated


def option_score(answer: str) -> int:
    """Informal ordinal reflection score (A=0, B=1, C=2, D=3)."""
    if not isinstance(answer, str) or not re.match(r"^[ABCD]\.\s+", answer):
        raise ValueError("Unexpected option label")
    return "ABCD".index(answer[0])


# ----------------------- Predefined assessment -----------------------
# These are reflection prompts, NOT a psychometrically validated instrument.
FALLBACK_QUESTIONS = [
    {"text": "When AI gives you an answer for an assignment, what do you usually do?", "options": [
        "A. Submit the answer without reading it carefully",
        "B. Read it but rarely check it",
        "C. Check important claims using course materials",
        "D. Verify claims and explain the reasoning in my own words"]},
    {"text": "How do you start a challenging learning task?", "options": [
        "A. Ask AI to complete everything before I try",
        "B. Ask AI for most of the solution",
        "C. Try first and ask AI for targeted hints",
        "D. Plan independently and seek specific feedback when needed"]},
    {"text": "How do you respond when AI makes a mistake?", "options": [
        "A. I usually do not notice",
        "B. I notice but use the answer anyway",
        "C. I correct the answer using another source",
        "D. I investigate the error and adjust my approach"]},
    {"text": "How do you handle private information while using AI?", "options": [
        "A. I paste personal details without thinking",
        "B. I occasionally remove sensitive details",
        "C. I usually remove sensitive details before sharing",
        "D. I assess the tool's privacy limits and share only necessary information"]},
    {"text": "How do you use AI-generated explanations when studying?", "options": [
        "A. Memorize them without understanding",
        "B. Read them and move on",
        "C. Compare them to class notes",
        "D. Test my understanding by explaining or applying the concept"]},
    {"text": "How do you acknowledge AI assistance in academic work?", "options": [
        "A. I ignore disclosure requirements",
        "B. I disclose AI use only if asked",
        "C. I follow my course's AI-use rules",
        "D. I follow course rules and clearly distinguish my work from AI help"]},
    {"text": "How do you decide whether to trust an AI answer?", "options": [
        "A. Trust confident wording",
        "B. Trust it if it sounds plausible",
        "C. Check important details against reliable sources",
        "D. Evaluate evidence, uncertainty, and source quality before using it"]},
    {"text": "How often do you reflect on whether AI is helping you learn?", "options": [
        "A. Never",
        "B. Only when I encounter difficulties",
        "C. Occasionally review what I learned myself",
        "D. Regularly reflect on when AI helps or replaces my own thinking"]},
]



class JournalEntry(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    task: str = Field(min_length=1, max_length=2000)
    tool: str = Field(min_length=1, max_length=200)
    usage: str = Field(min_length=1, max_length=4000)


def assessment_score(questions: list[dict], answers: dict[str, str]) -> int:
    if len(questions) != QUESTION_COUNT or len(answers) != QUESTION_COUNT:
        raise ValueError("Complete all eight questions.")
    total = 0
    for index, question in enumerate(questions):
        answer = answers.get(f"q{index}")
        if answer not in question["options"]:
            raise ValueError("Choose an available answer.")
        total += option_score(answer)
    return total

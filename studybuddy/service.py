"""Compose the explicitly requested Gemini report from bounded reflection data."""


def report_context(entries: list[dict], questions: list[dict], answers: dict) -> tuple[str, str]:
    journal = "No journal entries"
    if entries:
        latest = entries[-1]
        journal = f"Task: {latest['task']}; Tool: {latest['tool']}; Usage: {latest['usage']}"[:6400]
    assessment = "\n".join(
        f"Q: {question['text'][:500]}\nA: {answers[f'q{i}'][:500]}"
        for i, question in enumerate(questions)
    )
    return journal, assessment or "No submitted assessment"

"""Replay synthetic responses without network, credentials or persistent writes."""
import json
from statistics import mean

from studybuddy.llm import run
from studybuddy.prompts import DIMENSIONS
from studybuddy.provider import MockProvider, Reply, Request, Settings


def questions():
    dimensions = sorted(DIMENSIONS)
    return {"questions": [
        {"question": f"Fixture question {i}?", "dimension": dimensions[i % len(dimensions)],
         "options": ["One", "Two", "Three", "Four"]} for i in range(8)
    ]}


if __name__ == "__main__":
    outputs = [json.dumps(questions()), "{}", ""]
    traces = [run(Request(operation="assessment"), MockProvider([Reply(text)]), Settings())[1]
              for text in outputs]
    print(json.dumps({
        "provider": "mock", "requests": len(traces),
        "generated": sum(t.outcome == "generated" for t in traces),
        "fallback": sum(t.outcome == "fallback" for t in traces),
        "mean_local_attempt_ms": mean(t.attempts[0].latency_ms for t in traces),
        "observed_tokens": None
    }, indent=2))

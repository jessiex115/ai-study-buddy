import json
from types import SimpleNamespace
from unittest.mock import Mock, patch

import pytest

from studybuddy.llm import run
from studybuddy.provider import Gemini, MockProvider, ProviderError, Reply, Request, Settings


from evaluation.replay import questions


def report(quote):
    return dict(usage_patterns=[quote], strengths=[], areas_for_improvement=[],
                recommended_strategies=["Verify a claim against course notes."], suggested_resources=[],
                limitations="Based only on the submitted self-report.")


@pytest.mark.parametrize("case,expected", [
    ("valid","valid"), ("json","invalid_structure"), ("missing","invalid_structure"),
    ("duplicate","invalid_semantics"), ("option","invalid_semantics"), ("dimension","invalid_semantics"),
    ("long","invalid_structure"), ("empty","empty_response"), ("oversized","invalid_structure")])
def test_question_contract(case, expected):
    payload = questions()
    items = payload["questions"]
    if case == "missing": del items[0]["dimension"]
    if case == "duplicate": items[1]["question"] = items[0]["question"].upper()
    if case == "option": items[0]["options"][1] = "one"
    if case == "dimension":
        for item in items: item["dimension"] = "privacy"
    if case == "long": items[0]["question"] = "x"*321
    raw = {"json":"{", "empty":" ", "oversized":"x"*32001}.get(case,json.dumps(payload))
    value, trace = run(Request(operation="assessment"), MockProvider([Reply(raw)]), Settings())
    assert trace.category == expected
    assert trace.outcome == ("generated" if value else "fallback")
    assert trace.attempts[0].total_tokens is None


@pytest.mark.parametrize("category,count", [("authentication",1),("rate_limit",2),("timeout",2)])
def test_retry(category,count):
    _, trace = run(Request(operation="assessment"), MockProvider([ProviderError(category)]*2), Settings())
    assert len(trace.attempts) == count
    assert trace.category == category


def test_report_grounding_input_and_sink_failure(caplog):
    adapter = MockProvider([Reply(json.dumps(report("unseen"))),Reply(json.dumps(report("fixture")),4,6,10)])
    request = Request(operation="report",evidence=["fixture"])
    assert run(request,adapter,Settings())[1].category == "invalid_semantics"
    sink = Mock(side_effect=RuntimeError("private fixture"))
    result, trace = run(request,adapter,Settings(),sink)
    assert result and len(trace.attempts)==1 and trace.attempts[0].total_tokens==10
    assert "private fixture" not in caplog.text
    assert run(Request(operation="report",evidence=["x"*15001]),adapter,Settings())[1].category=="invalid_input"


def test_adapter_usage_and_redaction(caplog):
    with patch("google.genai.Client") as client:
        generate = client.return_value.models.generate_content
        generate.side_effect = [SimpleNamespace(text='{"status":"OK"}',usage_metadata=SimpleNamespace(
            prompt_token_count=4,candidates_token_count=6,total_token_count=10)), RuntimeError("private fixture")]
        req = Request(operation="probe")
        assert run(req,Gemini("fixture"),Settings())[1].attempts[0].input_tokens == 4
        assert generate.call_args.kwargs["config"].response_json_schema
        assert run(req,Gemini("fixture"),Settings())[1].category == "provider_failure"
        assert "private fixture" not in caplog.text
        assert run(req,Gemini(""),Settings())[1].attempts == []


def test_pinned_sdk_offline_transport():
    """Exercise the real SDK serializer and metadata decoder without network access."""
    import httpx2
    from google import genai
    real_client = genai.Client

    def respond(request):
        body = json.loads(request.content)
        config = body["generationConfig"]
        assert config["responseMimeType"] == "application/json"
        assert "responseJsonSchema" in config and "systemInstruction" in body
        return httpx2.Response(200, json={
            "candidates":[{"content":{"role":"model","parts":[{"text":json.dumps(questions())}]}}],
            "usageMetadata":{"promptTokenCount":11,"candidatesTokenCount":17,"totalTokenCount":28}
        })

    def make_client(*, api_key, http_options):
        http_options.httpx_client = httpx2.Client(transport=httpx2.MockTransport(respond))
        return real_client(api_key=api_key, http_options=http_options)

    with patch("google.genai.Client",side_effect=make_client):
        result, trace = run(Request(operation="assessment"), Gemini("synthetic"), Settings())
    assert result and trace.attempts[0].total_tokens == 28


@pytest.mark.parametrize("code,category", [(401,"authentication"),(403,"authentication"),(429,"rate_limit"),(500,"provider_failure")])
def test_adapter_status_classes(code, category, caplog):
    with patch("google.genai.Client") as client:
        error = RuntimeError("sensitive diagnostic")
        error.code = code
        client.return_value.models.generate_content.side_effect = error
        value, trace = run(Request(operation="probe"), Gemini("fixture"), Settings(attempts=1))
    assert value is None and trace.category == category
    assert "sensitive diagnostic" not in repr(trace) + caplog.text

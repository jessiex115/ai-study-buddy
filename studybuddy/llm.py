"""Run one bounded learning task and record metadata once after completion."""
from collections.abc import Callable
from datetime import datetime, timezone
import logging
import time
from dataclasses import dataclass, field
from uuid import UUID, uuid4

from pydantic import ValidationError

from .prompts import TASKS, Contract, validate_meaning
from .provider import Provider, ProviderError, Reply, Request, Settings


@dataclass
class Attempt:
    number: int
    outcome: str
    latency_ms: float
    received: bool
    input_tokens: int | None
    output_tokens: int | None
    total_tokens: int | None
    started_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


@dataclass
class Trace:
    operation: str
    provider: str
    model: str
    version: str
    request_id: UUID = field(default_factory=uuid4)
    started_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    attempts: list[Attempt] = field(default_factory=list)
    outcome: str = "failed"
    category: str = "provider_failure"


def run(request: Request, adapter: Provider, settings: Settings, record: Callable[[Trace], None] | None = None) -> tuple[Contract | None, Trace]:
    task = TASKS[request.operation]
    trace = Trace(request.operation, adapter.name, settings.model, task.version)
    value = None
    if (any(not item.strip() for item in request.evidence) or sum(map(len, request.evidence)) > 15000
            or bool(request.evidence) != (request.operation == "report")):
        trace.category = "invalid_input"
    elif not adapter.available:
        trace.category = "missing_key"
    else:
        for number in range(settings.attempts):
            attempt_timestamp = datetime.now(timezone.utc)
            started = time.monotonic()
            reply = Reply("")
            received = False
            try:
                reply = adapter.generate(request, settings)
                received = True
                if not reply.text.strip():
                    trace.category = "empty_response"
                elif len(reply.text) > 32000:
                    trace.category = "invalid_structure"
                else:
                    candidate = task.schema.model_validate_json(reply.text)
                    if validate_meaning(candidate, request.evidence):
                        value = candidate
                        trace.category = "valid"
                    else:
                        trace.category = "invalid_semantics"
            except ValidationError:
                trace.category = "invalid_structure"
            except ProviderError as exc:
                allowed = {"timeout","rate_limit","authentication","provider_failure"}
                trace.category = exc.args[0] if exc.args and exc.args[0] in allowed else "provider_failure"
            except Exception:
                trace.category = "provider_failure"
            trace.attempts.append(Attempt(number + 1, trace.category, (time.monotonic()-started)*1000,
                                          received, reply.input_tokens, reply.output_tokens, reply.total_tokens, attempt_timestamp))
            if trace.category not in {"timeout", "rate_limit"} or number + 1 == settings.attempts:
                break
            time.sleep(0.2 * (2 ** number))
    if value is not None:
        trace.outcome = "generated"
    elif request.operation != "probe":
        trace.outcome = "fallback"
    if record:
        try:
            record(trace)
        except Exception:
            logging.getLogger(__name__).warning("LLM telemetry storage unavailable")
    return value, trace

# Reflection LLM service and evaluation

The page invokes probe, assessment, or report through studybuddy/llm.py. Each request carries an operation and bounded evidence. Gemini is the real adapter. MockProvider supplies deterministic replies or classified exceptions to the same pipeline. A provider reply carries transient text and optional observed token counts. Only sanitized metadata crosses the telemetry boundary.

## Contracts and failure behavior

The registry in studybuddy/prompts.py identifies each task by operation and prompt version. It defines system instructions, expected user data, and a Pydantic output schema. The adapter uses the pinned google-genai SDK generate_content method, a separate system instruction, application/json MIME type, and native response_json_schema. Tests exercise actual SDK serialization and decoding against a local mock transport. Model/account availability requires a live check. [Gemini structured outputs](https://ai.google.dev/gemini-api/docs/structured-output) and [model information](https://ai.google.dev/gemini-api/docs/models/gemini-3.5-flash-lite).

| Task | Inputs and output | Validation and recovery |
| --- | --- | --- |
| Probe v1 | Empty object. Returns a literal OK status. | Invalid or unavailable response produces a connection diagnostic. |
| Assessment v2 | Empty object. Eight items with a question, dimension, and four unlabeled choices. | Enforce strict fields and types, 1–320 characters per text, all six blueprint dimensions, distinct normalized questions and options, and no pre-applied choice letters. The application attaches A–D labels. Failure uses the existing predefined questionnaire. Existing snapshots retain their original shapes. |
| Report v2 | Latest journal and choices from one submitted assessment. Six sections cover usage patterns, strengths, improvement areas, strategies, resources, and limitations. | Evidence quotations must occur in the submitted context. Optional evidence sections may be empty. Strategies and in-app resources use fixed allowed values. The client renders returned text as plain text. On failure the local report summary stays available. |

Schema checks establish shape. Content checks enforce coverage, normalized uniqueness, and quotation provenance. Human review is still needed for the ordering of reflection options, relevance of recommendations, interpretation of excerpts, educational quality, and validity of self-report measures.

Separate instructions from evidence, cap the submitted context, and grant the model no tools, database access, or ability to write progress. Delimiters and system instructions alone cannot guarantee injection resistance. The service limits evidence to 15,000 characters and rejects responses exceeding 32,000 characters. The UI further reduces context to the latest entry and at most eight saved choices.

## Configuration and telemetry

The default model is gemini-3.5-flash-lite. Set STUDYBUDDY_LLM_MODEL, STUDYBUDDY_LLM_TIMEOUT_MS, STUDYBUDDY_LLM_MAX_OUTPUT_TOKENS, STUDYBUDDY_LLM_ATTEMPTS, or optionally STUDYBUDDY_LLM_TEMPERATURE on the server. Choose a model that supports JSON schema. The default uses the model's own sampling temperature. The default per-attempt timeout is 20 seconds with a 4,096-token output cap. Timeout and rate-limit faults permit one retry by default with bounded exponential delay. The SDK retry policy permits one attempt per service attempt.

Credentials can come from GEMINI_API_KEY, GOOGLE_API_KEY, or the existing ignored Streamlit secrets configuration. The local demo records traces only when PostgreSQL mode is configured. A telemetry write failure emits a constant warning after the provider loop. The operation result is preserved. Missing telemetry can bias the aggregates. No prices or costs are inferred.

## Reproduce the measurements

Run the fixture replay from the repository root with `.venv/bin/python -m evaluation.replay`. It sends three synthetic questionnaire cases to MockProvider and reports local attempt time. With the database environment loaded, run `.venv/bin/python -m evaluation.metrics` to execute the SQL against recorded data. Empty results mean there are no recorded requests.

Metrics are grouped by provider and operation. Query live calls using the Gemini group only. A manually chosen predefined questionnaire creates no LLM request. Missing credentials create one failed or fallback pipeline outcome and zero provider attempts.

| Metric | Calculation |
| --- | --- |
| Provider call count and success rate | Count attempt rows including retries. Divide attempts that returned a reply by all attempts. An empty or invalid reply still counts as received. |
| First-pass structured output validity | Fraction of first attempts that passed schema and semantic checks. Includes first-attempt transport failures and excludes requests without an attempt. |
| Pipeline success and fallback rates | Generated and fallback outcomes, respectively, divided by all service requests. Probe failures are counted as failed. |
| Latency | Mean and continuous p50/p95 of attempt elapsed milliseconds, including SDK work and response validation. Excludes inter-attempt delay, UI and telemetry persistence. |
| Token use | Mean of available SDK prompt, candidate, and total counters, independently, per attempt. Missing counters remain NULL. Total can include other model tokens. |
| Retries | Attempt number minus one. The compound attempt ID consists of request UUID and attempt number. |

The deterministic SQL fixture has two mock requests and two attempts with assigned durations of 10 and 30 ms. Expected rates are 50% provider success, 0% first-pass validity, 50% generated and 50% fallback. Expected mean and p50 are 20 ms and p95 is 29 ms. Assigned input/output/total tokens are 4/6/10 for one attempt and unknown for the other. These are arithmetic checks. Live Gemini latency, quality, token use and cost await a separately authorized live run.

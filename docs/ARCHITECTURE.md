# Proposed system architecture

The baseline is six Streamlit scripts with session-local state and one Gemini integration. The target keeps Streamlit and introduces domain services inside the Python application. Each service can be tested without a Streamlit runtime. The first migration moves the reflection flow through those boundaries while preserving the existing pages and fallback.

## Components and data flow

```mermaid
flowchart LR
    Learner["Learner"] --> UI["Streamlit pages"]
    UI --> Identity["Session and verified identity"]
    UI --> Services["Application services"]
    Identity --> Services
    Services --> Tutor["Tutor policy and tool routing"]
    Services --> Practice["Reflection, practice, recommendations"]
    Services --> Ingest["Document ingestion"]
    Tutor --> Retrieval["Scoped retrieval and citation mapping"]
    Tutor --> AI["Gemini adapters and output validation"]
    Practice --> AI
    Ingest --> AI
    Ingest --> Storage["PostgreSQL and pgvector"]
    Retrieval --> Storage
    Practice --> Storage
    Services --> Storage
    Services --> Events["Analytics and model-call metadata"]
    AI --> Events
    Events --> Storage
    Storage --> Dashboard["Progress and product views"]
    Dashboard --> UI
    Benchmark["Offline evaluation runner"] --> Tutor
    Benchmark --> Retrieval
```

- **UI** uses Streamlit forms and navigation. Session state holds widget drafts, selected pages, and the active conversation ID. Persistent learners recover saved state through services.
- **Application services** receive explicit learner scope and typed commands. They own validation, idempotency, writes, and transaction boundaries. Model suggestions remain proposals until the relevant learner action and policy checks authorize persistence.
- **AI adapters** encapsulate Gemini model IDs, timeouts, bounded transient retries, prompt versions, Pydantic contracts, and usage metadata. Configure a fake adapter for offline tests and demos. Validate schema, length, allowed IDs, and task invariants before rendering.
- **Repositories** encapsulate parameterized SQL and migrations. The service role has limited privileges. Use server-derived learner IDs on all private access paths. For multi-learner hosting, enforce PostgreSQL row policies for the application role with transaction-scoped identity and test connection reuse and background jobs.
- **Evaluation** calls the same service and retrieval interfaces with versioned corpora and synthetic or authorized public examples. It uses a separate fixture database or schema and writes reproducible artifacts without private learner data.

## Storage design

Keys and constraints below are proposed. Start with learner, reflection, assessment, and usage metadata migrations. Add other tables when their feature lands. Store UTC timestamps and use surrogate keys. Where a child has its own learner column, enforce parent ownership through a composite foreign key or an equivalent validated constraint.

| Record | Key fields and relationships |
| --- | --- |
| `learners`, `learning_goals` | Internal learner ID, verified issuer and subject pair when identity is enabled, goal, skill tag, and status. |
| `reflection_entries`, `habit_assessments` | Learner ID, journal or item responses, question source and version, submitted timestamp, self-report score when present. |
| `conversations`, `messages` | Owner, conversation ID, role, content, intent, tutoring mode, prompt version, and user-visible citations. Retention and deletion apply to message content and derived summaries. |
| `documents`, `document_chunks` | Owner or explicitly curated scope, checksum, source metadata, extraction status, page or text offsets, chunk order, embedding model/version, and vector. One ingestion version per owner and checksum. |
| `challenges`, `attempts`, `skill_observations` | Challenge and rubric version, initial difficulty, learner submission, evidence spans, bounded dimension scores, scorer type, and eligibility for adaptation. Completed attempts are idempotent. |
| `recommendations` | Learner, referenced evidence, rule version, reason, target activity, and choice or completion state. |
| `learning_events`, `llm_calls` | Pseudonymous learner or session ID as needed, event name/version, time and outcome, request ID, operation, model, latency, available token counters, and rate-card version for cost estimates. No raw content in operational events. |

Delete private chunks and stored source files together with document references. Define behavior for historical citations to deleted sources and verify that cached context is invalidated. Restrict raw learner content to its feature storage. Keep retention settings configurable and test deletion across related records.

## Copilot and RAG workflows

1. Validate the request, mode, active conversation, and scope on the server. Use explicit mode changes and deterministic rules first. Use schema-constrained Gemini intent classification for ambiguous or mixed requests. Fall back to a clarifying question at low confidence.
2. Build a token-bounded context from recent turns, a versioned summary for older turns, a minimal goal/skill view, and authorized evidence. Treat all three sources as data. The system policy owns tutoring strategy, tool permissions, and reveal rules.
3. Ingestion checks file type, input limits, and parse status, then segments extracted text at page or section boundaries with modest overlap. Preserve page or text offsets. Start with an author-owned or licensed curated corpus and text-bearing PDF or UTF-8 text. Fail clearly for image-only or encrypted PDFs. Record document and embedding versions so reindexing is repeatable. Explain provider data flow before sending any private excerpts or embeddings input.
4. Scope document candidates before distance ordering. Start with exact pgvector queries at small corpus size and retain a lexical SQL baseline. Produce a bounded context with stable source IDs, provenance, and excerpts. Compare chunking, top-k, and lexical versus semantic retrieval before adding hybrid ranking or approximate indexes.
5. Generate a typed response such as a hint, next question, explanation, quiz, or feedback. Resolve cited IDs to the retrieved set server-side and render citations from stored metadata. When evidence is missing, explicitly surface the gap. During active practice apply the reveal policy and a conservative response fallback.

## Function Calling and failure handling

Use one bounded Gemini Function Calling loop after the underlying services are independently tested. The dispatcher validates tool arguments, model-supplied IDs, per-request call limits, and learner scope. It exposes only allowlisted retrieval and profile reads, generation/evaluation proposals, and recommendations. Progress writes occur through an explicit application action or an idempotent workflow transition authorized by the application. A provider response cannot grant itself a permission, run learner code, or set database scope.

Capture sanitized outcome categories such as timeout, rate limit, provider failure, invalid output, or missing evidence. Apply a total deadline and retry only transient conditions when safe. Use verified metadata for timing and token use, with missing fields represented explicitly. Never treat an unmeasured cost as zero.

## Stack decisions

| Adopt or defer | Reason and alternative |
| --- | --- |
| Python, Streamlit, `google-genai`, Pydantic | Reuse the current UI and provider. Typed requests and outputs make provider failures testable. FastAPI or React/Next.js becomes relevant with a second client, independently deployed backend, or a concrete UI constraint. |
| Local PostgreSQL and pgvector | One transaction and access boundary for learner history and scoped search. SQLite is useful for a local-only prototype but adds a later migration for multi-learner deployment and vector search. ChromaDB would introduce a second store and cross-store deletion paths. Evaluate Supabase for approved managed hosting and authentication. |
| Streamlit OIDC for hosted identity | Start local with a synthetic identity and a test-only second user. An OIDC identity establishes who the learner is. Application authorization and database policies still govern which records can be accessed. |
| Native Function Calling with explicit dispatch | Small bounded workflows can be traced and tested in Python. Consider LangGraph if branching, checkpoints, or resumable workflows become materially harder to maintain. |
| SQL, Streamlit charts, optional Pandas and Plotly | Compute documented metrics in SQL and use native charts for initial trends. Add Pandas for analysis needs and Plotly for interactions that improve interpretation. |
| Pytest, Streamlit AppTest, GitHub Actions | Cover business rules, provider failures, and UI regression locally and in offline CI. Use an owned evaluation harness with transparent metrics first. Evaluate Ragas or another library only if it adds a useful, human-calibrated evaluator. |
| Docker Compose for development data services | Use local reproducible infrastructure before choosing a managed deployment. Add an app image when staging and production requirements justify it. |

Implementation references for [Streamlit authentication](https://docs.streamlit.io/develop/concepts/connections/authentication), [Gemini structured outputs](https://ai.google.dev/gemini-api/docs/structured-output), [Gemini Function Calling](https://ai.google.dev/gemini-api/docs/function-calling), and [pgvector queries and filtering](https://github.com/pgvector/pgvector).

## Implemented in Phase 1A

The Reflection page now uses studybuddy/reflection.py for questionnaire parsing and scoring, service.py for bounded report context, provider.py for the Gemini boundary, and repository.py for owner-scoped transactions. database.py applies the SQL migrations. Local demo identity comes from a server environment allowlist. The database and event contracts are documented in [Reflection storage](DATABASE.md). An absent demo setting selects temporary session mode. A configured but unavailable database returns a visible error and preserves the draft for retry. Verified identity, RLS, LLM observability, and vector retrieval remain future work.

## Implemented in Phase 1B

Reflection now calls a typed provider boundary through llm.py. prompts.py versions the output contracts. Gemini and mock adapters share validation and recovery. Only metadata flows to PostgreSQL after a final outcome. See [service and evaluation](LLM_SERVICE.md).

# Development log

## 2026-12-09 — Phase 0 repository audit and planning

### Baseline and decisions

- Reviewed the local export and fetched the original GitHub history into the existing Mac workspace. The files matched the upstream prototype at `ae14fe1`. The initial workspace had no app changes to preserve. Reused the checkout and created `develop` from `origin/main` under the updated workflow, carrying the earlier ignore-file edit forward.
- Installed the prototype dependencies in `.venv` on Python 3.12.5. Expanded `.gitignore` for local credentials, virtual environments, database files, and generated Python files.
- Kept the current Streamlit app source and requirements intact. Proposed a modular monolith with a persistent Usage Reflection slice as the first implementation milestone.
- Wrote the [audit](PROJECT_AUDIT.md), [PRD](PRD.md), [architecture](ARCHITECTURE.md), [roadmap](ROADMAP.md), and [repository guidance](../AGENTS.md).

### Verification

- `pip check` passed in the workspace environment. The local application and health URLs returned HTTP 200 with Streamlit bound to loopback. The temporary test server was stopped after verification.
- Ran 12 Streamlit AppTest checks in a temporary audit harness against the existing app. Checks covered navigation, journal validation and session loss, assessment and score, mock Gemini success and failure paths, report behavior, literacy state collision, static challenge limitations, and forum state and widget errors. All checks passed, including assertions that reproduced known defects.
- Reviewed Git history and public deployment configuration without changing either. The public endpoint returned HTTP 303. No paid provider calls or evaluation experiments ran.

### Open at handoff

- Owner confirms Phase 1 scope and handles the previously flagged historical credential exposure. Online Gemini behavior needs a newly authorized secure configuration and synthetic input when a live test is approved.
- A checked-in regression test suite, dependency lock, database migrations, and CI are Phase 1 deliverables. Live hosting settings and Python 3.11 compatibility still need separate verification.
- The next proposed milestone is [persistent Usage Reflection](ROADMAP.md#recommended-first-implementation-milestone). Implementation begins after owner confirmation.

## 2026-12-09 — Phase 1A persistent Reflection

Implemented local PostgreSQL migrations, two server-configured synthetic learners, scoped journal history and deletion, immutable questionnaire snapshots, and transactional events. Fresh sessions restore submitted results. Reports send at most the latest entry and one submitted assessment to the optional provider. Reflection now owns its page selection state independently of Literacy.

The P0 historical key incident has owner-reported remediation. The owner reported deleting the old key in Google AI Studio and believes the replacement is active. Deployment secrets, provider status and billing were not inspected. The acceptance suite used simulated responses and no-key fallbacks.

Docker Compose started PostgreSQL 16 on loopback. The migration ran on an empty volume and on disposable integration databases. Initial results were seven passing tests and two AppTest path failures. Correcting the harness entry point and expanding coverage produced 13 passing tests with three passing subtests, zero failures and zero skips. A fresh Python process recovered both records. Tests also exercised duplicate submissions, rollback after an actual SQL error, foreign-owner access attempts, session restoration, event fields, database outage, and page navigation. Dependency consistency passed. Live Gemini and production authentication remain unverified.

Milestone 1B awaits owner approval. Its proposed scope is a typed provider contract, structured responses, and privacy-conscious call metrics.

## 2026-12-09 — Phase 1B structured LLM service

Delivered versioned assessment, evidence-bound report and connection-probe contracts, native JSON Schema requests, strict output checks and bounded transient retries. Added metadata-only request and attempt storage, a deterministic replay, and operational metrics SQL. The existing offline quiz, stored snapshots and report summaries remain available.

The full suite passed 34 tests and three subtests with zero skips using PostgreSQL 16, Streamlit AppTest and the pinned google-genai 3.8.0 SDK. Clean-database and populated Phase 1A migration tests passed. The upgrade test compared an entire historical assessment before and after migration and reopened its score through the page. The SDK transport test encoded the schema and decoded synthetic usage metadata locally. Telemetry idempotency, write failures, and aggregate calculations have regression coverage.

One three-case mock replay generated one accepted questionnaire and used fallback twice. Its observed mean local attempt latency was 0.210 ms. No token metadata was supplied. The separate metrics SQL fixture uses assigned timings and token values to verify the arithmetic. The development database aggregate query returned no rows. No local Gemini credential was detected in the active environment or Streamlit secrets configuration. Live generation, latency, usage and cost remain unmeasured. No deployment configuration was changed.

Phase 1C awaits owner confirmation.

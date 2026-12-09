# Phase 0 project audit

Audited on 2026-12-09 against upstream `main` at `ae14fe10ef20bb0a87aa99b056f38eb2a5214b3c`. [Baseline source](https://github.com/jessiex115/AI-Study-Buddy/tree/ae14fe10ef20bb0a87aa99b056f38eb2a5214b3c)

## Repository and environment

The active Mac directory initially contained an empty Git repository. A local capstone export supplied the first read-through. Its application, dependency, and configuration files matched the fetched upstream baseline byte for byte. Git history was fetched into the existing workspace and then checked again. It held 60 reachable commits at the baseline. The existing checkout was reused for Phase 0. Pending ignore-file changes carried forward to the new local `develop` branch based on `origin/main`.

| Area | Baseline evidence |
| --- | --- |
| Application | `Home.py` links to five pages via Streamlit's built-in multipage routing. The reflection page also contains provider setup, prompts, parsing, scoring, and session state. Other pages render largely static content or manipulate session-local data. |
| Dependencies | `requirements.txt` lists only unpinned `streamlit` and `google-genai`. There is no dependency lock or Python runtime declaration at the app entry point. Recent history moved from the previous Google SDK to `google-genai` and updated model names and failure handling. |
| Persistence | Journal, assessment, progress, and forum data live in `st.session_state`. There is no database, authentication, durable learning history, or shared forum. |
| Deployment | The README identifies Streamlit Community Cloud. The devcontainer declares Python 3.11, installs Streamlit twice, runs a mutable OS upgrade path when `packages.txt` exists, and disables CORS and XSRF protection when starting the server. There is no checked-in deployment workflow or container for the production app. The public URL responded with HTTP 303 to a read-only request. Hosting settings and interactive behavior remain unverified. [Prototype URL](https://ai-studybuddy.streamlit.app) |
| Tests and tooling | The baseline tree contains neither an automated test suite nor a CI workflow. One Finder metadata file is tracked. Phase 0 added ignore rules for credentials, environments, generated Python files, and local databases. Existing tracked files were preserved. |

Local verification ran on macOS arm64 with Python 3.12.5, Streamlit 1.68.0, and `google-genai` 3.8.0 in `.venv`. Both dependencies installed from the existing manifest, and `pip check` found no broken requirements. Python 3.11 devcontainer compatibility remains unverified. These versions describe the tested environment. Phase 1 owns the dependency lock.

### Run locally

From the repository root, use the existing `.venv` or create it on a fresh checkout. The application shell and predefined assessment work without a Gemini key.

```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m pip check
.venv/bin/python -m streamlit run Home.py --server.address=127.0.0.1
```

The source currently expects `google.api_key` in the ignored `.streamlit/secrets.toml`. An authorized provider test should use a fresh scoped local credential and synthetic inputs. Verify availability and billing before making live calls.

## Feature verification

The local Streamlit server returned HTTP 200 for both the application shell and `/_stcore/health`. A temporary Streamlit AppTest harness ran 12 checks twice, including a final run against the workspace `.venv`. The checks used the application entry point and covered the UI state transitions below. Three mock failure paths were grouped as subtests. Passing defect checks confirm the listed defects were reproduced. Browser visuals and deployment parity are outside this test evidence.

| Feature | Verified state | Findings |
| --- | --- | --- |
| Home and About | Implemented | The home screen, a Quick Navigation action, and all five page routes rendered. About and educational theory content are static. |
| Usage Experience Journal | Implemented, session-only | Required fields, save, and report summary worked. A fresh session had no entries. Journal display escapes user text when interpolating it into HTML. |
| Usage Habit Assessment | Implemented, with fallback | Eight predefined items, incomplete-submit validation, score calculation, navigation back with saved choices, and reset worked. Gemini success and fallback paths were verified using fixtures. The A–D score is ordinal self-report, and no evidence supports interpreting it as a validated measure of ability. |
| Personal report | Implemented, provider-dependent feedback | Summary and score remain visible when the provider is unavailable. With a mocked response, feedback rendered and the expected journal context reached the mocked boundary. There is no offline narrative generator. |
| AI Literacy Modules | Implemented content and checklist, placeholder resources | All four modules are defined. The checklist retained progress while switching modules in the same session. Resource cards link to `#`. The reflection page and modules page overwrite the same `selected_module` value. Navigating between them reproduced a lost module selection. |
| Challenges and Activities | Static exercise UI | Writing, reading, coding, and ethics screens accept submissions and show preset messages. Reading accepted the untouched prefilled instruction as a response. Coding and ethics accepted placeholder text and returned praise. No grading, code execution, difficulty adaptation, or persisted attempt exists. |
| Community Forum | Session-only prototype | Post, reply, answer, vote, and save paths ran in a session. A fresh session saw no posts. Repeated votes increment the same counter, duplicate titles caused a duplicate widget-key exception, and Discuss stored a selected resource without rendering a discussion. No shared identity or moderation exists. |
| Target 2.0 capabilities | Planned | Multi-turn tutoring, RAG, learner identity/history, adaptive task scoring, Function Calling, analytics, and evaluations are absent from the baseline. |

## Gemini integration

[`pages/1_AI_Usage_Reflection.py`](../pages/1_AI_Usage_Reflection.py) makes calls only after an explicit click. It creates a `google-genai` client per call for the hard-coded `gemini-3.5-flash-lite` model, requests low thinking, and specifies a 20-second HTTP timeout and one attempt. The provider lists the model ID in its catalog. Account access, quota, billing, and real response quality were unverified locally. [Gemini model catalog](https://ai.google.dev/gemini-api/docs/models)

- The connection check asks for `OK` but treats any non-empty text as success.
- The assessment prompt requests eight questions on responsible AI use and four ordered answers. The parser can strip Markdown fences and verifies basic shape, length, and A–D prefixes. It cannot establish that options are distinct, ordered by reflection quality, non-duplicative, or balanced across dimensions. Provider-native structured output and semantic validation are absent.
- The report delimits learner data and asks for constructive feedback with five headings, but sends all current-session journal entries and submitted assessment answers as prompt text. Marker text and the instruction to treat it as data are a weak boundary. Report output is accepted as free-form Markdown. The UI discloses that this action sends data to Gemini.
- The assessment has distinct fallbacks for empty, malformed, and failed requests. The report retains local results on failure. Sanitized diagnostic fields and per-attempt timers are shown in the UI. Broad exception logging can still carry provider exception text into logs. Token counting, cost, failure aggregation, and request budgets are absent.
- AppTest used fake SDK responses for successful connection and assessment, report feedback, malformed JSON, an empty response, and a timeout. The missing-key run verified that the SDK client was never constructed and that the assessment used its predefined fallback. No live provider requests were made.

## Risks and disposition

| Priority | Finding | Disposition |
| --- | --- | --- |
| P0 security | A Google API-key-shaped value was found in public Git history. The secret file had been removed from the current tree. Credential validity and revocation were unverified. | Owner-reported remediation on 2026-12-09: the owner deleted the old key in AI Studio and believes the replacement is in use. Any history rewrite or production secret change requires explicit approval. |
| P0 before hosted private data | The prototype has no verified identity, durable ownership boundary, user deletion, or input retention controls. | Add ownership and deletion tests before hosted learner profiles or documents. Keep public demos synthetic until these controls are in place. |
| P1 security and privacy | The devcontainer disables browser protections. Prompts have weak untrusted-data boundaries, unbounded journal context, and potential provider-error logging exposure. Forum resources accept arbitrary user-entered URLs. | Keep browser protections enabled in future launch configuration. Introduce input and context limits, sanitized logging, validated citations/tool arguments, and permitted URL schemes before wider feature exposure. |
| P1 learning validity | A self-report score may be over-interpreted, and challenge praise can appear without authentic task evidence. | Keep the existing self-report disclaimer. Replace automatic praise with honest submission states, then introduce versioned rubrics and observable evidence in the challenge slice. |
| P1 reliability | Shared UI state keys, title-derived widget IDs, large inline page scripts, and unpinned dependencies complicate change and debugging. | Add regression coverage, namespace state, use stable IDs in changed flows, and move domain and provider logic behind tested services. Lock a reproducible environment in Phase 1. |
| P2 content and UX | Four literacy modules contain stub resources, the forum implies peer activity, and static content and styling are repeated across pages. | Connect the modules to curated, licensed content and preserve the forum as a clearly labeled session demo. Defer a production community until ownership and moderation requirements justify it. |

The proposed learning loop, technology tradeoffs, and delivery gates are in the [PRD](PRD.md), [architecture](ARCHITECTURE.md), and [roadmap](ROADMAP.md).

## Phase 1A security follow-up

**P0 historical credential exposure — owner-reported remediation.** On 2026-12-09 the owner reported deleting the old key in Google AI Studio and believed a replacement was in use. Provider-side revocation and active deployment configuration were not independently verified. The old key was never tested. Local acceptance uses predefined questions and simulated provider boundaries. Keep replacement credentials in ignored local secrets or the hosting secret manager.

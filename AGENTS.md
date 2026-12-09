# AI Study Buddy 2.0

AI Study Buddy is a Streamlit prototype for AI literacy, responsible AI use, and independent learning. The target product is a Personalized AI Learning Copilot that guides students through practice, evidence verification, and reflection. Preserve the prototype's educational purpose and working workflows as the application evolves.

## Project context

- The current entry point is `Home.py`. Streamlit discovers the five existing pages in `pages/`. Usage Reflection is the only page that calls Gemini.
- `requirements.txt` declares the prototype dependencies. Use an isolated `.venv` and start the application from the repository root.
- Read the [project audit](docs/PROJECT_AUDIT.md), [PRD](docs/PRD.md), [architecture](docs/ARCHITECTURE.md), [roadmap](docs/ROADMAP.md), and [development log](docs/DEVELOPMENT_LOG.md) before starting a new milestone. The architecture and roadmap describe proposed work.

## Language and engineering

- Use English for product copy, code, comments, errors, docs, tests, reports, and commit messages. Communicate with the owner primarily in Chinese and keep precise English technical terms.
- Keep Streamlit rendering and widget state separate from application services, model adapters, retrieval, data access, analytics, and evaluation. Give new service boundaries type hints and validate inputs and provider outputs.
- Prefer incremental changes through the existing entry points. Preserve behavior users rely on and avoid adding dependencies until a concrete requirement justifies them.
- Keep credentials in environment variables or secure secret storage. Keep local databases, private uploads, and raw prompts, responses, and journals out of Git, CI artifacts, and operational logs.
- Treat learner text, retrieved content, and model outputs as untrusted data. Authorize every private data access using server-derived identity. The application owns write permissions and transaction boundaries. Keep arbitrary learner code execution disabled until a dedicated isolation design is approved and tested.
- Distinguish self-reported habits, scored task evidence, and engagement. Label fixtures and synthetic demo data. Document measured outcomes with provenance and limitations.

## Git and milestones

- Reuse the existing local checkout and confirm that `origin` is [the existing GitHub repository](https://github.com/jessiex115/AI-Study-Buddy). Fetch and inspect status and branch divergence before starting. Preserve existing changes.
- Use `develop` for incremental work and keep `main` stable. After the milestone's checks pass, review the diff, update the project log, and use an English commit message. Push only to `develop` and verify the remote commit.
- Obtain owner approval before merging to `main`, changing the live deployment, using paid services, running destructive Git operations, removing important features or files, or making major hard-to-reverse architectural changes. Follow the milestone approval recorded below.

## Testing

- Phase 0 ran with Python 3.12.5, Streamlit 1.68.0, and `google-genai` 3.8.0. The repository has no checked-in test suite at this baseline.
- For changes to existing flows, smoke-test the actual Streamlit entry point and affected pages with Streamlit AppTest. Cover the no-key fallback and mock provider success, malformed or empty output, and transient failure where applicable.
- Use Pytest for service and PostgreSQL integration tests. Keep default CI offline and deterministic. When persistence arrives, exercise migrations, reload, duplicate submissions, transaction failures, and two-user isolation. Gate optional live checks on explicitly available credentials and an approved budget.

## Phase 1A handoff

Phase 1A is approved. Use the README local setup and the versioned SQL migrations. Run the full Pytest suite with STUDYBUDDY_TEST_POSTGRES=1 in the configured local environment. Keep synthetic identities server-controlled and bind the demo to loopback. The earlier Phase 0 test and storage descriptions are historical. Obtain owner confirmation before starting Phase 1B.

## Phase 1B handoff

Use the versioned task registry and typed LLM adapters for Reflection. Follow docs/LLM_SERVICE.md for deterministic replay and metrics. Keep real provider calls out of the default test suite. After running migrations and full PostgreSQL regression tests, confirm the local monitoring schema contains only approved metadata. Phase 1C awaits owner confirmation.

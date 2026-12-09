# AI Study Buddy 2.0 product requirements

**Status:** Proposed after the Phase 0 prototype audit.

## Product and audience

AI Study Buddy helps students use AI responsibly while preserving independent reasoning. The initial audience is college and adult learners who use AI for studying, writing, reading, or coding and want guidance on evaluating AI outputs and deciding when to seek help. The portfolio demo is a secondary audience with a guided, synthetic learner journey.

The core loop is to set a learning goal, attempt a task, request a hint or verify evidence, revise the attempt, and reflect. The copilot chooses a tutoring strategy using the learner's request and recent task evidence. The learner can inspect cited sources and understand why the next activity was suggested.

Preserve motivation theory through learner choice, achievable goals, and task-specific feedback. Preserve cognitive constructivism through an initial learner attempt, revision, and explanation. Map the content and practice tasks to explicit AI literacy competencies. The existing educational reference is [Long and Magerko's AI literacy framework](https://doi.org/10.1145/3313831.3376727).

## Initial journey

1. A learner sets a goal such as learning to verify AI-generated summaries. The reflection journal and habit questionnaire remain available.
2. The learner selects a curated reading or uploads an authorized PDF or text document and sees what is shared with the AI provider.
3. The learner submits an initial interpretation and asks for help. The copilot asks a Socratic question or gives one hint, cites the relevant passage when evidence is available, and offers a clear next action.
4. The learner completes a source-verification challenge and receives rubric-based feedback tied to their response. The next activity explains the skill and evidence behind the recommendation.
5. On return, the learner sees their goal and history, with practice evidence, self-reported habits, and activity completion displayed separately.

## Requirements and priorities

| Priority | Capability | Acceptance at the product level |
| --- | --- | --- |
| P0 | Preserve the prototype | Home navigation, journal, predefined habit questionnaire, report summary, literacy content, and static exercises remain reachable. Feature labels reflect what each workflow actually does. |
| P0 | Learner scope and persistence | A learner can set a goal, resume a prior session, and delete their private materials. Another learner cannot access those records or retrieve their chunks. |
| P0 | Copilot | Multi-turn conversation supports Socratic questions, progressive hints, explanations, quizzes, critical thinking, and feedback. A learner can see or override the selected strategy. Responses use validated structures and degrade gracefully when the provider fails. |
| P0 | Evidence and sources | The copilot can search a curated AI literacy corpus and authorized uploaded material. Document-grounded claims cite an accessible passage. Unsupported questions produce an explicit evidence gap and a follow-up step. |
| P0 | Scored practice | Start with reading and source verification, then extend to writing, ethics, and coding. Feedback names a rubric dimension, references response evidence, and gives an actionable next step. Empty, irrelevant, and incomplete attempts receive appropriate outcomes. |
| P1 | Personalization | Maintain learning goals and separate self-report from observed evidence for AI concepts, prompting, information verification, critical thinking, responsible use, independent learning, and metacognitive reflection. Give explainable rules for next activities and difficulty changes, with a cold-start path. |
| P1 | Function Calling | Route a genuine multi-step learning task through allowlisted retrieval, profile, challenge, evaluation, and recommendation tools. Persist progress only through an explicit application action. |
| P1 | Progress and product analytics | Give learners an evidence-backed timeline. Measure engagement, completion funnel, returning learners, and provider reliability using privacy-conscious event metadata and documented denominators. Show labeled demo fixtures on sparse or empty deployments. |
| P1 | Evaluation and portfolio | Reproduce comparisons using a versioned benchmark, fixed configurations, human-scored examples, and published measured results with limitations. |
| P2 | Community and advanced delivery | Preserve the forum page and clarify its session-only scope. Revisit shared posting when moderation and ownership justify it. Revisit Knowledge Tracing, a dedicated frontend, or agent frameworks when measured needs justify them. |

## Learning and safety requirements

- Default to attempt-first tutoring for active practice. Explanations can be direct when conceptual help is appropriate. Withhold the final solution in quiz and hint modes before the applicable attempt or reveal step.
- Treat questionnaire results as self-report and checklist completion as activity evidence. Use performance rubrics as internal formative measures. Record the source, rubric version, and supporting response evidence for each scored observation.
- Use human-authored rubric anchors and examples at first. Use deterministic checks for coding correctness only after a separately reviewed isolated execution design. Until then, assess the written explanation or constrained structured responses and serve application-authored examples without executing learner submissions.
- Obtain learner permission before sending private excerpts or reflection text to a provider. Give documents scoped access, visible deletion, and a documented retention policy. Expose a synthetic demo with a clear reset path.
- Keep initial deployment and evaluation costs low. Start with local services and mocked CI, set request and context limits, and obtain approval before spending on paid providers or infrastructure.

## Success measures

The first product milestone is a complete, retestable goal-to-practice journey. Track started and completed attempts, strategy overrides, citation opens, and seven-day return behavior once enough real usage exists. Analyze feedback on usefulness and friction alongside these signals.

Assess system performance using frozen benchmark cases and the [roadmap evaluation gates](ROADMAP.md#evaluation-goals). To study learning separately, design an unaided pre/post transfer task with equivalent forms, a fixed rubric, and explicit participant consent. Report sample size, missingness, scoring agreement, and study limitations. Describe observed changes without attributing causality unless the study design supports it.

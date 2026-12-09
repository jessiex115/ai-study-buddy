# Reflection storage

PostgreSQL 16 stores local synthetic learning history in a named Compose volume. Psycopg executes parameterized SQL. Each write and its event share a transaction. A driver exception rolls back both. Four small tables and one migration currently fit plain SQL. Direct SQL also makes ownership predicates visible during review.

| Table | Contract |
| --- | --- |
| learners | Two seeded synthetic identifiers, demo-a and demo-b. |
| reflection_entries | Composite primary key of owner and operation UUID. Contains bounded task, tool, usage, and server timestamp. Journal deletion includes the owner in the predicate. |
| habit_assessments | Same composite key, source, questionnaire format version, full item and answer snapshots, informal 0–24 score, submission time. JSONB preserves a generated questionnaire with its attempt. Individual response analytics can expand it later. |
| learning_events | Generated event ID, owner, operation UUID, enumerated event type, timestamp. A unique owner/operation/type constraint deduplicates retries. There are no free-text metadata columns. |
| schema_migrations | Applied SQL filenames. A transaction-level advisory lock serializes migration runners. |

All feature tables reference learners. PostgreSQL timestamps use timestamptz, and application connections read UTC. Submissions are immutable. Reopening history reads scoped records. Reset starts a new attempt. A repeated save of the same journal draft reuses its operation ID. A fresh draft or session can intentionally record equivalent text again.

The application derives the synthetic owner from its server environment. Private reads and deletes require that owner. Inserts include it in the key, preventing another learner from overwriting a row using the same UUID. This local process uses a development database administrator and application-level checks. Production requires verified per-session identity, a least-privileged database role, a reviewed retention period, and tested authorization before accepting real learner data. Each journal can be deleted. Pseudonymous activity events and submitted assessments persist for the life of the demo database. Account removal cascades to its dependent records. Keep backups private and include them in a future retention policy.

Follow the README setup from an empty volume. Each new migration gets a new numbered filename under studybuddy/migrations. Run `python -m studybuddy.database` from the configured environment. A successful rerun skips applied files. Failed migrations roll back. Use a separately reviewed migration for existing data changes.

Count submissions by day using server time in UTC:

```sql
SELECT (created_at AT TIME ZONE 'UTC')::date AS day, count(*) AS submissions
FROM learning_events
WHERE event_type = 'assessment_submitted'
GROUP BY 1 ORDER BY 1;
```

Assessment starts, journal creation, and explicit report navigation are tracked separately. LLM usage tables are deferred to milestone 1B.

## Phase 1B operational records

Migration 002 adds llm_requests and llm_calls. Each request stores an optional learner reference, operation, provider, model, prompt version, start time, category, and pipeline outcome. Child attempts have a compound request/attempt key, latency, transport success flag, validation or error category, and nullable observed tokens. Migration 003 adds attempt start time. Request and attempt writes are atomic. Replaying a completed request UUID leaves its original trace intact. The tables have no prompt, response, journal, or exception-body columns. See the [metric definitions](LLM_SERVICE.md).

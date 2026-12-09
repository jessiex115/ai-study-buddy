"""Owner-scoped reflection transactions for the local synthetic learner."""
import os
from uuid import UUID

import psycopg
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb

from .llm import Trace
from .reflection import JournalEntry, assessment_score


class ReflectionRepository:
    def __init__(self) -> None:
        self.owner = os.environ.get("STUDYBUDDY_DEMO_USER")
        if self.owner not in {"demo-a", "demo-b"}:
            raise ValueError("Configure a local synthetic learner.")

    def connect(self) -> psycopg.Connection:
        return psycopg.connect(connect_timeout=3, row_factory=dict_row, options="-c timezone=UTC")

    def _event(self, conn: psycopg.Connection, operation: UUID, kind: str) -> None:
        conn.execute(
            "INSERT INTO learning_events (learner_id,operation_id,event_type) "
            "VALUES (%s,%s,%s) ON CONFLICT DO NOTHING", (self.owner, operation, kind)
        )

    def event(self, operation: UUID, kind: str) -> None:
        with self.connect() as conn:
            self._event(conn, operation, kind)

    def save_entry(self, operation: UUID, entry: JournalEntry) -> None:
        with self.connect() as conn:
            conn.execute(
                "INSERT INTO reflection_entries (learner_id,id,task,tool,usage) "
                "VALUES (%s,%s,%s,%s,%s) ON CONFLICT DO NOTHING",
                (self.owner, operation, entry.task, entry.tool, entry.usage)
            )
            self._event(conn, operation, "journal_entry_created")

    def delete_entry(self, entry_id: UUID) -> bool:
        with self.connect() as conn:
            return bool(conn.execute("DELETE FROM reflection_entries WHERE learner_id=%s AND id=%s",
                                     (self.owner, entry_id)).rowcount)

    def entries(self) -> list[dict]:
        with self.connect() as conn:
            return conn.execute(
                "SELECT id, task, tool, usage, created_at AS date FROM reflection_entries "
                "WHERE learner_id=%s ORDER BY created_at, id", (self.owner,)
            ).fetchall()

    def submit(self, operation: UUID, source: str, questions: list[dict], answers: dict[str, str]) -> None:
        score = assessment_score(questions, answers)
        with self.connect() as conn:
            conn.execute(
                "INSERT INTO habit_assessments (learner_id,id,version,source,questions,answers,score) "
                "VALUES (%s,%s,'habits-v1',%s,%s,%s,%s) ON CONFLICT DO NOTHING",
                (self.owner, operation, source, Jsonb(questions), Jsonb(answers), score)
            )
            self._event(conn, operation, "assessment_submitted")

    def assessments(self) -> list[dict]:
        with self.connect() as conn:
            return conn.execute("SELECT * FROM habit_assessments WHERE learner_id=%s "
                                "ORDER BY created_at DESC, id DESC", (self.owner,)).fetchall()

    def record_llm(self, trace: Trace) -> None:
        with self.connect() as conn:
            inserted = conn.execute(
                "INSERT INTO llm_requests (id,learner_id,operation,provider,model,prompt_version,outcome,category,occurred_at) "
                "VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s) ON CONFLICT DO NOTHING RETURNING id",
                (trace.request_id,self.owner,trace.operation,trace.provider,trace.model,trace.version,trace.outcome,trace.category,trace.started_at)
            ).fetchone()
            if inserted:
                with conn.cursor() as cursor:
                    cursor.executemany("INSERT INTO llm_calls (request_id,attempt,latency_ms,received,outcome,input_tokens,output_tokens,total_tokens,started_at) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)",
                                       [(trace.request_id,a.number,a.latency_ms,a.received,a.outcome,
                                         a.input_tokens,a.output_tokens,a.total_tokens,a.started_at) for a in trace.attempts])

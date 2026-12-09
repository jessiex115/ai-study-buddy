"""Apply versioned SQL migrations to the configured PostgreSQL database."""
from pathlib import Path

import psycopg


def migrate() -> None:
    with psycopg.connect(connect_timeout=5) as conn:
        conn.execute("SELECT pg_advisory_xact_lock(7493821)")
        conn.execute("CREATE TABLE IF NOT EXISTS schema_migrations (version text PRIMARY KEY)")
        for path in sorted(Path(__file__).with_name("migrations").glob("*.sql")):
            if not conn.execute("SELECT 1 FROM schema_migrations WHERE version=%s", (path.name,)).fetchone():
                conn.execute(path.read_text())
                conn.execute("INSERT INTO schema_migrations VALUES (%s)", (path.name,))


if __name__ == "__main__":
    migrate()

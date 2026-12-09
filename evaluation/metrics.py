"""Print aggregate metrics for the PostgreSQL database configured via PG variables."""
from pathlib import Path
import json
import psycopg
from psycopg.rows import dict_row

if __name__ == "__main__":
    with psycopg.connect(row_factory=dict_row) as conn:
        rows = conn.execute(Path(__file__).with_suffix(".sql").read_text()).fetchall()
        print(json.dumps(rows, default=str, indent=2))

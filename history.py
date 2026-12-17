"""Store classroom events, run status, and streamed chunks in local SQLite."""

from contextlib import closing
from pathlib import Path
import sqlite3

# Store the file next to these scripts so it is easy to find after a demo.
DATABASE_PATH = Path(__file__).with_name("assistant.sqlite3")


def read_rows(sql: str, parameters: tuple = ()):
    """Run a SELECT and turn each named SQLite row into a dictionary."""

    with closing(sqlite3.connect(DATABASE_PATH)) as connection:
        # Row objects expose column names, which dict() can read.
        connection.row_factory = sqlite3.Row
        return [dict(row) for row in connection.execute(sql, parameters)]


def write_rows(sql: str, parameters: tuple = ()):
    """Run one INSERT or UPDATE and save the change before returning."""

    with closing(sqlite3.connect(DATABASE_PATH)) as connection:
        # The ? placeholders keep values separate from the SQL statement itself.
        connection.execute(sql, parameters)
        connection.commit()


def initialize_history():
    """Create the two tables and mark any interrupted run from an earlier session."""

    with closing(sqlite3.connect(DATABASE_PATH)) as connection:
        # Each classroom event starts one run, so both fit in the same row.
        connection.executescript("""
            CREATE TABLE IF NOT EXISTS runs (
                run_id TEXT PRIMARY KEY,
                event_id TEXT NOT NULL,
                event_type TEXT NOT NULL,
                title TEXT NOT NULL,
                details TEXT NOT NULL,
                status TEXT NOT NULL,
                output TEXT NOT NULL DEFAULT '',
                error TEXT
            );
            CREATE TABLE IF NOT EXISTS chunks (
                run_id TEXT NOT NULL,
                sequence INTEGER NOT NULL,
                content TEXT NOT NULL,
                PRIMARY KEY (run_id, sequence)
            );
        """)
    # This server uses one process, so any earlier unfinished work was interrupted.
    write_rows(
        "UPDATE runs SET status = 'failed', error = ? WHERE status IN ('queued', 'running')",
        ("The server stopped before the run finished.",),
    )

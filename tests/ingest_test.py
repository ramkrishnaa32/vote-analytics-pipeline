import os
from pathlib import Path

import duckdb

from equalexperts_dataeng_exercise.ingest import ingest_jsonl

SAMPLE_PATH = str(Path("tests/test-resources/samples-votes.jsonl").resolve())


def _remove_db():
    if os.path.exists("warehouse.db"):
        os.remove("warehouse.db")

def test_ingest_creates_votes_table_and_expected_rowcount():
    _remove_db()

    # Ingest the small sample dataset
    ingest_jsonl(SAMPLE_PATH)

    con = duckdb.connect("warehouse.db", read_only=True)
    try:
        # Check table exists
        table_exists = con.execute(
            """
            SELECT 1 FROM information_schema.tables
            WHERE table_schema='blog_analysis' AND table_name='votes' AND table_type LIKE '%TABLE';
            """
        ).fetchall()
        assert table_exists, "Expected blog_analysis.votes table to be created"

        # Check row count equals number of lines in sample
        line_count = sum(1 for _ in open(SAMPLE_PATH, "r", encoding="utf-8"))
        count_in_db = con.execute("SELECT COUNT(*) FROM blog_analysis.votes").fetchone()[0]
        assert count_in_db == line_count
    finally:
        con.close()


def test_ingest_is_idempotent_on_repeated_runs():
    _remove_db()

    # First run
    ingest_jsonl(SAMPLE_PATH)
    # Second run should not increase row count beyond file lines
    ingest_jsonl(SAMPLE_PATH)

    con = duckdb.connect("warehouse.db", read_only=True)
    try:
        line_count = sum(1 for _ in open(SAMPLE_PATH, "r", encoding="utf-8"))
        count_in_db = con.execute("SELECT COUNT(*) FROM blog_analysis.votes").fetchone()[0]
        assert count_in_db == line_count
    finally:
        con.close()

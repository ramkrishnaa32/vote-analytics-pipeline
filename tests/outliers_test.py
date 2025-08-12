import os
import duckdb
from equalexperts_dataeng_exercise.ingest import ingest_jsonl
from equalexperts_dataeng_exercise.outliers import create_outliers_view

def _remove_db():
    if os.path.exists("warehouse.db"):
        os.remove("warehouse.db")

def test_outliers_view_exists_and_has_data_after_ingestion():
    _remove_db()

    # Ingest the sample dataset then build the view
    ingest_jsonl("tests/test-resources/samples-votes.jsonl")
    create_outliers_view()

    con = duckdb.connect("warehouse.db", read_only=True)
    try:
        # View exists
        exists = con.execute(
            """
            SELECT 1 FROM information_schema.tables
            WHERE table_schema='blog_analysis' AND table_name='outlier_weeks' AND table_type='VIEW';
            """
        ).fetchall()
        assert exists

        # View has rows
        count = con.execute(
            "SELECT COUNT(*) FROM blog_analysis.outlier_weeks"
        ).fetchone()[0]
        assert count > 0
    finally:
        con.close()
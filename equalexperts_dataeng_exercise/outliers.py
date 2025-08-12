
import sys
from pathlib import Path
from .db import ensure_schema, get_connection


def create_outliers_view() -> None:
    """Create or replace the blog_analysis.outlier_weeks view and print it."""
    conn = get_connection(read_only=False)
    try:
        ensure_schema(conn, schema="blog_analysis")

        # Check for existing votes table and rows
        
        table_exists = conn.execute(
            """
            SELECT 1 FROM information_schema.tables
            WHERE table_schema='blog_analysis' AND table_name='votes' AND table_type LIKE '%TABLE';
            """
        ).fetchall()
        has_rows = False
        if table_exists:
            has_rows = (
                conn.execute("SELECT COUNT(*) FROM blog_analysis.votes;").fetchone()[0] > 0
            )

        if not table_exists or not has_rows:
            print(
                "Votes table missing or empty. Please run ingestion first:\n"
                "  python -m equalexperts_dataeng_exercise.ingest uncommitted/votes.jsonl"
            )
            sys.exit(1)
        source_sql = "SELECT * FROM blog_analysis.votes"

        conn.execute(
            f"""
            CREATE OR REPLACE VIEW blog_analysis.outlier_weeks AS
            WITH source AS (
                SELECT
                    CAST(Id AS BIGINT) AS Id,
                    CAST(PostId AS BIGINT) AS PostId,
                    CAST(VoteTypeId AS INTEGER) AS VoteTypeId,
                    CAST(CreationDate AS TIMESTAMP) AS CreationDate
                FROM ({source_sql})
            ),
            weekly AS (
                SELECT
                    CAST(strftime(CreationDate, '%Y') AS INTEGER) AS Year,
                    CAST(strftime(CreationDate, '%W') AS INTEGER) AS WeekNumber,
                    COUNT(*) AS VoteCount
                FROM source
                GROUP BY 1, 2
            ),
            mean AS (
                SELECT AVG(VoteCount) AS MeanVotes FROM weekly
            )
            SELECT Year, WeekNumber, VoteCount
            FROM weekly, mean
            WHERE ABS(1 - VoteCount / MeanVotes) > 0.2
            ORDER BY Year, WeekNumber;
            """
        )

        # Print the view content
        rows = conn.execute(
            "SELECT Year, WeekNumber, VoteCount FROM blog_analysis.outlier_weeks ORDER BY Year, WeekNumber;"
        ).fetchall()
        for row in rows:
            print(row)
    finally:
        conn.close()


def main() -> None:
    create_outliers_view()


if __name__ == "__main__":
    main()


import os
import sys
from pathlib import Path
from .db import ensure_schema, get_connection

def _absolute_path(path_str: str) -> str:
    """ Return an absolute file system path string for DuckDB to read from """
    return str(Path(path_str).expanduser().resolve())

def ingest_jsonl(file_path: str) -> None:
    """ Ingest newline-delimited JSON votes into blog_analysis.votes """
    abs_path = _absolute_path(file_path)
    if not os.path.exists(abs_path):
        print("Please download the dataset using 'poetry run exercise fetch-data'")
        sys.exit(1)

    conn = get_connection(read_only=False)
    try:
        ensure_schema(conn, schema="blog_analysis")
        # Prefer including optional UserId when present. If not present, fall back to base schema.
        sql_with_userid = f"""
            CREATE OR REPLACE TABLE blog_analysis.votes AS
            WITH src AS (
                SELECT
                    CAST(Id AS BIGINT) AS Id,
                    CAST(PostId AS BIGINT) AS PostId,
                    CAST(VoteTypeId AS INTEGER) AS VoteTypeId,
                    CAST(CreationDate AS TIMESTAMP) AS CreationDate,
                    CAST(UserId AS BIGINT) AS UserId
                FROM read_json_auto('{abs_path}', format='newline_delimited')
            ),
            dedup AS (
                SELECT *
                FROM (
                    SELECT src.*, row_number() OVER (PARTITION BY Id ORDER BY Id) AS rn
                    FROM src
                )
                WHERE rn = 1
            )
            SELECT Id, PostId, VoteTypeId, CreationDate, UserId
            FROM dedup;
        """

        sql_basic = f"""
            CREATE OR REPLACE TABLE blog_analysis.votes AS
            WITH src AS (
                SELECT
                    CAST(Id AS BIGINT) AS Id,
                    CAST(PostId AS BIGINT) AS PostId,
                    CAST(VoteTypeId AS INTEGER) AS VoteTypeId,
                    CAST(CreationDate AS TIMESTAMP) AS CreationDate
                FROM read_json_auto('{abs_path}', format='newline_delimited')
            ),
            dedup AS (
                SELECT *
                FROM (
                    SELECT src.*, row_number() OVER (PARTITION BY Id ORDER BY Id) AS rn
                    FROM src
                )
                WHERE rn = 1
            )
            SELECT Id, PostId, VoteTypeId, CreationDate
            FROM dedup;
        """

        try:
            conn.execute(sql_with_userid)
        except Exception:
            conn.execute(sql_basic)
    finally:
        conn.close()

def main():
    if len(sys.argv) < 2:
        print("Usage: python -m equalexperts_dataeng_exercise.ingest <path-to-jsonl>")
        sys.exit(1)
    ingest_jsonl(sys.argv[1])

if __name__ == "__main__":
    main()

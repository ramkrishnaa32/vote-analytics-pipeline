import duckdb

def get_connection(read_only: bool = False) -> duckdb.DuckDBPyConnection:
    """Return a connection to the DuckDB warehouse database"""
    return duckdb.connect("warehouse.db", read_only=read_only)

def ensure_schema(connection: duckdb.DuckDBPyConnection, schema: str = "blog_analysis") -> None:
    """Create the analytics schema if it does not already exist"""
    connection.execute(f"CREATE SCHEMA IF NOT EXISTS {schema};")



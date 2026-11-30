"""Connection to Postgres (= a `pg.Client` in Node). The address comes from DATABASE_URL in .env."""

import os

import psycopg
from dotenv import load_dotenv
from pgvector.psycopg import register_vector
from psycopg.rows import dict_row


def connect() -> psycopg.Connection:
    """A new connection. Rows come back as dicts ({"id": ..., "path": ...}), not tuples.

    Use it with `with`, which commits on success, rolls back on an error and closes the
    connection:   with connect() as conn: ...
    """
    load_dotenv()
    conn = psycopg.connect(os.environ["DATABASE_URL"], row_factory=dict_row)
    # pgvector: turn the extension on (once per database), then teach psycopg the vector type,
    # so numpy arrays go in as vectors.
    conn.execute("CREATE EXTENSION IF NOT EXISTS vector")
    register_vector(conn)
    return conn

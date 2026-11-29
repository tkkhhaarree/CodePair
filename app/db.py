"""Connection to Postgres (= a `pg.Client` in Node). The address comes from DATABASE_URL in .env."""

import os

import psycopg
from dotenv import load_dotenv
from psycopg.rows import dict_row


def connect() -> psycopg.Connection:
    """A new connection. Rows come back as dicts ({"id": ..., "path": ...}), not tuples.

    Use it with `with`, which commits on success, rolls back on an error and closes the
    connection:   with connect() as conn: ...
    """
    load_dotenv()
    return psycopg.connect(os.environ["DATABASE_URL"], row_factory=dict_row)

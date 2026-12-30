"""Open a database connection that can read but not change anything."""

import psycopg
from psycopg.rows import dict_row

from scripts.load_file import Settings


def connect():
    settings = Settings()
    return psycopg.connect(
        host=settings.db_host, port=settings.db_port, dbname=settings.db_name,
        user=settings.db_user, password=settings.db_password,
        options="-c default_transaction_read_only=on",
        row_factory=dict_row,
    )

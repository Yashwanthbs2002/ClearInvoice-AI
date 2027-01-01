"""Open a database connection that can read but not change anything."""

import psycopg
from psycopg.rows import dict_row

from scripts.load_file import Settings


class ReaderSettings(Settings):
    db_reader_user: str
    db_reader_password: str


def connect():
    """Two locks: this user may only read, and the connection is read-only as well."""
    settings = ReaderSettings()
    return psycopg.connect(
        host=settings.db_host, port=settings.db_port, dbname=settings.db_name,
        user=settings.db_reader_user, password=settings.db_reader_password,
        options="-c default_transaction_read_only=on",
        row_factory=dict_row,
    )

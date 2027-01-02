"""Open a database connection that can read but not change anything."""

import psycopg
from psycopg.rows import dict_row
from pydantic_settings import BaseSettings, SettingsConfigDict


class ReaderSettings(BaseSettings):
    """The app never needs the password of the user that can change data."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore", hide_input_in_errors=True)
    db_host: str
    db_port: int = 5432
    db_name: str
    db_reader_user: str
    db_reader_password: str
    db_sslmode: str = "prefer"  # use "require" for a database on the internet


def connect():
    """Two locks: this user may only read, and the connection is read-only as well."""
    settings = ReaderSettings()
    return psycopg.connect(
        host=settings.db_host, port=settings.db_port, dbname=settings.db_name,
        user=settings.db_reader_user, password=settings.db_reader_password,
        sslmode=settings.db_sslmode, connect_timeout=15,
        options="-c default_transaction_read_only=on",
        row_factory=dict_row,
    )

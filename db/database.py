from __future__ import annotations

from contextlib import contextmanager
from typing import Iterator

from config.settings import get_settings
from db.models import PROCESS_LOG_TABLE_SQL


def _import_pymysql():
    try:
        import pymysql
    except ImportError as exc:
        raise RuntimeError(
            "PyMySQL is not installed. Install project dependencies first."
        ) from exc
    return pymysql


def create_connection():
    pymysql = _import_pymysql()
    settings = get_settings()
    return pymysql.connect(
        host=settings.db_host,
        port=settings.db_port,
        user=settings.db_user,
        password=settings.db_password,
        database=settings.db_name,
        charset=settings.db_charset,
        cursorclass=pymysql.cursors.DictCursor,
        autocommit=False,
    )


@contextmanager
def get_connection() -> Iterator:
    connection = create_connection()
    try:
        yield connection
    finally:
        connection.close()


def ensure_process_log_table(connection) -> None:
    with connection.cursor() as cursor:
        cursor.execute(PROCESS_LOG_TABLE_SQL)

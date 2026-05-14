from __future__ import annotations

from db.database import ensure_process_log_table, get_connection
from db.models import PROCESS_LOG_INSERT_SQL, ProcessLogRecord


def save_process_logs(records: list[ProcessLogRecord]) -> int:
    if not records:
        return 0

    values = [
        (
            record.run_id,
            record.row_index,
            record.entry_number,
            record.cassette_id,
            record.process_id,
            record.operator_id,
            record.work_date,
            record.start_time,
            record.end_time,
            record.remarks,
            record.has_issue,
        )
        for record in records
    ]

    with get_connection() as connection:
        try:
            ensure_process_log_table(connection)
            with connection.cursor() as cursor:
                cursor.executemany(PROCESS_LOG_INSERT_SQL, values)
                saved_count = cursor.rowcount
            connection.commit()
            return saved_count
        except Exception:
            connection.rollback()
            raise

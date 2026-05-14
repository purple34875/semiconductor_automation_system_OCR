from __future__ import annotations

from dataclasses import dataclass


@dataclass(slots=True)
class ProcessLogRecord:
    run_id: str
    row_index: int
    entry_number: int
    cassette_id: str
    process_id: int
    operator_id: int
    work_date: str
    start_time: str
    end_time: str
    remarks: str
    has_issue: bool


PROCESS_LOG_TABLE_SQL = """
CREATE TABLE IF NOT EXISTS process_log (
    log_id INT AUTO_INCREMENT PRIMARY KEY,
    run_id VARCHAR(64) NOT NULL,
    row_index INT NOT NULL,
    entry_number INT NOT NULL,
    cassette_id VARCHAR(100) NOT NULL,
    process_id INT NOT NULL,
    operator_id BIGINT NOT NULL,
    work_date DATE NOT NULL,
    start_time TIME NOT NULL,
    end_time TIME NOT NULL,
    remarks TEXT NULL,
    has_issue BOOLEAN NOT NULL DEFAULT FALSE,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
"""


PROCESS_LOG_INSERT_SQL = """
INSERT INTO process_log (
    run_id,
    row_index,
    entry_number,
    cassette_id,
    process_id,
    operator_id,
    work_date,
    start_time,
    end_time,
    remarks,
    has_issue
)
VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
"""

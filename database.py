from __future__ import annotations

import sqlite3
from pathlib import Path

from utils import SECTION_ORDER, STAFF, paid_minutes


DB_PATH = Path(__file__).parent / "vardiya.db"


def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    with get_connection() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS staff (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT UNIQUE NOT NULL,
                active INTEGER NOT NULL DEFAULT 1
            );
            CREATE TABLE IF NOT EXISTS sections (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                code TEXT UNIQUE NOT NULL,
                name TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS month_settings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                year INTEGER NOT NULL,
                month INTEGER NOT NULL,
                UNIQUE(year, month)
            );
            CREATE TABLE IF NOT EXISTS staff_availability (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                staff_id INTEGER NOT NULL,
                date TEXT NOT NULL,
                status TEXT NOT NULL,
                UNIQUE(staff_id, date)
            );
            CREATE TABLE IF NOT EXISTS staff_section_skills (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                staff_id INTEGER NOT NULL,
                section_code TEXT NOT NULL,
                enabled INTEGER NOT NULL,
                UNIQUE(staff_id, section_code)
            );
            CREATE TABLE IF NOT EXISTS staff_restrictions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                staff_id INTEGER NOT NULL,
                restriction_type TEXT NOT NULL,
                restriction_value TEXT
            );
            CREATE TABLE IF NOT EXISTS shifts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                staff_id INTEGER NOT NULL,
                section_code TEXT NOT NULL,
                date TEXT NOT NULL,
                start_time TEXT NOT NULL,
                end_time TEXT NOT NULL,
                mola_minutes INTEGER NOT NULL DEFAULT 0,
                paid_minutes INTEGER NOT NULL DEFAULT 0,
                locked INTEGER NOT NULL DEFAULT 0,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT DEFAULT CURRENT_TIMESTAMP
            );
            CREATE TABLE IF NOT EXISTS validation_warnings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                date TEXT,
                section_code TEXT,
                staff_id INTEGER,
                warning_type TEXT NOT NULL,
                message TEXT NOT NULL,
                severity TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS app_settings (
                key TEXT PRIMARY KEY,
                value TEXT
            );
            """
        )
        for name in STAFF:
            conn.execute("INSERT OR IGNORE INTO staff(name, active) VALUES(?, 1)", (name,))
        section_names = {
            "DANISMA": "Danışma",
            "CINEMA_GISE": "Cinema Gişe",
            "CINEMA_BUFE": "Cinema Büfe",
            "JUPITER": "Jupiter"
        }
        for code in SECTION_ORDER:
            conn.execute("INSERT OR IGNORE INTO sections(code, name) VALUES(?, ?)", (code, section_names[code]))


def rows_to_dicts(rows) -> list[dict]:
    return [dict(row) for row in rows]

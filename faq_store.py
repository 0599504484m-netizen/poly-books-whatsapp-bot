"""SQLite storage for the FAQ knowledge base."""
from __future__ import annotations

import csv
import os
import sqlite3
from pathlib import Path
from typing import Iterable

BASE_DIR = Path(__file__).resolve().parent
CSV_PATH = BASE_DIR / "data" / "faqs.csv"


def get_database_path() -> Path:
    configured = os.getenv("DATABASE_PATH", "")
    path = Path(configured) if configured else BASE_DIR / "data" / "faq_bot.db"
    if not path.is_absolute():
        path = BASE_DIR / path
    path.parent.mkdir(parents=True, exist_ok=True)
    return path


def _read_seed_faqs() -> list[tuple[str, str]]:
    with CSV_PATH.open("r", encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)
        return [
            (row["question"].strip(), row["answer"].strip())
            for row in reader
            if row.get("question", "").strip() and row.get("answer", "").strip()
        ]


def initialize_database(db_path: Path | str | None = None) -> None:
    path = Path(db_path) if db_path else get_database_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(path) as connection:
        connection.execute(
            """CREATE TABLE IF NOT EXISTS faqs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                question TEXT NOT NULL,
                answer TEXT NOT NULL
            )"""
        )
        count = connection.execute("SELECT COUNT(*) FROM faqs").fetchone()[0]
        if count == 0:
            connection.executemany(
                "INSERT INTO faqs (question, answer) VALUES (?, ?)",
                _read_seed_faqs(),
            )
        connection.commit()


def get_faqs(db_path: Path | str | None = None) -> list[tuple[int, str, str]]:
    path = Path(db_path) if db_path else get_database_path()
    with sqlite3.connect(path) as connection:
        return connection.execute(
            "SELECT id, question, answer FROM faqs ORDER BY id"
        ).fetchall()


def replace_faqs(rows: Iterable[tuple[str, str]], db_path: Path | str) -> None:
    """Helper for tests and controlled FAQ updates."""
    with sqlite3.connect(db_path) as connection:
        connection.execute("DELETE FROM faqs")
        connection.executemany(
            "INSERT INTO faqs (question, answer) VALUES (?, ?)", list(rows)
        )
        connection.commit()

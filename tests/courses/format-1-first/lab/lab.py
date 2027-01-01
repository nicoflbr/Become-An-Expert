"""Runs the named queries of an exercise file against a fresh database in memory."""

import os
import re
import sqlite3
from pathlib import Path

HERE = Path(__file__).parent


def run(file, name):
    # LAB_SOLUTION=1 tests the solutions instead of your files.
    folder = HERE / "solution" if os.environ.get("LAB_SOLUTION") else HERE
    parts = re.split(r"-- name: (\w+)\n", (folder / file).read_text(encoding="utf-8"))
    database = sqlite3.connect(":memory:")
    try:
        database.executescript((HERE / "data.sql").read_text(encoding="utf-8"))
        return database.execute(dict(zip(parts[1::2], parts[2::2]))[name]).fetchall()
    finally:
        database.close()

import os
import sqlite3
from typing import Optional
from .config import CONFIG


def ensure_dirs():
    os.makedirs(CONFIG.db_dir, exist_ok=True)
    os.makedirs(CONFIG.results_dir, exist_ok=True)


def apply_pragmas(conn: sqlite3.Connection, page_size: Optional[int] = None):
    cur = conn.cursor()
    cur.execute("PRAGMA journal_mode=WAL;")
    cur.execute(f"PRAGMA synchronous={CONFIG.pragmas.synchronous};")
    cur.execute(f"PRAGMA wal_autocheckpoint={CONFIG.pragmas.wal_autocheckpoint};")
    if page_size:
        cur.execute(f"PRAGMA page_size={page_size};")
    # optional: cache size
    cur.execute(f"PRAGMA cache_size={CONFIG.pragmas.cache_size_pages};")
    cur.close()


def load_schema(conn: sqlite3.Connection, schema_path: str):
    with open(schema_path, 'r') as f:
        sql = f.read()
    conn.executescript(sql)


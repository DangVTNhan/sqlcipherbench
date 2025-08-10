import os
import sqlite3
from typing import Iterable, Tuple, List
from ..common.util import apply_pragmas, load_schema


class SQLiteEngine:
    def __init__(self, db_path: str):
        self.db_path = db_path
        os.makedirs(os.path.dirname(db_path), exist_ok=True)
        self.conn = sqlite3.connect(db_path, isolation_level=None)  # autocommit by default; we'll manage transactions
        apply_pragmas(self.conn, page_size=4096)

    def init_schema(self, schema_path: str):
        load_schema(self.conn, schema_path)

    def bulk_insert_files(self, rows: Iterable[Tuple[str, str, bytes, str]], batch_size: int = 1000):
        cur = self.conn.cursor()
        cur.execute("BEGIN")
        count = 0
        for row in rows:
            cur.execute("INSERT INTO files(id, name, dec_key, belong_to) VALUES(?,?,?,?)", row)
            count += 1
            if count % batch_size == 0:
                cur.execute("COMMIT")
                cur.execute("BEGIN")
        cur.execute("COMMIT")

    def point_lookup_by_id(self, file_id: str):
        cur = self.conn.cursor()
        cur.execute("SELECT id, name, dec_key, belong_to FROM files WHERE id=?", (file_id,))
        return cur.fetchone()

    def range_query_by_owner(self, belong_to: str, limit: int = 50):
        cur = self.conn.cursor()
        cur.execute("SELECT id, name, dec_key, belong_to FROM files WHERE belong_to=? LIMIT ?", (belong_to, limit))
        return cur.fetchall()

    def list_owner_ids(self, limit: int = 10000) -> List[str]:
        cur = self.conn.cursor()
        cur.execute("SELECT DISTINCT belong_to FROM files LIMIT ?", (limit,))
        return [r[0] for r in cur.fetchall()]

    def list_ids(self, limit: int = 100000) -> List[str]:
        cur = self.conn.cursor()
        cur.execute("SELECT id FROM files LIMIT ?", (limit,))
        return [r[0] for r in cur.fetchall()]

    def update_file_name(self, file_id: str, new_name: str):
        cur = self.conn.cursor()
        cur.execute("UPDATE files SET name=? WHERE id=?", (new_name, file_id))

    def close(self):
        self.conn.close()


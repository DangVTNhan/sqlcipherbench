import os
import sqlite3
from typing import Iterable, Tuple, List
from ..common.util import apply_pragmas, load_schema
from ..crypto.aes_gcm import encrypt as enc, decrypt as dec


class HybridEngine:
    """
    Stores selected columns encrypted at field level using AES-GCM.
    For this schema, encrypt: name (TEXT), dec_key (BLOB), belong_to (TEXT) to mimic E2EE metadata protection.
    id remains plaintext for primary key operations, but we can offer variant to encrypt it too if needed.
    """

    def __init__(self, db_path: str, key: bytes):
        self.db_path = db_path
        os.makedirs(os.path.dirname(db_path), exist_ok=True)
        self.conn = sqlite3.connect(db_path, isolation_level=None)
        apply_pragmas(self.conn, page_size=4096)
        self.key = key

    def init_schema(self, schema_path: str):
        # Schema remains the same, but we store ciphertext blobs in the same columns
        load_schema(self.conn, schema_path)

    def _enc_row(self, row: Tuple[str, str, bytes, str]):
        file_id, name, dec_key, belong_to = row
        name_ct = enc(self.key, name.encode('utf-8'), aad=file_id.encode('utf-8'))
        dec_key_ct = enc(self.key, dec_key, aad=file_id.encode('utf-8'))
        belong_to_ct = enc(self.key, belong_to.encode('utf-8'), aad=file_id.encode('utf-8'))
        return (file_id, name_ct, dec_key_ct, belong_to_ct)

    def _dec_row(self, row):
        file_id, name_ct, dec_key_ct, belong_to_ct = row
        name = dec(self.key, name_ct, aad=file_id.encode('utf-8')).decode('utf-8')
        dec_key = dec(self.key, dec_key_ct, aad=file_id.encode('utf-8'))
        belong_to = dec(self.key, belong_to_ct, aad=file_id.encode('utf-8')).decode('utf-8')
        return (file_id, name, dec_key, belong_to)

    def bulk_insert_files(self, rows: Iterable[Tuple[str, str, bytes, str]], batch_size: int = 1000):
        cur = self.conn.cursor()
        cur.execute("BEGIN")
        count = 0
        for row in rows:
            e = self._enc_row(row)
            cur.execute("INSERT INTO files(id, name, dec_key, belong_to) VALUES(?,?,?,?)", e)
            count += 1
            if count % batch_size == 0:
                cur.execute("COMMIT")
                cur.execute("BEGIN")
        cur.execute("COMMIT")

    def point_lookup_by_id(self, file_id: str):
        cur = self.conn.cursor()
        cur.execute("SELECT id, name, dec_key, belong_to FROM files WHERE id=?", (file_id,))
        row = cur.fetchone()
        if row is None:
            return None
        return self._dec_row(row)

    def range_query_by_owner(self, belong_to: str, limit: int = 50):
        cur = self.conn.cursor()
        # owner is encrypted; cannot filter directly without scanning unless we add a parallel plaintext column or deterministic encryption.
        cur.execute("SELECT id, name, dec_key, belong_to FROM files")
        rows = cur.fetchall()
        out = []
        for r in rows:
            d = self._dec_row(r)
            if d[3] == belong_to:
                out.append(d)
                if len(out) >= limit:
                    break
        return out

    def list_owner_ids(self, limit: int = 10000) -> List[str]:
        # We cannot SELECT DISTINCT on ciphertext to recover plaintext owners.
        # Provide a slow path: sample first N rows and decrypt to gather owners
        cur = self.conn.cursor()
        cur.execute("SELECT id, belong_to FROM files LIMIT ?", (limit * 10,))
        owners = set()
        for file_id, belong_to_ct in cur.fetchall():
            owner = dec(self.key, belong_to_ct, aad=file_id.encode('utf-8')).decode('utf-8')
            owners.add(owner)
            if len(owners) >= limit:
                break
        return list(owners)

    def update_file_name(self, file_id: str, new_name: str):
        cur = self.conn.cursor()
        name_ct = enc(self.key, new_name.encode('utf-8'), aad=file_id.encode('utf-8'))
        cur.execute("UPDATE files SET name=? WHERE id=?", (name_ct, file_id))

    def close(self):
        self.conn.close()


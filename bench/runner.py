import argparse
import os
import json
from datetime import datetime

from .common.config import CONFIG
from .common.util import ensure_dirs
from .common.metrics import dump_metrics
from .crypto.keys import derive_key_from_passphrase

from .engines.sqlite_engine import SQLiteEngine
from .engines.hybrid_engine import HybridEngine
from .engines.hybrid_indexed_engine import HybridIndexedEngine
try:
    from .engines.sqlcipher_engine import SQLCipherEngine
except Exception:
    SQLCipherEngine = None


def get_engine(name: str, db_path: str, key_material: bytes):
    if name == 'sqlite':
        return SQLiteEngine(db_path)
    elif name == 'sqlcipher':
        if SQLCipherEngine is None:
            raise RuntimeError('SQLCipher engine not available')
        return SQLCipherEngine(db_path, key_material)
    elif name == 'hybrid':
        return HybridEngine(db_path, key_material)
    elif name == 'hybrid-indexed':
        return HybridIndexedEngine(db_path, key_material)
    else:
        raise ValueError('Unknown engine: ' + name)


def run_bulk_inserts(engine_name: str, n_rows: int, batch: int, key_material: bytes):
    ensure_dirs()
    db_path = os.path.join(CONFIG.db_dir, f"{engine_name}.db")
    results_path = os.path.join(CONFIG.results_dir, f"bulk_inserts_{engine_name}_{n_rows}.json")

    eng = get_engine(engine_name, db_path, key_material)
    eng.init_schema(os.path.abspath(os.path.join(os.path.dirname(__file__), 'common', 'schema.sql')))

    from .workloads.bulk_inserts import run as run_workload
    metrics = run_workload(eng, n_rows=n_rows, batch_size=batch)
    dump_metrics(results_path, metrics)
    eng.close()
    print(f"Saved metrics to {results_path}")


def run_point_lookups(engine_name: str, n_lookups: int, key_material: bytes):
    ensure_dirs()
    db_path = os.path.join(CONFIG.db_dir, f"{engine_name}.db")
    results_path = os.path.join(CONFIG.results_dir, f"point_lookups_{engine_name}_{n_lookups}.json")

    eng = get_engine(engine_name, db_path, key_material)

    # Prefer engine helper to list ids (works for SQLCipher); fallback to plaintext sqlite3 only if needed
    try:
        ids = eng.list_ids(limit=100000)
    except AttributeError:
        import sqlite3
        conn = sqlite3.connect(db_path)
        cur = conn.cursor()
        cur.execute("SELECT id FROM files LIMIT 100000")
        ids = [r[0] for r in cur.fetchall()]
        conn.close()

    from .workloads.point_lookups import run as run_workload
    metrics = run_workload(eng, ids=ids, n_lookups=n_lookups)
    dump_metrics(results_path, metrics)
    eng.close()
    print(f"Saved metrics to {results_path}")


def run_range_queries(engine_name: str, n_queries: int, limit: int, key_material: bytes):
    ensure_dirs()
    db_path = os.path.join(CONFIG.db_dir, f"{engine_name}.db")
    results_path = os.path.join(CONFIG.results_dir, f"range_queries_{engine_name}_{n_queries}.json")

    eng = get_engine(engine_name, db_path, key_material)

    # Use engine helper to list owner ids appropriately for each engine
    try:
        owners = eng.list_owner_ids(limit=10000)
    except AttributeError:
        # If engine cannot list owners (e.g., hybrid-indexed uses selector), sample via sqlite3 only when db is plaintext
        owners = []
        if engine_name in ('sqlite', 'sqlcipher'):
            import sqlite3
            conn = sqlite3.connect(db_path)
            cur = conn.cursor()
            cur.execute("SELECT DISTINCT belong_to FROM files LIMIT 10000")
            owners = [r[0] for r in cur.fetchall()]
            conn.close()

    from .workloads.range_queries import run as run_workload
    metrics = run_workload(eng, owner_ids=owners, n_queries=n_queries, limit=limit)
    dump_metrics(results_path, metrics)
    eng.close()
    print(f"Saved metrics to {results_path}")


def run_updates(engine_name: str, n_updates: int, key_material: bytes):
    ensure_dirs()
    db_path = os.path.join(CONFIG.db_dir, f"{engine_name}.db")
    results_path = os.path.join(CONFIG.results_dir, f"updates_{engine_name}_{n_updates}.json")

    eng = get_engine(engine_name, db_path, key_material)

    # Sample ids via engine when available (works for SQLCipher)
    try:
        ids = eng.list_ids(limit=100000)
    except AttributeError:
        import sqlite3
        conn = sqlite3.connect(db_path)
        cur = conn.cursor()
        cur.execute("SELECT id FROM files LIMIT 100000")
        ids = [r[0] for r in cur.fetchall()]
        conn.close()

    from .workloads.updates import run as run_workload
    metrics = run_workload(eng, ids=ids, n_updates=n_updates)
    dump_metrics(results_path, metrics)
    eng.close()
    print(f"Saved metrics to {results_path}")


def main():
    parser = argparse.ArgumentParser(description='SQLite vs SQLCipher vs Hybrid benchmarks for E2EE file index')
    parser.add_argument('--engine', choices=['sqlite', 'sqlcipher', 'hybrid', 'hybrid-indexed'], required=True)
    parser.add_argument('--workload', choices=['bulk_inserts', 'point_lookups', 'range_queries', 'updates'], required=True)
    parser.add_argument('--rows', type=int, default=100000)
    parser.add_argument('--batch', type=int, default=1000)
    parser.add_argument('--queries', type=int, default=10000)
    parser.add_argument('--limit', type=int, default=50)
    parser.add_argument('--updates', type=int, default=10000)
    parser.add_argument('--key', type=str, default='test-key-please-change')

    args = parser.parse_args()

    # Derive 32-byte key for hybrid modes; pass-through for sqlite/sqlcipher
    if args.engine in ('hybrid', 'hybrid-indexed'):
        key_material = derive_key_from_passphrase(args.key, salt=b'bench-salt', iterations=CONFIG.kdf_iterations, length=32)
    else:
        key_material = args.key.encode('utf-8')

    if args.workload == 'bulk_inserts':
        run_bulk_inserts(args.engine, args.rows, args.batch, key_material)
    elif args.workload == 'point_lookups':
        run_point_lookups(args.engine, args.queries, key_material)
    elif args.workload == 'range_queries':
        run_range_queries(args.engine, args.queries, args.limit, key_material)
    elif args.workload == 'updates':
        run_updates(args.engine, args.updates, key_material)


if __name__ == '__main__':
    main()


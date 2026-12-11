"""Chart persistence: PostgreSQL if configured, otherwise temporary local disk.
Audio is never persisted by this module.
"""
import json
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA = Path(os.environ.get('DATA_DIR', str(ROOT / 'data')))


def persistent():
    return bool(os.environ.get('DATABASE_URL'))


def init_storage():
    if persistent():
        import psycopg
        with psycopg.connect(os.environ['DATABASE_URL']) as conn:
            conn.execute('''CREATE TABLE IF NOT EXISTS charts (
              id TEXT PRIMARY KEY, payload JSONB NOT NULL,
              updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW())''')
    else:
        DATA.mkdir(parents=True, exist_ok=True)


def write_chart(chart):
    if persistent():
        import psycopg
        from psycopg.types.json import Jsonb
        with psycopg.connect(os.environ['DATABASE_URL']) as conn:
            conn.execute('''INSERT INTO charts (id, payload) VALUES (%s, %s)
                ON CONFLICT (id) DO UPDATE SET payload = EXCLUDED.payload, updated_at = NOW()''',
                (chart['id'], Jsonb(chart)))
    else:
        DATA.mkdir(parents=True, exist_ok=True)
        (DATA / f"{chart['id']}.json").write_text(json.dumps(chart, indent=2))


def read_chart(chart_id):
    if persistent():
        import psycopg
        with psycopg.connect(os.environ['DATABASE_URL']) as conn:
            row = conn.execute('SELECT payload FROM charts WHERE id=%s', (chart_id,)).fetchone()
            return row[0] if row else None
    path = DATA / f'{chart_id}.json'
    return json.loads(path.read_text()) if path.exists() else None

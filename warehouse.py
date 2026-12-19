"""Replace the working snapshot in one transaction."""
import csv
import gzip
import os
import sqlite3
from collections import Counter
from datetime import datetime
from pathlib import Path

from collect import FIELDS


def clean(row, audit):
    key, start, end, agency, problem, area, lat, lon, status = [v.strip() for v in row]
    if not (key and problem and agency):
        raise ValueError('missing key or dimension')
    created = datetime.fromisoformat(start)
    closed = hours = None
    if end:
        try:
            closed = datetime.fromisoformat(end)
            if closed < created:
                raise ValueError
            if status.lower() == 'closed':
                hours = (closed - created).total_seconds() / 3600
        except ValueError:
            closed = None
            audit['invalid_closure'] += 1
    try:
        lat, lon = float(lat), float(lon)
        if not (40.45 <= lat <= 40.95 and -74.30 <= lon <= -73.65):
            raise ValueError
    except ValueError:
        lat = lon = None
        audit['unmapped'] += 1
    return (key, str(created), str(closed) if closed else None, agency, problem,
            area.title() or 'Unspecified', status or 'Unknown', lat, lon, hours)


def load(path, dbpath='data/local.db'):
    url = os.getenv('DATABASE_URL')
    if url:
        import psycopg
        db = psycopg.connect(url)
    else:
        db = sqlite3.connect(dbpath)
        db.execute('PRAGMA foreign_keys=ON')
        db.execute('BEGIN')
    stats = Counter()
    seen = set()
    try:
        cur = db.cursor()
        schema = Path('sql/schema.sql').read_text()
        if not url:
            schema = schema.replace('OR REPLACE VIEW', 'VIEW IF NOT EXISTS')
        for statement in schema.split(';'):
            if statement.strip():
                cur.execute(statement)
        for table in ['request', 'agency', 'problem', 'borough']:
            cur.execute('DELETE FROM ' + table)

        def flush(batch):
            for table, index in [('agency', 3), ('problem', 4), ('borough', 5), ('request', None)]:
                records = batch if index is None else sorted({(r[index],) for r in batch})
                marks = ','.join(['%s' if url else '?'] * len(records[0]))
                cur.executemany(f'INSERT INTO {table} VALUES ({marks}) ON CONFLICT DO NOTHING', records)

        batch = []
        with gzip.open(path, 'rt', encoding='utf8', newline='') as stream:
            rows = csv.reader(stream)
            if next(rows) != FIELDS:
                raise ValueError('Unexpected CSV header')
            for row in rows:
                stats['input'] += 1
                if row and row[0].strip() in seen:
                    stats['duplicates'] += 1
                    continue
                try:
                    record = clean(row, stats)
                except ValueError:
                    stats['rejected'] += 1
                    continue
                seen.add(record[0])
                batch.append(record)
                if len(batch) == 5000:
                    flush(batch)
                    batch.clear()
            if batch:
                flush(batch)
        stats['loaded'] = db.execute('SELECT count(*) FROM request').fetchone()[0]
        if not seen or len(seen) != stats['loaded']:
            raise ValueError('Empty or inconsistent import')
        db.commit()
        return db, stats
    except Exception:
        db.rollback()
        db.close()
        raise

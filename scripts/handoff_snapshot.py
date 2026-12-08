"""Typed, checksum-verified demo snapshots for a teammate's independent database."""
import datetime as dt
from decimal import Decimal
import hashlib
import json
from pathlib import Path

from migration_common import TABLES, checksum, columns


def encode(value):
    if isinstance(value, dt.datetime):
        if value.tzinfo is not None:
            raise ValueError('Snapshot timestamps must not contain a timezone.')
        return {'datetime': value.isoformat(timespec='microseconds')}
    if isinstance(value, Decimal):
        return {'decimal': str(value)}
    if value is None or type(value) in (str, int):
        return value
    raise ValueError('Unsupported snapshot value type: ' + type(value).__name__)


def decode(value):
    if value is None or type(value) in (str, int):
        return value
    if isinstance(value, dict) and set(value) == {'datetime'}:
        result = dt.datetime.fromisoformat(value['datetime'])
        if result.tzinfo is not None:
            raise ValueError('Snapshot timestamps must not contain a timezone.')
        return result
    if isinstance(value, dict) and set(value) == {'decimal'}:
        result = Decimal(value['decimal'])
        if not result.is_finite():
            raise ValueError('Non-finite money in snapshot.')
        return result
    raise ValueError('Unsupported encoded snapshot value.')


def load_snapshot(path):
    snapshot = json.loads(Path(path).read_text(encoding='utf-8'))
    if snapshot.get('format') != 'campus-demo-snapshot-v1':
        raise ValueError('Unsupported snapshot format.')
    if set(snapshot.get('tables', {})) != set(TABLES):
        raise ValueError('Snapshot must contain exactly the eight business tables.')
    decoded = {}
    for table in TABLES:
        entry = snapshot['tables'][table]
        if entry.get('columns') != columns(table):
            raise ValueError('Snapshot column contract differs: ' + table)
        rows = [[decode(v) for v in row] for row in entry['rows']]
        if any(len(row) != len(columns(table)) for row in rows):
            raise ValueError('Snapshot row width differs: ' + table)
        keys = [row[0] for row in rows]
        if any(type(key) is not int or not 0 <= key <= 4294967295 for key in keys):
            raise ValueError('Invalid primary key: ' + table)
        if keys != sorted(set(keys)):
            raise ValueError('Primary keys must be unique and ordered: ' + table)
        if len(rows) != entry['row_count'] or checksum(rows) != entry['sha256']:
            raise ValueError('Snapshot row count/checksum mismatch: ' + table)
        next_id = entry['next_id']
        if type(next_id) is not int or not max(keys, default=0) < next_id <= 4294967295:
            raise ValueError('Invalid next primary key: ' + table)
        decoded[table] = rows
    return snapshot, decoded


def verify_assets(snapshot, snapshot_path):
    root = Path(snapshot_path).resolve().parent / 'uploads'
    seen = set()
    for entry in snapshot.get('uploads', []):
        relative = Path(entry['path'])
        if relative.is_absolute() or '..' in relative.parts or '\\' in entry['path']:
            raise ValueError('Invalid upload path in snapshot.')
        path = root / relative
        if not path.resolve().is_relative_to(root) or path.is_symlink():
            raise ValueError('Upload path escaped the asset directory.')
        if relative in seen:
            raise ValueError('Duplicate upload path in snapshot.')
        seen.add(relative)
        if hashlib.sha256(path.read_bytes()).hexdigest() != entry['sha256']:
            raise ValueError('Upload checksum mismatch: ' + relative.as_posix())
    return root

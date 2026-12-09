"""Export ONLY the original, verified 35-row demonstration dataset for handoff."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil

from handoff_snapshot import encode, load_snapshot, verify_assets
from migration_common import ROOT, TABLES, Target, checksum, columns, config, quote, timestamp, write_json


def export(cfg, output):
    baseline = json.loads((ROOT / 'evidence/migration/verification.json').read_text(encoding='utf-8'))
    if baseline['status'] != 'PASSED' or sum(x['target_rows'] for x in baseline['tables']) != 35:
        raise RuntimeError('Expected the original verified 35-row demo baseline.')
    expected = {x['table']:x for x in baseline['tables']}
    db = Target(cfg)
    snapshot = {'format':'campus-demo-snapshot-v1', 'exported_at':timestamp(),
        'purpose':'Course demonstration data only; independent local restoration for teammates.',
        'data_origin':'Repository init_data.sql plus leader original-application demonstration, 2026-12-07.',
        'source_baseline':'evidence/migration/verification.json', 'tables':{}, 'uploads':[]}
    try:
        db.execute('BEGIN ISOLATION LEVEL REPEATABLE READ READ ONLY')
        for table, (pk, _) in TABLES.items():
            rows = db.query('SELECT ' + ','.join(quote(c) for c in columns(table)) + f' FROM {quote(table)} ORDER BY {quote(pk)}')
            if len(rows) != expected[table]['target_rows'] or checksum(rows) != expected[table]['target_sha256']:
                raise RuntimeError('Dataset changed since the demo baseline; export refused: ' + table)
            value, called = db.query(f'SELECT last_value,is_called FROM {quote(table+"_"+pk+"_seq")}')[0]
            next_id = max(int(value) + (1 if called else 0), max((r[0] for r in rows), default=0)+1, 1)
            snapshot['tables'][table] = {'columns':columns(table), 'row_count':len(rows),
                'sha256':checksum(rows), 'next_id':next_id, 'rows':[[encode(v) for v in row] for row in rows]}
        for row in snapshot['tables']['goods_image']['rows']:
            url = row[columns('goods_image').index('image_url')]
            if not url.startswith('/static/uploads/'):
                continue
            relative = Path(url.removeprefix('/static/uploads/'))
            if relative.is_absolute() or '..' in relative.parts:
                raise ValueError('Invalid demo image path.')
            if any(x['path'] == relative.as_posix() for x in snapshot['uploads']):
                continue
            source = ROOT/'app/static/uploads'/relative
            destination = output.parent/'uploads'/relative
            destination.parent.mkdir(parents=True,exist_ok=True)
            shutil.copy2(source,destination)
            snapshot['uploads'].append({'path':relative.as_posix(),'bytes':source.stat().st_size,
                'sha256':hashlib.sha256(source.read_bytes()).hexdigest()})
        write_json(output,snapshot)
        loaded,_ = load_snapshot(output)
        verify_assets(loaded,output)
    finally:
        db.execute('ROLLBACK')
        db.close()
    print('Exported verified demo data: 8 tables, 35 rows,',len(snapshot['uploads']),'uploaded image file(s).')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,default=ROOT/'data/handoff/demo_snapshot.json')
    args = parser.parse_args()
    export(config(),args.output)

"""Restore the committed demo snapshot to an EMPTY local openGauss database."""
import argparse
from pathlib import Path
import sys

from handoff_snapshot import load_snapshot, verify_assets
from migration_common import ROOT, TABLES, Target, checksum, columns, config, quote, timestamp, write_json
from sync_uploads import sync


def restore(cfg, snapshot_path, uploads_root, report_path):
    report = {'started_at':timestamp(),'status':'FAILED','tables':[], 'target_database':cfg['target']['database']}
    db = None
    transaction = False
    try:
        snapshot, decoded = load_snapshot(snapshot_path)
        assets = verify_assets(snapshot,snapshot_path)
        db = Target(cfg)
        db.execute('BEGIN')
        transaction = True
        db.execute('LOCK TABLE '+','.join(quote(t) for t in TABLES)+' IN ACCESS EXCLUSIVE MODE')
        for table in TABLES:
            actual = [r[0] for r in db.query("SELECT column_name FROM information_schema.columns WHERE table_schema='public' AND table_name=$1 ORDER BY ordinal_position",(table,))]
            if actual != columns(table):
                raise RuntimeError('Apply 01_schema.sql and 02_triggers.sql first; column contract differs: '+table)
            if db.query(f'SELECT COUNT(*) FROM {quote(table)}')[0][0]:
                raise RuntimeError('Target is not empty; no data was overwritten: '+table)
        sync(assets,uploads_root,report_path.with_name(report_path.stem+'-uploads.json'))
        for table,(pk,_) in TABLES.items():
            names = columns(table)
            sql = 'INSERT INTO '+quote(table)+' ('+','.join(quote(c) for c in names)+') VALUES ('+','.join(f'${i+1}' for i in range(len(names)))+')'
            statement = db.db.prepare(sql)
            try:
                for row in decoded[table]:
                    statement(*row)
            finally:
                statement.close()
            actual = db.query('SELECT '+','.join(quote(c) for c in names)+f' FROM {quote(table)} ORDER BY {quote(pk)}')
            entry = snapshot['tables'][table]
            if checksum(actual) != entry['sha256']:
                raise RuntimeError('Pre-commit snapshot comparison failed: '+table)
            db.query('SELECT setval($1::text::regclass,$2::bigint,false)',(table+'_'+pk+'_seq',entry['next_id']))
            report['tables'].append({'table':table,'rows':len(actual),'sha256':checksum(actual),'next_id':entry['next_id'],'passed':True})
            print(f'{table}: restored and verified {len(actual)} rows',flush=True)
        db.execute('COMMIT')
        transaction = False
        report['status'] = 'PASSED'
    except Exception as exc:
        if transaction:
            db.execute('ROLLBACK')
        driver_error = type(exc).__module__.startswith('py_opengauss')
        report['error'] = {'type':type(exc).__name__,'sqlstate':getattr(exc,'code',None),
            'message':'Database write failed; no parameter values logged.' if driver_error else str(exc)}
        raise
    finally:
        report['finished_at'] = timestamp()
        write_json(report_path,report)
        if db:
            db.close()
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--snapshot',type=Path,default=ROOT/'data/handoff/demo_snapshot.json')
    parser.add_argument('--uploads-root',type=Path,default=ROOT/'app/static/uploads')
    parser.add_argument('--report',type=Path,default=ROOT/'evidence/handoff/local-restore.json')
    args = parser.parse_args()
    try:
        restore(config(),args.snapshot,args.uploads_root,args.report)
    except Exception as exc:
        print(f'Restore failed ({type(exc).__name__}); see {args.report}.',file=sys.stderr)
        sys.exit(1)

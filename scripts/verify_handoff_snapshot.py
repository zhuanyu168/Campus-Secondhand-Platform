"""Read-only verification against the committed snapshot; MySQL is not needed."""
import argparse
from pathlib import Path
import sys
from handoff_snapshot import load_snapshot
from migration_common import ROOT, TABLES, Target, checksum, columns, config, quote, timestamp, write_json


def verify(cfg,snapshot_path,output):
    snapshot, _ = load_snapshot(snapshot_path)
    report = {'checked_at':timestamp(),'status':'FAILED','target_database':cfg['target']['database'],'tables':[]}
    db = Target(cfg)
    try:
        db.execute('BEGIN ISOLATION LEVEL REPEATABLE READ READ ONLY')
        for table,(pk,_) in TABLES.items():
            rows = db.query('SELECT '+','.join(quote(c) for c in columns(table))+f' FROM {quote(table)} ORDER BY {quote(pk)}')
            actual = checksum(rows)
            expected = snapshot['tables'][table]
            passed = len(rows)==expected['row_count'] and actual==expected['sha256']
            report['tables'].append({'table':table,'expected_rows':expected['row_count'],'actual_rows':len(rows),
                'expected_sha256':expected['sha256'],'actual_sha256':actual,'passed':passed})
            print(f'{table}: {len(rows)} rows; '+('PASS' if passed else 'FAIL'))
        report['status'] = 'PASSED' if all(x['passed'] for x in report['tables']) else 'FAILED'
        print('Snapshot verification:',report['status'])
    except Exception as exc:
        report['error'] = type(exc).__name__
        raise
    finally:
        write_json(output,report)
        db.execute('ROLLBACK')
        db.close()
    return report['status']=='PASSED'


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--snapshot',type=Path,default=ROOT/'data/handoff/demo_snapshot.json')
    parser.add_argument('--report',type=Path,default=ROOT/'evidence/handoff/local-verify.json')
    args = parser.parse_args()
    sys.exit(0 if verify(config(),args.snapshot,args.report) else 1)

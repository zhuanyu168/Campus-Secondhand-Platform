"""Offline, insert-only migration. Refuses nonempty targets; rolls back on failure."""
import argparse
import sys
from pathlib import Path

from migration_common import (TABLES, Target, assert_schema, checksum, columns, config,
    quote, source_connect, source_query, source_snapshot, timestamp, write_json)


def migrate(cfg, report_path, batch_size):
    report = {'started_at': timestamp(), 'status': 'FAILED', 'tables': [],
              'source_database': cfg['source']['database'], 'target_database': cfg['target']['database']}
    source = target = None
    transaction = False
    table = pk_value = None
    try:
        source = source_connect(cfg)
        target = Target(cfg)
        source_snapshot(source)
        assert_schema(source, target)
        target.execute('BEGIN')
        transaction = True
        # Serialize import and block target application writes until COMMIT.
        target.execute('LOCK TABLE ' + ','.join(quote(t) for t in TABLES) + ' IN ACCESS EXCLUSIVE MODE')
        for table in TABLES:
            if target.query(f'SELECT COUNT(*) FROM {quote(table)}')[0][0]:
                raise RuntimeError(f'Target {table} is not empty. Use a NEW dedicated database; no rows were imported.')
        for table, (pk, _) in TABLES.items():
            names = columns(table)
            projection = ','.join(quote(c, True) for c in names)
            rows = source_query(source, f'SELECT {projection} FROM {quote(table, True)} ORDER BY {quote(pk, True)}')
            # Course dataset fits in memory. Batch grouping bounds statement lifetime,
            # but does not commit partial tables or change the source snapshot.
            sql = f'INSERT INTO {quote(table)} (' + ','.join(quote(c) for c in names) + ') VALUES (' + ','.join(f'${i+1}' for i in range(len(names))) + ')'
            statement = target.db.prepare(sql)
            try:
                for offset in range(0, len(rows), batch_size):
                    for row in rows[offset:offset + batch_size]:
                        pk_value = row[0]
                        statement(*row)
            finally:
                statement.close()
            imported = target.query(f'SELECT ' + ','.join(quote(c) for c in names) + f' FROM {quote(table)} ORDER BY {quote(pk)}')
            if checksum(rows) != checksum(imported):
                raise RuntimeError(f'Pre-commit content verification failed: {table}')
            source_next = source_query(source,
                'SELECT AUTO_INCREMENT FROM information_schema.TABLES WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME=%s', (table,))[0][0]
            maximum = max((r[0] for r in rows), default=0)
            next_id = max(maximum + 1, int(source_next or 1), 1)
            if next_id > 4294967295:
                raise RuntimeError(f'Unsigned ID space exhausted for {table}')
            seq = table + '_' + pk + '_seq'
            # setval is nontransactional. On failure the data rolls back; the next
            # successful empty-target run resets every sequence again.
            target.query('SELECT setval($1::text::regclass, $2::bigint, false)', (seq, next_id))
            entry = {'table': table, 'source_rows': len(rows), 'imported_rows': len(imported),
                'min_id': min((r[0] for r in rows), default=None), 'max_id': max((r[0] for r in rows), default=None),
                'next_id': next_id, 'sha256': checksum(rows)}
            report['tables'].append(entry)
            print(f'{table}: {len(rows)} rows verified, next_id={next_id}', flush=True)
        target.execute('COMMIT')
        transaction = False
        report['status'] = 'PASSED'
    except Exception as exc:
        if transaction:
            target.execute('ROLLBACK')
        driver_error = type(exc).__module__.startswith(('py_opengauss', 'pymysql'))
        report['error'] = {'table': table, 'primary_key': pk_value, 'type': type(exc).__name__,
            'sqlstate': getattr(exc, 'code', None),
            'message': 'Database operation failed; use table/key and SQLSTATE to diagnose.' if driver_error else str(exc)}
        raise
    finally:
        report['finished_at'] = timestamp()
        write_json(report_path, report)
        if source:
            source.rollback()
            source.close()
        if target:
            target.close()
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--confirm-writes-stopped', action='store_true', required=True,
                        help='Confirm source and target application writes are stopped and the source backup exists.')
    parser.add_argument('--report', type=Path, default=Path('evidence/migration/import.json'))
    parser.add_argument('--batch-size', type=int, default=500)
    args = parser.parse_args()
    if args.batch_size < 1:
        parser.error('--batch-size must be positive')
    try:
        migrate(config(), args.report, args.batch_size)
    except Exception as exc:
        print(f'Migration failed ({type(exc).__name__}); see {args.report}. No driver parameter values are printed.', file=sys.stderr)
        sys.exit(1)

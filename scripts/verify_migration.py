"""Read-only full-field comparison with exact numeric, NULL, and time semantics."""
import argparse
import sys
from pathlib import Path

from migration_common import (FOREIGN_KEYS, TABLES, Target, assert_schema, canonical,
    canonical_rows, checksum, columns, config, quote, source_connect, source_query,
    source_snapshot, timestamp, write_json)


def verify(cfg, output):
    report = {'checked_at': timestamp(), 'status': 'FAILED', 'tables': [], 'relationships': [], 'amounts': {}}
    source = source_connect(cfg)
    target = Target(cfg)
    try:
        source_snapshot(source)
        target.execute('BEGIN ISOLATION LEVEL REPEATABLE READ READ ONLY')
        assert_schema(source, target)
        for table, (pk, _) in TABLES.items():
            names = columns(table)
            left = source_query(source, 'SELECT ' + ','.join(quote(c, True) for c in names) + f' FROM {quote(table, True)} ORDER BY {quote(pk, True)}')
            right = target.query('SELECT ' + ','.join(quote(c) for c in names) + f' FROM {quote(table)} ORDER BY {quote(pk)}')
            a, b = {r[0]: r for r in left}, {r[0]: r for r in right}
            differences = []
            for key in sorted(a.keys() & b.keys()):
                for name, av, bv in zip(names, a[key], b[key]):
                    if canonical(av) != canonical(bv):
                        # Do not expose hashes or personal contact values in logs.
                        sensitive = table == 'user' and name in {'password', 'phone', 'email', 'wechat', 'real_name', 'student_id'}
                        differences.append({'primary_key': key, 'field': name,
                            'source': '[REDACTED]' if sensitive else canonical(av),
                            'target': '[REDACTED]' if sensitive else canonical(bv)})
            missing, extra = sorted(a.keys() - b.keys()), sorted(b.keys() - a.keys())
            entry = {'table': table, 'source_rows': len(left), 'target_rows': len(right),
                'missing_ids': missing, 'extra_ids': extra, 'field_differences': differences,
                'source_sha256': checksum(left), 'target_sha256': checksum(right),
                'passed': not (missing or extra or differences)}
            report['tables'].append(entry)
            print(f'{table}: {len(left)}/{len(right)} rows; ' + ('PASS' if entry['passed'] else 'FAIL'))
        for table, col, parent, parent_col in FOREIGN_KEYS:
            def sql(mysql):
                q = lambda name: quote(name, mysql)
                return f'SELECT COUNT(*) FROM {q(table)} c LEFT JOIN {q(parent)} p ON c.{q(col)}=p.{q(parent_col)} WHERE c.{q(col)} IS NOT NULL AND p.{q(parent_col)} IS NULL'
            left = source_query(source, sql(True))[0][0]
            right = target.query(sql(False))[0][0]
            report['relationships'].append({'relationship': f'{table}.{col}->{parent}.{parent_col}',
                'source_orphans': left, 'target_orphans': right, 'passed': left == right == 0})
        for col in ['price', 'original_price']:
            left = source_query(source, f'SELECT SUM({quote(col, True)}) FROM goods')[0][0]
            right = target.query(f'SELECT SUM({quote(col)}) FROM goods')[0][0]
            report['amounts'][col] = {'source': str(left), 'target': str(right), 'passed': canonical(left) == canonical(right)}
        # Source business inconsistencies are observations, not migration loss.
        report['business_observations'] = target.query("SELECT o.order_id, o.status, g.status FROM order_info o JOIN goods g ON g.goods_id=o.goods_id WHERE o.status IN ('confirmed','completed') AND g.status='on_sale' ORDER BY o.order_id")
        report['status'] = 'PASSED' if all(x['passed'] for x in report['tables'] + report['relationships'] + list(report['amounts'].values())) else 'FAILED'
        write_json(output, report)
        print(f"Overall: {report['status']}; {len(report['relationships'])} foreign-key relationships checked")
        return report['status'] == 'PASSED'
    except Exception as exc:
        report['error'] = {'type': type(exc).__name__, 'message': str(exc)}
        write_json(output, report)
        raise
    finally:
        source.rollback()
        source.close()
        target.execute('ROLLBACK')
        target.close()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--report', type=Path, default=Path('evidence/migration/verification.json'))
    args = parser.parse_args()
    sys.exit(0 if verify(config(), args.report) else 1)

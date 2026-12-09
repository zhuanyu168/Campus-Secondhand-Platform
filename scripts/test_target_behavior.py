"""Exercise constraints and post-migration writes only in the named test database."""
import argparse
import datetime as dt
import sys
from pathlib import Path
from migration_common import TABLES, Target, checksum, columns, config, quote, timestamp, write_json


def run(cfg, output):
    if not cfg['target']['database'].endswith('_test'):
        raise RuntimeError('Behavior tests require a separate database whose name ends with _test.')
    db = Target(cfg)
    report = {'checked_at': timestamp(), 'database': cfg['target']['database'], 'checks': []}
    sequence_states = {}
    def record(name, ok, **details):
        report['checks'].append({'name': name, 'passed': bool(ok), **details})
        print(name + ': ' + ('PASS' if ok else 'FAIL'))
    def snapshot():
        return {t: checksum(db.query('SELECT ' + ','.join(quote(c) for c in columns(t)) + f' FROM {quote(t)} ORDER BY {quote(pk)}')) for t, (pk, _) in TABLES.items()}
    def rejected(name, sql, expected_code, params=()):
        db.execute('SAVEPOINT bad_write')
        code = None
        try:
            db.query(sql, params)
        except Exception as exc:
            code = getattr(exc, 'code', None)
        finally:
            db.execute('ROLLBACK TO SAVEPOINT bad_write')
            db.execute('RELEASE SAVEPOINT bad_write')
        record(name, code == expected_code, expected_sqlstate=expected_code, actual_sqlstate=code)
    try:
        before = snapshot()
        for table, (pk, _) in TABLES.items():
            seq = table + '_' + pk + '_seq'
            sequence_states[seq] = db.query(f'SELECT last_value, is_called FROM {quote(seq)}')[0]
        db.execute('BEGIN')
        historical = dt.datetime(2020, 1, 2, 3, 4, 5)
        uid = db.query('INSERT INTO "user" (username,password,real_name,student_id,phone,region,updated_at) VALUES ($1,$2,$3,$4,$5,$6,$7) RETURNING user_id',
            ('migration_probe_seller','test-hash','迁移验证卖家','probe_seller','13000000000','北区',historical))[0][0]
        buyer = db.query('INSERT INTO "user" (username,password,real_name,student_id,phone,region) VALUES ($1,$2,$3,$4,$5,$6) RETURNING user_id',
            ('migration_probe_buyer','test-hash','迁移验证买家','probe_buyer','13000000001','南区'))[0][0]
        cid = db.query("INSERT INTO category(category_name) VALUES ('migration_probe_category') RETURNING category_id")[0][0]
        gid = db.query('INSERT INTO goods(seller_id,category_id,title,price,region,updated_at) VALUES ($1,$2,$3,$4,$5,$6) RETURNING goods_id',
            (uid,cid,'中文，逗号\n单引号\'与换行', '12.30','北区',historical))[0][0]
        image = db.query("INSERT INTO goods_image(goods_id,image_url) VALUES ($1,'/static/img/default-goods.svg') RETURNING image_id", (gid,))[0][0]
        favorite = db.query('INSERT INTO favorite(user_id,goods_id) VALUES ($1,$2) RETURNING favorite_id', (buyer,gid))[0][0]
        oid = db.query("INSERT INTO order_info(order_no,buyer_id,seller_id,goods_id,updated_at) VALUES ('MIGRATION_PROBE',$1,$2,$3,$4) RETURNING order_id", (buyer,uid,gid,historical))[0][0]
        log = db.query("INSERT INTO admin_log(admin_id,action) VALUES ($1,'migration_probe') RETURNING log_id", (uid,))[0][0]
        rid = db.query('INSERT INTO review(order_id,reviewer_id,seller_id,rating) VALUES ($1,$2,$3,5) RETURNING review_id', (oid,buyer,uid))[0][0]
        new_ids = dict(zip(TABLES, [uid,cid,gid,image,favorite,oid,log,rid]))
        for table, (pk, _) in TABLES.items():
            original_max = db.query(f'SELECT MAX({quote(pk)}) FROM {quote(table)} WHERE {quote(pk)} < $1', (new_ids[table],))[0][0]
            record(table + ' generated primary key', new_ids[table] >= 1 and (original_max is None or new_ids[table] > original_max), generated_id=new_ids[table])
        rejected('duplicate username', 'UPDATE "user" SET username=$1 WHERE user_id=$2', '23505', ('migration_probe_seller',buyer))
        rejected('duplicate student ID', 'UPDATE "user" SET student_id=$1 WHERE user_id=$2', '23505', ('probe_seller',buyer))
        for table, col, key, value in [('user','role',uid,'owner'),('user','status',uid,'gone'),('goods','condition_level',gid,'bad'),('goods','status',gid,'bad'),('order_info','status',oid,'bad')]:
            pk = TABLES[table][0]
            rejected(f'{table}.{col} invalid enum', f'UPDATE {quote(table)} SET {quote(col)}=$1 WHERE {quote(pk)}=$2', '23514', (value,key))
        for rating in [0,6]:
            rejected(f'rating {rating}', 'UPDATE review SET rating=$1 WHERE review_id=$2', '23514', (rating,rid))
        rejected('invalid image boolean', 'UPDATE goods_image SET is_main=2 WHERE image_id=$1', '23514', (image,))
        for value in [-1,4294967296]:
            rejected(f'view_count {value}', 'UPDATE goods SET view_count=$1 WHERE goods_id=$2', '23514', (value,gid))
        rejected('negative unsigned primary key', 'UPDATE "user" SET user_id=-1 WHERE user_id=$1', '23514', (buyer,))
        rejected('invalid foreign key', 'UPDATE goods SET category_id=4294967295 WHERE goods_id=$1', '23503', (gid,))
        rejected('category delete restricted', 'DELETE FROM category WHERE category_id=$1', '23503', (cid,))
        for table, key in [('user',uid),('goods',gid),('order_info',oid)]:
            pk = TABLES[table][0]
            get_time = lambda: db.query(f'SELECT updated_at FROM {quote(table)} WHERE {quote(pk)}=$1', (key,))[0][0]
            record(table + ' historical INSERT time preserved', get_time() == historical)
            db.query(f'UPDATE {quote(table)} SET updated_at=updated_at WHERE {quote(pk)}=$1', (key,))
            record(table + ' no-op UPDATE time preserved', get_time() == historical)
            field = {'user':'real_name','goods':'title','order_info':'remark'}[table]
            db.query(f'UPDATE {quote(table)} SET {quote(field)}=$1 WHERE {quote(pk)}=$2', ('changed',key))
            record(table + ' changed UPDATE time refreshed', get_time() > historical)
            db.query(f'UPDATE {quote(table)} SET {quote(field)}=$1,updated_at=$2 WHERE {quote(pk)}=$3', ('explicit',historical,key))
            record(table + ' explicit UPDATE time preserved', get_time() == historical)
        db.query('DELETE FROM goods WHERE goods_id=$1', (gid,))
        for table, pk, key in [('goods_image','image_id',image),('favorite','favorite_id',favorite),('order_info','order_id',oid),('review','review_id',rid)]:
            record(table + ' delete cascade', db.query(f'SELECT COUNT(*) FROM {quote(table)} WHERE {quote(pk)}=$1',(key,))[0][0] == 0)
        db.execute('ROLLBACK')
        record('test records rolled back; imported snapshot unchanged', snapshot() == before)
    except Exception as exc:
        try:
            db.execute('ROLLBACK')
        except Exception:
            pass
        report['error'] = {'type':type(exc).__name__, 'message':str(exc)}
        raise
    finally:
        for seq, (value, called) in sequence_states.items():
            db.query('SELECT setval($1::text::regclass,$2::bigint,$3::boolean)', (seq,int(value),called))
        report['status'] = 'PASSED' if report['checks'] and all(x['passed'] for x in report['checks']) and 'error' not in report else 'FAILED'
        write_json(output, report)
        db.close()
    return report['status'] == 'PASSED'


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--report', type=Path, default=Path('evidence/migration/target-behavior.json'))
    args = parser.parse_args()
    sys.exit(0 if run(config(), args.report) else 1)

"""Shared metadata and lossless adapters for the eight-table offline migration."""
import datetime as dt
import decimal
import hashlib
import json
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TABLES = {
    'user': ('user_id', 'username password real_name student_id phone email wechat region avatar role status created_at updated_at'),
    'category': ('category_id', 'category_name description sort_order created_at'),
    'goods': ('goods_id', 'seller_id category_id title description price original_price region condition_level status view_count contact_phone contact_wechat created_at updated_at'),
    'goods_image': ('image_id', 'goods_id image_url is_main sort_order created_at'),
    'favorite': ('favorite_id', 'user_id goods_id created_at'),
    'order_info': ('order_id', 'order_no buyer_id seller_id goods_id status remark created_at updated_at'),
    'admin_log': ('log_id', 'admin_id action target_type target_id detail created_at'),
    'review': ('review_id', 'order_id reviewer_id seller_id rating content created_at'),
}
FOREIGN_KEYS = [
    ('goods', 'seller_id', 'user', 'user_id'), ('goods', 'category_id', 'category', 'category_id'),
    ('goods_image', 'goods_id', 'goods', 'goods_id'),
    ('favorite', 'user_id', 'user', 'user_id'), ('favorite', 'goods_id', 'goods', 'goods_id'),
    ('order_info', 'buyer_id', 'user', 'user_id'), ('order_info', 'seller_id', 'user', 'user_id'),
    ('order_info', 'goods_id', 'goods', 'goods_id'), ('admin_log', 'admin_id', 'user', 'user_id'),
    ('review', 'order_id', 'order_info', 'order_id'), ('review', 'reviewer_id', 'user', 'user_id'),
    ('review', 'seller_id', 'user', 'user_id'),
]


def columns(table):
    pk, fields = TABLES[table]
    return [pk] + fields.split()


def quote(name, mysql=False):
    # Identifiers only come from this module or validated schema metadata.
    mark = '`' if mysql else '"'
    return mark + name.replace(mark, mark + mark) + mark


def config():
    path = os.environ.get('MIGRATION_CONFIG')
    if not path:
        raise RuntimeError('Set MIGRATION_CONFIG to a private JSON configuration file.')
    return json.loads(Path(path).read_text(encoding='utf-8'))


def source_connect(cfg):
    import pymysql
    return pymysql.connect(**cfg['source'], charset='utf8mb4', autocommit=False)


class Target:
    """py-opengauss supports the openGauss SHA256 authentication protocol."""
    def __init__(self, cfg):
        import py_opengauss
        options = cfg['target'].copy()
        database = options.pop('database')
        host = options.pop('host', '127.0.0.1')
        port = options.pop('port', 5432)
        self.db = py_opengauss.open(f'opengauss://{host}:{port}/{database}', **options)
        self.db.settings['client_encoding'] = 'UTF8'
        self.db.settings['timezone'] = 'Asia/Shanghai'
        self.db.settings['search_path'] = 'public'

    def query(self, sql, params=()):
        statement = self.db.prepare(sql)
        try:
            return list(statement(*params))
        finally:
            statement.close()

    def execute(self, sql):
        self.db.execute(sql)

    def close(self):
        self.db.close()


def source_query(conn, sql, params=()):
    with conn.cursor() as cur:
        cur.execute(sql, params or None)
        return list(cur.fetchall())


def source_snapshot(conn):
    source_query(conn, 'SET SESSION TRANSACTION ISOLATION LEVEL REPEATABLE READ')
    source_query(conn, 'START TRANSACTION WITH CONSISTENT SNAPSHOT, READ ONLY')


def assert_schema(source, target):
    actual = {r[0] for r in source_query(source,
        'SELECT TABLE_NAME FROM information_schema.TABLES WHERE TABLE_SCHEMA=DATABASE() AND TABLE_TYPE=%s', ('BASE TABLE',))}
    if actual != set(TABLES):
        raise RuntimeError(f'Source table set differs: {sorted(actual)}')
    for table in TABLES:
        left = [r[0] for r in source_query(source,
            'SELECT COLUMN_NAME FROM information_schema.COLUMNS WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME=%s ORDER BY ORDINAL_POSITION', (table,))]
        right = [r[0] for r in target.query(
            "SELECT column_name FROM information_schema.columns WHERE table_schema='public' AND table_name=$1 ORDER BY ordinal_position", (table,))]
        if left != columns(table) or right != columns(table):
            raise RuntimeError(f'Column contract differs for {table}: source={left}, target={right}')


def canonical(value):
    if value is None:
        return None
    if isinstance(value, (decimal.Decimal, int)):
        return {'number': format(decimal.Decimal(value).normalize(), 'f')}
    if isinstance(value, dt.datetime):
        if value.tzinfo is not None:
            raise ValueError('Expected naive DATETIME/TIMESTAMP; timezone conversion is not allowed.')
        return {'datetime': value.isoformat(timespec='microseconds')}
    if isinstance(value, dt.date):
        return {'date': value.isoformat()}
    if isinstance(value, (float, bytes)):
        raise TypeError(f'Unexpected lossy/undecoded value: {type(value).__name__}')
    return value


def canonical_rows(rows):
    return [[canonical(value) for value in row] for row in rows]


def checksum(rows):
    return hashlib.sha256(json.dumps(canonical_rows(rows), ensure_ascii=False,
        separators=(',', ':'), sort_keys=True).encode('utf-8')).hexdigest()


def write_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2, default=str) + '\n', encoding='utf-8')


def timestamp():
    return dt.datetime.now(dt.timezone(dt.timedelta(hours=8))).isoformat()

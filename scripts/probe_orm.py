"""Validate SQLAlchemy connectivity and RETURNING primary-key backfill in test DB."""
from pathlib import Path
import sys
from migration_common import config, timestamp, write_json

cfg = config()['target']
if not cfg['database'].endswith('_test'):
    raise RuntimeError('Use a separate _test database.')
from sqlalchemy import BigInteger, Column, String, Sequence, create_engine, text
from sqlalchemy.engine import URL
from sqlalchemy.orm import DeclarativeBase, Session

class Base(DeclarativeBase):
    pass

seq = Sequence('campus_orm_probe_id_seq')
class Probe(Base):
    __tablename__ = 'campus_orm_probe'
    id = Column(BigInteger, seq, server_default=seq.next_value(), primary_key=True)
    label = Column(String(100), nullable=False)

options = cfg.copy()
options['username'] = options.pop('user')
sslmode = options.pop('sslmode', 'disable')
engine = create_engine(URL.create('opengauss+psycopg2', **options, query={'sslmode':sslmode}))
report = {'checked_at':timestamp(), 'status':'FAILED', 'driver':'psycopg2 built against openGauss libpq', 'checks':[]}
try:
    with engine.connect() as connection:
        transaction = connection.begin()
        try:
            Base.metadata.create_all(connection)
            with Session(bind=connection) as session:
                obj = Probe(label='中文 ORM 主键回填')
                session.add(obj)
                session.flush()
                report['checks'].append({'name':'INSERT and generated primary-key backfill', 'passed':obj.id is not None, 'generated_id':obj.id})
                session.expire(obj)
                report['checks'].append({'name':'ORM SELECT round-trip', 'passed':obj.label == '中文 ORM 主键回填'})
                obj.label = '更新成功'
                session.flush()
                session.expire(obj)
                report['checks'].append({'name':'ORM UPDATE round-trip', 'passed':obj.label == '更新成功'})
        finally:
            transaction.rollback()
    report['status'] = 'PASSED' if all(x['passed'] for x in report['checks']) else 'FAILED'
except Exception as exc:
    report['error'] = {'type':type(exc).__name__, 'message':str(exc)}
    raise
finally:
    write_json(Path('evidence/migration/orm-probe.json'),report)
    engine.dispose()
print('ORM feasibility:', report['status'])
sys.exit(0 if report['status'] == 'PASSED' else 1)

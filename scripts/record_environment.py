"""Record versions and schema evidence without exposing connection credentials."""
import hashlib
import importlib.metadata
import platform
from pathlib import Path
import subprocess
from migration_common import ROOT, Target, config, source_connect, source_query, timestamp, write_json

cfg = config()
source, target = source_connect(cfg), Target(cfg)
try:
    packages = ['Flask','Flask-SQLAlchemy','SQLAlchemy','PyMySQL','py-opengauss','opengauss-sqlalchemy','psycopg2']
    info = {'captured_at':timestamp(),'os':platform.platform(),'python':platform.python_version(),
        'machine':platform.machine(),'packages':{name:importlib.metadata.version(name) for name in packages},
        'source_version':source_query(source,'SELECT VERSION()')[0][0],
        'target_version':target.query('SELECT version()')[0][0],
        'target_compatibility':target.query('SHOW sql_compatibility')[0][0],
        'target_encoding':target.query('SHOW server_encoding')[0][0],
        'target_timezone':target.query('SHOW timezone')[0][0],
        'source_settings':source_query(source,'SELECT @@global.time_zone, @@session.time_zone, @@character_set_database, @@collation_database'),
        'cpu':subprocess.check_output(['lscpu'],text=True),
        'memory':subprocess.check_output(['free','-h'],text=True),
        'files':{str(path.relative_to(ROOT)).replace('\\','/'):hashlib.sha256(path.read_bytes()).hexdigest()
            for path in [ROOT/'schema.sql',ROOT/'init_data.sql',*sorted((ROOT/'sql/opengauss').glob('*.sql'))]}}
    write_json(ROOT/'evidence/migration/environment.json',info)
    schema = {
        'tables':target.query("SELECT tablename FROM pg_tables WHERE schemaname='public' ORDER BY tablename"),
        'columns':target.query("SELECT table_name,column_name,data_type,is_nullable,column_default FROM information_schema.columns WHERE table_schema='public' ORDER BY table_name,ordinal_position"),
        'constraints':target.query("SELECT conrelid::regclass::text,conname,contype::text,pg_get_constraintdef(oid) FROM pg_constraint WHERE connamespace=(SELECT oid FROM pg_namespace WHERE nspname='public') ORDER BY conrelid,conname"),
        'indexes':target.query("SELECT tablename,indexname,indexdef FROM pg_indexes WHERE schemaname='public' ORDER BY tablename,indexname"),
        'triggers':target.query("SELECT tgname,pg_get_triggerdef(oid) FROM pg_trigger WHERE NOT tgisinternal ORDER BY tgname"),
        'sequences':target.query("SELECT relname,relkind::text FROM pg_class WHERE relnamespace=(SELECT oid FROM pg_namespace WHERE nspname='public') AND relkind IN ('S','L','z') ORDER BY relname"),
    }
    write_json(ROOT/'evidence/migration/target-schema.json',schema)
    print('Environment and full schema evidence saved.')
finally:
    source.close()
    target.close()

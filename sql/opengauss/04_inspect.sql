SELECT version();
SHOW sql_compatibility;
SHOW server_encoding;
SHOW timezone;
SELECT tablename FROM pg_tables WHERE schemaname='public' ORDER BY tablename;
SELECT table_name, column_name, data_type, is_nullable, column_default
FROM information_schema.columns WHERE table_schema='public'
ORDER BY table_name, ordinal_position;
SELECT conname, contype, pg_get_constraintdef(oid) FROM pg_constraint
WHERE connamespace=(SELECT oid FROM pg_namespace WHERE nspname='public') ORDER BY conrelid, conname;
SELECT tablename, indexname, indexdef FROM pg_indexes WHERE schemaname='public' ORDER BY tablename, indexname;
SELECT tgname, pg_get_triggerdef(oid) FROM pg_trigger WHERE NOT tgisinternal ORDER BY tgname;
SELECT relname,relkind FROM pg_class WHERE relnamespace=(SELECT oid FROM pg_namespace WHERE nspname='public') AND relkind IN ('S','L','z') ORDER BY relname;

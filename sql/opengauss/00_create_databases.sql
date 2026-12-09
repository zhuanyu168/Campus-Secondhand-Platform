-- Run as a database administrator connected to postgres, outside a transaction.
-- Create the campus_migrator LOGIN role separately with a locally supplied password.
CREATE DATABASE campus_secondhand_og WITH OWNER = campus_migrator TEMPLATE = template0 ENCODING = 'UTF8' DBCOMPATIBILITY = 'PG';
CREATE DATABASE campus_secondhand_og_test WITH OWNER = campus_migrator TEMPLATE = template0 ENCODING = 'UTF8' DBCOMPATIBILITY = 'PG';
\connect campus_secondhand_og
GRANT USAGE, CREATE ON SCHEMA public TO campus_migrator;
\connect campus_secondhand_og_test
GRANT USAGE, CREATE ON SCHEMA public TO campus_migrator;

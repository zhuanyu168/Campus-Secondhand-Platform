-- Reviewed against schema.sql. openGauss PG compatibility mode; public schema.
-- Apply ONCE to an empty dedicated database. No DROP, TRUNCATE or implicit overwrite.
-- Run as omm/sysadmin: openGauss restricts function creation in public.
CREATE OR REPLACE FUNCTION campus_touch_updated_at()
RETURNS trigger AS $$
BEGIN
    -- Preserve explicit updated_at assignments and no-op UPDATE behavior.
    -- INSERT has no trigger, so imported historical values and NULL stay intact.
    IF NEW IS DISTINCT FROM OLD AND NEW.updated_at IS NOT DISTINCT FROM OLD.updated_at THEN
        NEW.updated_at := date_trunc('second', statement_timestamp());
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER "trg_user_updated_at" BEFORE UPDATE ON "user"
FOR EACH ROW EXECUTE PROCEDURE campus_touch_updated_at();

CREATE TRIGGER "trg_goods_updated_at" BEFORE UPDATE ON "goods"
FOR EACH ROW EXECUTE PROCEDURE campus_touch_updated_at();

CREATE TRIGGER "trg_order_info_updated_at" BEFORE UPDATE ON "order_info"
FOR EACH ROW EXECUTE PROCEDURE campus_touch_updated_at();

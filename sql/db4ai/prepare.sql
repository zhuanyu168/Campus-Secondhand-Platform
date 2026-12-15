-- Freeze eligible listings once for v1. Never replace a previous training set.
-- The target is the advertised price, including unsold and withdrawn listings.
CREATE TABLE campus_price_samples AS
SELECT goods_id, CAST(original_price AS DOUBLE PRECISION) / 1000.0 AS original_price_scaled,
       CAST(CASE condition_level WHEN 'new' THEN 1.0 WHEN 'like_new' THEN 0.85
            WHEN 'used' THEN 0.65 WHEN 'old' THEN 0.4 END AS DOUBLE PRECISION) AS condition_score,
       CAST(price AS DOUBLE PRECISION) AS target_price
FROM goods
WHERE original_price > 0 AND price > 0
  AND condition_level IN ('new', 'like_new', 'used', 'old');

CREATE VIEW campus_price_train AS
SELECT * FROM campus_price_samples WHERE MOD(goods_id, 5) <> 0;
CREATE VIEW campus_price_test AS
SELECT * FROM campus_price_samples WHERE MOD(goods_id, 5) = 0;

-- Handoff snapshot: 5 training rows and 1 test row. Demonstration only.
SELECT 'train' AS split, COUNT(*) AS samples FROM campus_price_train
UNION ALL SELECT 'test', COUNT(*) FROM campus_price_test;
SELECT condition_score, COUNT(*) FROM campus_price_train GROUP BY condition_score;

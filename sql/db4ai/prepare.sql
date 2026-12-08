-- Run in the migrated application database; does not modify business rows.
-- Target is the listing price for goods with completed orders, NOT an audited
-- final transaction amount (order_info does not store that amount).
CREATE OR REPLACE VIEW campus_price_samples AS
SELECT goods_id, CAST(original_price AS DOUBLE PRECISION) / 1000.0 AS original_price_scaled,
       CAST(CASE condition_level WHEN 'new' THEN 1.0 WHEN 'like_new' THEN 0.85
            WHEN 'used' THEN 0.65 WHEN 'old' THEN 0.4 END AS DOUBLE PRECISION) AS condition_score,
       CAST(price AS DOUBLE PRECISION) AS target_price
FROM goods
WHERE original_price > 0 AND price > 0
  AND condition_level IN ('new', 'like_new', 'used', 'old')
  AND EXISTS (SELECT 1 FROM order_info o
              WHERE o.goods_id = goods.goods_id AND o.status = 'completed');

CREATE OR REPLACE VIEW campus_price_train AS
SELECT * FROM campus_price_samples WHERE MOD(goods_id, 5) <> 0;
CREATE OR REPLACE VIEW campus_price_test AS
SELECT * FROM campus_price_samples WHERE MOD(goods_id, 5) = 0;

-- Check counts and coverage BEFORE training. Recommended minimum: 20 train,
-- 5 test; all condition levels and the intended original-price range covered.
SELECT 'train' AS split, COUNT(*) AS samples FROM campus_price_train
UNION ALL SELECT 'test', COUNT(*) FROM campus_price_test;
SELECT condition_score, COUNT(*) FROM campus_price_train GROUP BY condition_score;

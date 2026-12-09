-- Maintenance only; stop all writers before running.
-- The importer additionally preserves the source AUTO_INCREMENT high-water mark.
SELECT setval('user_user_id_seq'::regclass, GREATEST(COALESCE(MAX("user_id"), 0) + 1, 1), false) FROM "user";
SELECT setval('category_category_id_seq'::regclass, GREATEST(COALESCE(MAX("category_id"), 0) + 1, 1), false) FROM "category";
SELECT setval('goods_goods_id_seq'::regclass, GREATEST(COALESCE(MAX("goods_id"), 0) + 1, 1), false) FROM "goods";
SELECT setval('goods_image_image_id_seq'::regclass, GREATEST(COALESCE(MAX("image_id"), 0) + 1, 1), false) FROM "goods_image";
SELECT setval('favorite_favorite_id_seq'::regclass, GREATEST(COALESCE(MAX("favorite_id"), 0) + 1, 1), false) FROM "favorite";
SELECT setval('order_info_order_id_seq'::regclass, GREATEST(COALESCE(MAX("order_id"), 0) + 1, 1), false) FROM "order_info";
SELECT setval('review_review_id_seq'::regclass, GREATEST(COALESCE(MAX("review_id"), 0) + 1, 1), false) FROM "review";
SELECT setval('admin_log_log_id_seq'::regclass, GREATEST(COALESCE(MAX("log_id"), 0) + 1, 1), false) FROM "admin_log";

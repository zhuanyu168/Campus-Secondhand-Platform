-- Reviewed against schema.sql. openGauss PG compatibility mode; public schema.
-- Apply ONCE to an empty dedicated database. No DROP, TRUNCATE or implicit overwrite.
CREATE SEQUENCE "user_user_id_seq" MINVALUE 0 MAXVALUE 4294967295 START WITH 1 NO CYCLE;

CREATE SEQUENCE "category_category_id_seq" MINVALUE 0 MAXVALUE 4294967295 START WITH 1 NO CYCLE;

CREATE SEQUENCE "goods_goods_id_seq" MINVALUE 0 MAXVALUE 4294967295 START WITH 1 NO CYCLE;

CREATE SEQUENCE "goods_image_image_id_seq" MINVALUE 0 MAXVALUE 4294967295 START WITH 1 NO CYCLE;

CREATE SEQUENCE "favorite_favorite_id_seq" MINVALUE 0 MAXVALUE 4294967295 START WITH 1 NO CYCLE;

CREATE SEQUENCE "order_info_order_id_seq" MINVALUE 0 MAXVALUE 4294967295 START WITH 1 NO CYCLE;

CREATE SEQUENCE "review_review_id_seq" MINVALUE 0 MAXVALUE 4294967295 START WITH 1 NO CYCLE;

CREATE SEQUENCE "admin_log_log_id_seq" MINVALUE 0 MAXVALUE 4294967295 START WITH 1 NO CYCLE;

CREATE TABLE "user" (
    "user_id" BIGINT DEFAULT nextval('user_user_id_seq'::regclass),
    "username" VARCHAR(50) NOT NULL,
    "password" VARCHAR(255) NOT NULL,
    "real_name" VARCHAR(50) NOT NULL,
    "student_id" VARCHAR(20) NOT NULL,
    "phone" VARCHAR(15) NOT NULL,
    "email" VARCHAR(100) DEFAULT NULL,
    "wechat" VARCHAR(50) DEFAULT NULL,
    "region" VARCHAR(50) NOT NULL,
    "avatar" VARCHAR(255) DEFAULT NULL,
    "role" VARCHAR(20) DEFAULT 'user',
    "status" VARCHAR(20) DEFAULT 'active',
    "created_at" TIMESTAMP(0) DEFAULT date_trunc('second', statement_timestamp()),
    "updated_at" TIMESTAMP(0) DEFAULT date_trunc('second', statement_timestamp()),
    PRIMARY KEY ("user_id"),
    CONSTRAINT "user_uk_username" UNIQUE ("username"),
    CONSTRAINT "user_uk_student_id" UNIQUE ("student_id"),
    CONSTRAINT "ck_user_role" CHECK ("role" IN ('user', 'admin')),
    CONSTRAINT "ck_user_status" CHECK ("status" IN ('active', 'banned')),
    CONSTRAINT "ck_user_user_id_uint32" CHECK ("user_id" BETWEEN 0 AND 4294967295)
);

ALTER SEQUENCE "user_user_id_seq" OWNED BY "user"."user_id";

CREATE TABLE "category" (
    "category_id" BIGINT DEFAULT nextval('category_category_id_seq'::regclass),
    "category_name" VARCHAR(50) NOT NULL,
    "description" VARCHAR(255) DEFAULT NULL,
    "sort_order" INT DEFAULT 0,
    "created_at" TIMESTAMP(0) DEFAULT date_trunc('second', statement_timestamp()),
    PRIMARY KEY ("category_id"),
    CONSTRAINT "category_uk_category_name" UNIQUE ("category_name"),
    CONSTRAINT "ck_category_category_id_uint32" CHECK ("category_id" BETWEEN 0 AND 4294967295)
);

ALTER SEQUENCE "category_category_id_seq" OWNED BY "category"."category_id";

CREATE TABLE "goods" (
    "goods_id" BIGINT DEFAULT nextval('goods_goods_id_seq'::regclass),
    "seller_id" BIGINT NOT NULL,
    "category_id" BIGINT NOT NULL,
    "title" VARCHAR(100) NOT NULL,
    "description" TEXT,
    "price" NUMERIC(10, 2) NOT NULL,
    "original_price" NUMERIC(10, 2) DEFAULT NULL,
    "region" VARCHAR(50) NOT NULL,
    "condition_level" VARCHAR(20) DEFAULT 'used',
    "status" VARCHAR(20) DEFAULT 'on_sale',
    "view_count" BIGINT DEFAULT 0,
    "contact_phone" VARCHAR(15) DEFAULT NULL,
    "contact_wechat" VARCHAR(50) DEFAULT NULL,
    "created_at" TIMESTAMP(0) DEFAULT date_trunc('second', statement_timestamp()),
    "updated_at" TIMESTAMP(0) DEFAULT date_trunc('second', statement_timestamp()),
    PRIMARY KEY ("goods_id"),
    CONSTRAINT "fk_goods_seller" FOREIGN KEY ("seller_id") REFERENCES "user" ("user_id") ON DELETE CASCADE,
    CONSTRAINT "fk_goods_category" FOREIGN KEY ("category_id") REFERENCES "category" ("category_id") ON DELETE RESTRICT,
    CONSTRAINT "ck_goods_condition_level" CHECK ("condition_level" IN ('new', 'like_new', 'used', 'old')),
    CONSTRAINT "ck_goods_status" CHECK ("status" IN ('on_sale', 'sold', 'off_shelf')),
    CONSTRAINT "ck_goods_goods_id_uint32" CHECK ("goods_id" BETWEEN 0 AND 4294967295),
    CONSTRAINT "ck_goods_seller_id_uint32" CHECK ("seller_id" BETWEEN 0 AND 4294967295),
    CONSTRAINT "ck_goods_category_id_uint32" CHECK ("category_id" BETWEEN 0 AND 4294967295),
    CONSTRAINT "ck_goods_view_count_uint32" CHECK ("view_count" BETWEEN 0 AND 4294967295)
);

ALTER SEQUENCE "goods_goods_id_seq" OWNED BY "goods"."goods_id";

CREATE TABLE "goods_image" (
    "image_id" BIGINT DEFAULT nextval('goods_image_image_id_seq'::regclass),
    "goods_id" BIGINT NOT NULL,
    "image_url" VARCHAR(255) NOT NULL,
    "is_main" SMALLINT DEFAULT 0,
    "sort_order" INT DEFAULT 0,
    "created_at" TIMESTAMP(0) DEFAULT date_trunc('second', statement_timestamp()),
    PRIMARY KEY ("image_id"),
    CONSTRAINT "chk_is_main_bool" CHECK ("is_main" IN (0, 1)),
    CONSTRAINT "fk_image_goods" FOREIGN KEY ("goods_id") REFERENCES "goods" ("goods_id") ON DELETE CASCADE,
    CONSTRAINT "ck_goods_image_image_id_uint32" CHECK ("image_id" BETWEEN 0 AND 4294967295),
    CONSTRAINT "ck_goods_image_goods_id_uint32" CHECK ("goods_id" BETWEEN 0 AND 4294967295)
);

ALTER SEQUENCE "goods_image_image_id_seq" OWNED BY "goods_image"."image_id";

CREATE TABLE "favorite" (
    "favorite_id" BIGINT DEFAULT nextval('favorite_favorite_id_seq'::regclass),
    "user_id" BIGINT NOT NULL,
    "goods_id" BIGINT NOT NULL,
    "created_at" TIMESTAMP(0) DEFAULT date_trunc('second', statement_timestamp()),
    PRIMARY KEY ("favorite_id"),
    CONSTRAINT "favorite_uk_user_goods" UNIQUE ("user_id", "goods_id"),
    CONSTRAINT "fk_favorite_user" FOREIGN KEY ("user_id") REFERENCES "user" ("user_id") ON DELETE CASCADE,
    CONSTRAINT "fk_favorite_goods" FOREIGN KEY ("goods_id") REFERENCES "goods" ("goods_id") ON DELETE CASCADE,
    CONSTRAINT "ck_favorite_favorite_id_uint32" CHECK ("favorite_id" BETWEEN 0 AND 4294967295),
    CONSTRAINT "ck_favorite_user_id_uint32" CHECK ("user_id" BETWEEN 0 AND 4294967295),
    CONSTRAINT "ck_favorite_goods_id_uint32" CHECK ("goods_id" BETWEEN 0 AND 4294967295)
);

ALTER SEQUENCE "favorite_favorite_id_seq" OWNED BY "favorite"."favorite_id";

CREATE TABLE "order_info" (
    "order_id" BIGINT DEFAULT nextval('order_info_order_id_seq'::regclass),
    "order_no" VARCHAR(50) NOT NULL,
    "buyer_id" BIGINT NOT NULL,
    "seller_id" BIGINT NOT NULL,
    "goods_id" BIGINT NOT NULL,
    "status" VARCHAR(20) DEFAULT 'pending',
    "remark" VARCHAR(255) DEFAULT NULL,
    "created_at" TIMESTAMP(0) DEFAULT date_trunc('second', statement_timestamp()),
    "updated_at" TIMESTAMP(0) DEFAULT date_trunc('second', statement_timestamp()),
    PRIMARY KEY ("order_id"),
    CONSTRAINT "order_info_uk_order_no" UNIQUE ("order_no"),
    CONSTRAINT "fk_order_buyer" FOREIGN KEY ("buyer_id") REFERENCES "user" ("user_id") ON DELETE CASCADE,
    CONSTRAINT "fk_order_seller" FOREIGN KEY ("seller_id") REFERENCES "user" ("user_id") ON DELETE CASCADE,
    CONSTRAINT "fk_order_goods" FOREIGN KEY ("goods_id") REFERENCES "goods" ("goods_id") ON DELETE CASCADE,
    CONSTRAINT "ck_order_info_status" CHECK ("status" IN ('pending', 'confirmed', 'completed', 'cancelled')),
    CONSTRAINT "ck_order_info_order_id_uint32" CHECK ("order_id" BETWEEN 0 AND 4294967295),
    CONSTRAINT "ck_order_info_buyer_id_uint32" CHECK ("buyer_id" BETWEEN 0 AND 4294967295),
    CONSTRAINT "ck_order_info_seller_id_uint32" CHECK ("seller_id" BETWEEN 0 AND 4294967295),
    CONSTRAINT "ck_order_info_goods_id_uint32" CHECK ("goods_id" BETWEEN 0 AND 4294967295)
);

ALTER SEQUENCE "order_info_order_id_seq" OWNED BY "order_info"."order_id";

CREATE TABLE "review" (
    "review_id" BIGINT DEFAULT nextval('review_review_id_seq'::regclass),
    "order_id" BIGINT NOT NULL,
    "reviewer_id" BIGINT NOT NULL,
    "seller_id" BIGINT NOT NULL,
    "rating" SMALLINT NOT NULL,
    "content" TEXT,
    "created_at" TIMESTAMP(0) DEFAULT date_trunc('second', statement_timestamp()),
    PRIMARY KEY ("review_id"),
    CONSTRAINT "review_uk_order" UNIQUE ("order_id"),
    CONSTRAINT "chk_rating_range" CHECK ("rating" BETWEEN 1 AND 5),
    CONSTRAINT "fk_review_order" FOREIGN KEY ("order_id") REFERENCES "order_info" ("order_id") ON DELETE CASCADE,
    CONSTRAINT "fk_review_reviewer" FOREIGN KEY ("reviewer_id") REFERENCES "user" ("user_id") ON DELETE CASCADE,
    CONSTRAINT "fk_review_seller" FOREIGN KEY ("seller_id") REFERENCES "user" ("user_id") ON DELETE CASCADE,
    CONSTRAINT "ck_review_review_id_uint32" CHECK ("review_id" BETWEEN 0 AND 4294967295),
    CONSTRAINT "ck_review_order_id_uint32" CHECK ("order_id" BETWEEN 0 AND 4294967295),
    CONSTRAINT "ck_review_reviewer_id_uint32" CHECK ("reviewer_id" BETWEEN 0 AND 4294967295),
    CONSTRAINT "ck_review_seller_id_uint32" CHECK ("seller_id" BETWEEN 0 AND 4294967295)
);

ALTER SEQUENCE "review_review_id_seq" OWNED BY "review"."review_id";

CREATE TABLE "admin_log" (
    "log_id" BIGINT DEFAULT nextval('admin_log_log_id_seq'::regclass),
    "admin_id" BIGINT NOT NULL,
    "action" VARCHAR(50) NOT NULL,
    "target_type" VARCHAR(50) DEFAULT NULL,
    "target_id" BIGINT DEFAULT NULL,
    "detail" TEXT,
    "created_at" TIMESTAMP(0) DEFAULT date_trunc('second', statement_timestamp()),
    PRIMARY KEY ("log_id"),
    CONSTRAINT "fk_log_admin" FOREIGN KEY ("admin_id") REFERENCES "user" ("user_id") ON DELETE CASCADE,
    CONSTRAINT "ck_admin_log_log_id_uint32" CHECK ("log_id" BETWEEN 0 AND 4294967295),
    CONSTRAINT "ck_admin_log_admin_id_uint32" CHECK ("admin_id" BETWEEN 0 AND 4294967295),
    CONSTRAINT "ck_admin_log_target_id_uint32" CHECK ("target_id" BETWEEN 0 AND 4294967295)
);

ALTER SEQUENCE "admin_log_log_id_seq" OWNED BY "admin_log"."log_id";

CREATE INDEX "user_idx_region" ON "user" ("region");

CREATE INDEX "goods_idx_seller" ON "goods" ("seller_id");

CREATE INDEX "goods_idx_category" ON "goods" ("category_id");

CREATE INDEX "goods_idx_region" ON "goods" ("region");

CREATE INDEX "goods_idx_status" ON "goods" ("status");

CREATE INDEX "goods_idx_price" ON "goods" ("price");

CREATE INDEX "goods_idx_created_at" ON "goods" ("created_at");

CREATE INDEX "goods_image_idx_goods" ON "goods_image" ("goods_id");

CREATE INDEX "favorite_idx_goods" ON "favorite" ("goods_id");

CREATE INDEX "order_info_idx_buyer" ON "order_info" ("buyer_id");

CREATE INDEX "order_info_idx_seller" ON "order_info" ("seller_id");

CREATE INDEX "order_info_idx_goods" ON "order_info" ("goods_id");

CREATE INDEX "order_info_idx_status" ON "order_info" ("status");

CREATE INDEX "review_idx_seller" ON "review" ("seller_id");

CREATE INDEX "review_idx_reviewer" ON "review" ("reviewer_id");

CREATE INDEX "admin_log_idx_admin" ON "admin_log" ("admin_id");

CREATE INDEX "admin_log_idx_action" ON "admin_log" ("action");

CREATE INDEX "admin_log_idx_target" ON "admin_log" ("target_type", "target_id");

CREATE INDEX "admin_log_idx_created_at" ON "admin_log" ("created_at");

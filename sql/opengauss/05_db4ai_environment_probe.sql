-- Administrator runs in campus_secondhand_og_test, with application writes stopped.
-- Synthetic arithmetic data checks the engine only; it is NOT a product-price model.
CREATE MODEL campus_environment_probe_model
USING linear_regression
FEATURES x
TARGET y
FROM (SELECT n::double precision / 40 AS x, (2*n::double precision / 40 + 1) AS y
      FROM generate_series(1,40) AS n) AS training;
SELECT * FROM gs_explain_model('campus_environment_probe_model');
SELECT PREDICT BY campus_environment_probe_model (FEATURES 0.5::double precision) AS smoke_prediction;
DROP MODEL campus_environment_probe_model;

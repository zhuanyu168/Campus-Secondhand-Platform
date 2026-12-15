-- Held-out data is never passed to CREATE MODEL. Empty test set gives NULL
-- metrics: this is NOT a successful evaluation. Baseline uses training mean.
SELECT COUNT(*) AS test_samples, COUNT(predicted_price) AS valid_predictions,
       AVG(ABS(predicted_price - target_price)) AS model_mae_yuan,
       SQRT(AVG(POWER(predicted_price - target_price, 2))) AS model_rmse_yuan,
       AVG(ABS(baseline_price - target_price)) AS baseline_mae_yuan
FROM (
    SELECT target_price,
           PREDICT BY campus_price_v1
               (FEATURES original_price_scaled, condition_score) AS predicted_price,
           (SELECT AVG(target_price) FROM campus_price_train) AS baseline_price
    FROM campus_price_test
) AS evaluation;

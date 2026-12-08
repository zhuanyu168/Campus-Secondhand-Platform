-- Run prepare.sql first and inspect sample counts. Training is an offline admin
-- operation, never triggered by a public page request. Model name is versioned;
-- an existing model is not overwritten. Use DROP MODEL campus_price_v1 only
-- when deliberately retraining after retaining evaluation evidence.
CREATE MODEL campus_price_v1 USING linear_regression
FEATURES original_price_scaled, condition_score TARGET target_price
FROM campus_price_train
WITH learning_rate = 0.01, max_iterations = 1000;

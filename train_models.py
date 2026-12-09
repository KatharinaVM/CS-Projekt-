# The following code was developed with the assistance of OpenAI's ChatGPT.

# This script uses supervised regression to predict personal endurance difficulty on a scale from 1 to 10 based on synthetic training data.
# Our approach is to split the data into training, validation and test sets, compare four regression models and optimize the SVR hyperparameters.
# The selected model is retrained, evaluated on unseen hikes and checked for plausible predictions before being saved for use in our hiking app.

import pandas as pd

# Loads the synthetic training data from the CSV file.
# Displays the number of records, unique hikes and the first five rows to check that the dataset was loaded correctly.
df = pd.read_csv("synthetic_endurance_data.csv")
print("Number of data rows:", len(df))
print("Number of unique hikes:", df["hike_id"].nunique())
print("\nFirst 5 rows:")
print(df.head())

# Defines the seven input features (X) and the target variable (y).
# The model learns to predict personal endurance difficulty from 1 to 10.
features = [
    "distance_km",
    "duration_min",
    "ascent_m",
    "descent_m",
    "fitness_level",
    "experience_level",
    "age"
]

X = df[features]

y = df["effort_rating"]

# Check the dimensions of the input features and target variable.
print("\nNumber of features:", X.shape[1])
print("Shape of X:", X.shape)
print("Shape of y:", y.shape)

from sklearn.model_selection import GroupShuffleSplit

# Group profiles by hike ID to prevent the same hike from appearing across datasets.
# Since each hike is combined with multiple user profiles, all records of the same hike must remain in the same dataset.
groups = df["hike_id"]

# First split: 70% for training and 30% held aside for validation and testing.
split1 = GroupShuffleSplit(
    n_splits=1,
    test_size=0.30,
    random_state=42
)

train_idx, temp_idx = next(
    split1.split(X, y, groups=groups)
)

# Second split: divide the remaining data equally into validation and test sets.
split2 = GroupShuffleSplit(
    n_splits=1,
    test_size=0.50,
    random_state=42
)

val_relative_idx, test_relative_idx = next(
    split2.split(
        X.iloc[temp_idx],
        y.iloc[temp_idx],
        groups=groups.iloc[temp_idx]
    )
)
# Map the selected validation and test rows back to their original positions in the full dataset.
val_idx = temp_idx[val_relative_idx]
test_idx = temp_idx[test_relative_idx]

# Create the training, validation and test datasets.
X_train, y_train = X.iloc[train_idx], y.iloc[train_idx]
X_val, y_val = X.iloc[val_idx], y.iloc[val_idx]
X_test, y_test = X.iloc[test_idx], y.iloc[test_idx]

# Collect the unique hike IDs from each dataset.
train_hikes = set(groups.iloc[train_idx])
val_hikes = set(groups.iloc[val_idx])
test_hikes = set(groups.iloc[test_idx])

# Verify that no hike appears in more than one dataset to ensure that the model is evaluated on unseen hikes.
assert train_hikes.isdisjoint(val_hikes)
assert train_hikes.isdisjoint(test_hikes)
assert val_hikes.isdisjoint(test_hikes)


# Display the number of records and unique hikes in each dataset to verify the distribution after splitting.
print("\n--- Data Split ---")
print("Training:", len(X_train), "rows,", len(train_hikes), "hikes")
print("Validation:", len(X_val), "rows,", len(val_hikes), "hikes")
print("Test:", len(X_test), "rows,", len(test_hikes), "hikes")
print("No hike overlap between datasets!")



from sklearn.linear_model import LinearRegression
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import mean_squared_error, mean_absolute_error, r2_score
import numpy as np

# Use linear regression as a simple baseline model to assess whether linear relationships are sufficient to predict effort ratings.

# Standardize the input features because they have different units and scales (e.g. distance in km, ascent in m and fitness from 1 to 5).
# The pipeline ensures consistent preprocessing during training and prediction.
linear_model = Pipeline([
    ("scaler", StandardScaler()),
    ("model", LinearRegression())
])

# Train the linear regression model on the training set to learn the relationship between the input features and effort ratings.
linear_model.fit(X_train, y_train)

# Predict effort ratings for unseen hikes in the validation set to evaluate how well the model generalizes to new data.
y_pred = linear_model.predict(X_val)

# Limit predictions to the rating scale from 1 to 10.
y_pred = np.clip(y_pred, 1, 10)

# Evaluate the model using four regression metrics to assess prediction accuracy from different perspectives.

mse = mean_squared_error(y_val, y_pred) # average squared prediction error, penalizing larger errors.
rmse = np.sqrt(mse) # square root of MSE, expressed in rating points.
mae = mean_absolute_error(y_val, y_pred) # average absolute difference between predicted and target ratings.
r2 = r2_score(y_val, y_pred) # proportion of variance in the target ratings explained by the model.

# Display the validation results for the subsequent model comparison.
print("\n--- Linear Regression Results ---")
print(f"MSE:  {mse:.4f}")
print(f"RMSE: {rmse:.4f}")
print(f"MAE:  {mae:.4f}")
print(f"R²:   {r2:.4f}")



from sklearn.svm import SVR

# Use SVR to investigate whether non-linear relationships between hiking characteristics and personal profiles improve predictions.
# Standardize the input features because SVR is sensitive to different scales.

# RBF kernel: enables the model to learn non-linear relationships.
# C: controls the penalty for prediction errors outside the tolerance margin.
# Epsilon: defines the tolerance margin within which errors are not penalized.

# Support Vector Regression
svr_model = Pipeline([
    ("scaler", StandardScaler()),
    ("model", SVR(kernel="rbf", C=10, epsilon=0.2))
])

# Train the model on the training dataset.
svr_model.fit(X_train, y_train)

# Predict ratings for the validation dataset.
y_pred_svr = svr_model.predict(X_val)

# Limit predictions to the rating scale from 1 to 10.
y_pred_svr = np.clip(y_pred_svr, 1, 10)

# Calculate prediction errors and the R² score.
mse_svr = mean_squared_error(y_val, y_pred_svr)
rmse_svr = np.sqrt(mse_svr)
mae_svr = mean_absolute_error(y_val, y_pred_svr)
r2_svr = r2_score(y_val, y_pred_svr)

print("\n--- Support Vector Regression Results ---")
print(f"MSE:  {mse_svr:.4f}")
print(f"RMSE: {rmse_svr:.4f}")
print(f"MAE:  {mae_svr:.4f}")
print(f"R²:   {r2_svr:.4f}")


# Use Random Forest to capture non-linear relationships and interactions
# between features by combining predictions from multiple decision trees.
# Limit tree complexity to reduce the risk of overfitting.

from sklearn.ensemble import RandomForestRegressor

# Random Forest Model
rf_model = RandomForestRegressor(
    n_estimators=100, #number of decision trees in the forest.
    max_depth=12, #maximum depth of each tree.
    min_samples_leaf=3, #minimum number of data records in each leaf.
    random_state=42, #ensures reproducible results.
    n_jobs=-1 #uses all available CPU cores to speed up training.
)

# Train the model on the training dataset.
rf_model.fit(X_train, y_train)

# Predict ratings for the validation dataset.
y_pred_rf = rf_model.predict(X_val)

# Limit predictions to the rating scale from 1 to 10.
y_pred_rf = np.clip(y_pred_rf, 1, 10)

# Calculate prediction errors and the R² score.
mse_rf = mean_squared_error(y_val, y_pred_rf)
rmse_rf = np.sqrt(mse_rf)
mae_rf = mean_absolute_error(y_val, y_pred_rf)
r2_rf = r2_score(y_val, y_pred_rf)

print("\n--- Random Forest Results ---")
print(f"MSE:  {mse_rf:.4f}")
print(f"RMSE: {rmse_rf:.4f}")
print(f"MAE:  {mae_rf:.4f}")
print(f"R²:   {r2_rf:.4f}")


# Use XGBoost to capture complex non-linear relationships by building decision trees sequentially, with each new tree reducing previous errors.
# Limit model complexity and use random sampling to reduce overfitting.

from xgboost import XGBRegressor

# XGBoost
xgb_model = XGBRegressor(
    n_estimators=200, #number of boosting trees.
    max_depth=4, #maximum depth of each tree.
    learning_rate=0.05, #controls the contribution of each new tree.
    subsample=0.8, #proportion of training records used for each tree.
    colsample_bytree=0.9, #proportion of input features used for each tree.
    objective="reg:squarederror", #use squared error as the training loss function.
    random_state=42, #ensures reproducible results.
    n_jobs=-1 #uses all available CPU cores.
)

# Train the model on the training dataset.
xgb_model.fit(X_train, y_train)

# Predict ratings for the validation dataset.
y_pred_xgb = xgb_model.predict(X_val)

# Limit predictions to the rating scale from 1 to 10.
y_pred_xgb = np.clip(y_pred_xgb, 1, 10)

# Calculate prediction errors and the R² score.
mse_xgb = mean_squared_error(y_val, y_pred_xgb)
rmse_xgb = np.sqrt(mse_xgb)
mae_xgb = mean_absolute_error(y_val, y_pred_xgb)
r2_xgb = r2_score(y_val, y_pred_xgb)

print("\n--- XGBoost Results ---")
print(f"MSE:  {mse_xgb:.4f}")
print(f"RMSE: {rmse_xgb:.4f}")
print(f"MAE:  {mae_xgb:.4f}")
print(f"R²:   {r2_xgb:.4f}")



# Collect the validation metrics for all four models.
results = pd.DataFrame([
    {
        "Model": "Linear Regression",
        "MSE": mse,
        "RMSE": rmse,
        "MAE": mae,
        "R2": r2
    },
    {
        "Model": "SVR",
        "MSE": mse_svr,
        "RMSE": rmse_svr,
        "MAE": mae_svr,
        "R2": r2_svr
    },
    {
        "Model": "Random Forest",
        "MSE": mse_rf,
        "RMSE": rmse_rf,
        "MAE": mae_rf,
        "R2": r2_rf
    },
    {
        "Model": "XGBoost",
        "MSE": mse_xgb,
        "RMSE": rmse_xgb,
        "MAE": mae_xgb,
        "R2": r2_xgb
    }
])

# Sort models by mean squared error (lowest first).
results = results.sort_values("MSE")

# Save the model comparison to a CSV file.
results.to_csv("model_comparison.csv", index=False)

# Display the ranked model comparison.
print("\n--- Model Comparison ---")
print(results.to_string(index=False))
print("\nResults saved to model_comparison.csv")



# SVR Hyperparameter Tuning
# Further optimize SVR by testing different combinations of C and epsilon to find the configuration with the lowest validation MSE.

from sklearn.svm import SVR

# Test combinations of C and epsilon to tune the SVR model.
C_values = [0.1, 1, 10, 100] # C controls the penalty for prediction errors outside the tolerance margin.
epsilon_values = [0.1, 0.2, 0.5] # Epsilon defines the tolerance margin for prediction errors.

# Initialize the variables used to track the best parameter combination.
best_mse = float("inf")
best_params = None

print("\n--- SVR Hyperparameter Tuning ---")

for C in C_values:
    for epsilon in epsilon_values:

        # Create a new SVR pipeline for each parameter combination.
        model = Pipeline([
            ("scaler", StandardScaler()),
            ("model", SVR(kernel="rbf", C=C, epsilon=epsilon))
        ])

        # Train the candidate model.
        model.fit(X_train, y_train)

        # Predict ratings on the validation dataset.
        predictions = np.clip(model.predict(X_val), 1, 10)

        # Calculate mean squared error.
        score = mean_squared_error(y_val, predictions)

        print(f"C={C}, epsilon={epsilon}: MSE={score:.4f}")

        # Update the best parameters whenever a lower MSE is achieved.
        if score < best_mse:
            best_mse = score
            best_params = (C, epsilon)

print("\nBest SVR Parameters:")
print("C:", best_params[0])
print("epsilon:", best_params[1])
print(f"Best Validation MSE: {best_mse:.4f}")


# Create the final SVR pipeline using the best-performing hyperparameters

best_svr_model = Pipeline([
    ("scaler", StandardScaler()),
    ("model", SVR(
        kernel="rbf",
        C=best_params[0],
        epsilon=best_params[1]
    ))
])

print("\nSelected SVR model ready.")
print("C =", best_params[0])
print("epsilon =", best_params[1])


# Combine the training and validation sets to provide more training data for the final model.
# Keep the test set separate for an independent final evaluation.
X_train_final = pd.concat([X_train, X_val])
y_train_final = pd.concat([y_train, y_val])

# Train the selected SVR model on the combined data.
best_svr_model.fit(X_train_final, y_train_final)

# Make predictions on the held-out test dataset.
y_test_pred = best_svr_model.predict(X_test)

# Limit predictions to the rating scale from 1 to 10.
y_test_pred = np.clip(y_test_pred, 1, 10)

# Calculate final test metrics.
test_mse = mean_squared_error(y_test, y_test_pred)
test_rmse = np.sqrt(test_mse)
test_mae = mean_absolute_error(y_test, y_test_pred)
test_r2 = r2_score(y_test, y_test_pred)

print("\n--- FINAL TEST RESULTS (SVR) ---")
print(f"MSE:  {test_mse:.4f}")
print(f"RMSE: {test_rmse:.4f}")
print(f"MAE:  {test_mae:.4f}")
print(f"R²:   {test_r2:.4f}")



# FINAL TEST: LINEAR REGRESSION 

# Retrain linear regression on the combined training and validation data.
linear_model.fit(X_train_final, y_train_final)

# Predict ratings on the held-out test dataset.
y_test_pred_linear = linear_model.predict(X_test)

# Limit predictions to the rating scale from 1 to 10.
y_test_pred_linear = np.clip(y_test_pred_linear, 1, 10)

# Calculate the same test metrics to assess whether the optimized
# SVR provides an improvement over the linear regression model.
linear_test_mse = mean_squared_error(y_test, y_test_pred_linear)
linear_test_rmse = np.sqrt(linear_test_mse)
linear_test_mae = mean_absolute_error(y_test, y_test_pred_linear)
linear_test_r2 = r2_score(y_test, y_test_pred_linear)

print("\n--- FINAL TEST RESULTS (LINEAR REGRESSION) ---")
print(f"MSE:  {linear_test_mse:.4f}")
print(f"RMSE: {linear_test_rmse:.4f}")
print(f"MAE:  {linear_test_mae:.4f}")
print(f"R²:   {linear_test_r2:.4f}")



# Perform plausibility checks to assess whether the trained SVR model responds logically to changes in hiking and user characteristics.
# Change one feature at a time while keeping all other features constant.

# Select one example hike from the test dataset.
example = X_test.iloc[[0]].copy()

# Calculate the baseline rating.
base_rating = best_svr_model.predict(example)[0]

# Check how changing fitness affects the predicted rating.
more_fitness = example.copy()
more_fitness["fitness_level"] = 5
less_fitness = example.copy()
less_fitness["fitness_level"] = 1

rating_fit_1 = best_svr_model.predict(less_fitness)[0]
rating_fit_5 = best_svr_model.predict(more_fitness)[0]

# Check how changing experience affects the predicted rating.
less_experience = example.copy()
less_experience["experience_level"] = 1
more_experience = example.copy()
more_experience["experience_level"] = 5

rating_exp_1 = best_svr_model.predict(less_experience)[0]
rating_exp_5 = best_svr_model.predict(more_experience)[0]

# Check how adding ascent affects the predicted rating.
more_ascent = example.copy()
more_ascent["ascent_m"] += 500

rating_more_ascent = best_svr_model.predict(more_ascent)[0]

print("\n--- PLAUSIBILITY TEST ---")
print(f"Original rating: {base_rating:.2f}")
print(f"Fitness 1: {rating_fit_1:.2f}")
print(f"Fitness 5: {rating_fit_5:.2f}")
print(f"Experience 1: {rating_exp_1:.2f}")
print(f"Experience 5: {rating_exp_5:.2f}")
print(f"Original ascent: {base_rating:.2f}")
print(f"+500m ascent: {rating_more_ascent:.2f}")




import joblib

# Save the trained SVR pipeline, including the fitted scaler, so the hiking app can make predictions without retraining the model.

joblib.dump(best_svr_model, "best_endurance_model.joblib")

print("\nSVR model saved successfully!")
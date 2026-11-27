import pandas as pd

# Unsere synthetischen Trainingsdaten einlesen
df = pd.read_csv("synthetic_endurance_data.csv")

# Überblick über den Datensatz
print("Anzahl Datenzeilen:", len(df))
print("Anzahl Wanderungen:", df["hike_id"].nunique())
print("\nDie ersten 5 Zeilen:")
print(df.head())

# Die 7 Eingabeparameter für unser ML-Modell
features = [
    "distance_km",
    "duration_min",
    "ascent_m",
    "descent_m",
    "fitness_level",
    "experience_level",
    "age"
]

# X = Eingabedaten
X = df[features]

# y = Wert, den das Modell vorhersagen soll
y = df["effort_rating"]

# Kontrolle
print("\nAnzahl Features:", X.shape[1])
print("Form von X:", X.shape)
print("Form von y:", y.shape)

from sklearn.model_selection import GroupShuffleSplit

# hike_id identifiziert die zusammengehörenden Nutzerprofile
groups = df["hike_id"]

# 1. Aufteilung: 70 % Training, 30 % vorläufiger Rest
split1 = GroupShuffleSplit(
    n_splits=1,
    test_size=0.30,
    random_state=42
)

train_idx, temp_idx = next(
    split1.split(X, y, groups=groups)
)

# 2. Aufteilung: Rest in 15 % Validation und 15 % Test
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

val_idx = temp_idx[val_relative_idx]
test_idx = temp_idx[test_relative_idx]

# Datensätze erstellen
X_train, y_train = X.iloc[train_idx], y.iloc[train_idx]
X_val, y_val = X.iloc[val_idx], y.iloc[val_idx]
X_test, y_test = X.iloc[test_idx], y.iloc[test_idx]

# Überprüfen, dass keine Wanderung mehrfach vorkommt
train_hikes = set(groups.iloc[train_idx])
val_hikes = set(groups.iloc[val_idx])
test_hikes = set(groups.iloc[test_idx])

assert train_hikes.isdisjoint(val_hikes)
assert train_hikes.isdisjoint(test_hikes)
assert val_hikes.isdisjoint(test_hikes)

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

# 1. Linear Regression Modell erstellen
linear_model = Pipeline([
    ("scaler", StandardScaler()),
    ("model", LinearRegression())
])

# 2. Modell mit unseren Trainingsdaten trainieren
linear_model.fit(X_train, y_train)

# 3. Anstrengung für die Validierungsdaten vorhersagen
y_pred = linear_model.predict(X_val)

# 4. Vorhersagen auf unsere Skala von 1 bis 10 begrenzen
y_pred = np.clip(y_pred, 1, 10)

# 5. Modellqualität berechnen
mse = mean_squared_error(y_val, y_pred)
rmse = np.sqrt(mse)
mae = mean_absolute_error(y_val, y_pred)
r2 = r2_score(y_val, y_pred)

print("\n--- Linear Regression Results ---")
print(f"MSE:  {mse:.4f}")
print(f"RMSE: {rmse:.4f}")
print(f"MAE:  {mae:.4f}")
print(f"R²:   {r2:.4f}")



from sklearn.svm import SVR

# 1. Support Vector Regression Modell erstellen
svr_model = Pipeline([
    ("scaler", StandardScaler()),
    ("model", SVR(kernel="rbf", C=10, epsilon=0.2))
])

# 2. Modell trainieren
svr_model.fit(X_train, y_train)

# 3. Vorhersagen für die Validierungsdaten
y_pred_svr = svr_model.predict(X_val)

# 4. Vorhersagen auf 1–10 begrenzen
y_pred_svr = np.clip(y_pred_svr, 1, 10)

# 5. Modellqualität berechnen
mse_svr = mean_squared_error(y_val, y_pred_svr)
rmse_svr = np.sqrt(mse_svr)
mae_svr = mean_absolute_error(y_val, y_pred_svr)
r2_svr = r2_score(y_val, y_pred_svr)

print("\n--- Support Vector Regression Results ---")
print(f"MSE:  {mse_svr:.4f}")
print(f"RMSE: {rmse_svr:.4f}")
print(f"MAE:  {mae_svr:.4f}")
print(f"R²:   {r2_svr:.4f}")



from sklearn.ensemble import RandomForestRegressor

# 1. Random Forest Modell erstellen
rf_model = RandomForestRegressor(
    n_estimators=100,
    max_depth=12,
    min_samples_leaf=3,
    random_state=42,
    n_jobs=-1
)

# 2. Modell trainieren
rf_model.fit(X_train, y_train)

# 3. Vorhersagen für die Validierungsdaten erstellen
y_pred_rf = rf_model.predict(X_val)

# 4. Vorhersagen auf unsere Skala von 1–10 begrenzen
y_pred_rf = np.clip(y_pred_rf, 1, 10)

# 5. Modellqualität berechnen
mse_rf = mean_squared_error(y_val, y_pred_rf)
rmse_rf = np.sqrt(mse_rf)
mae_rf = mean_absolute_error(y_val, y_pred_rf)
r2_rf = r2_score(y_val, y_pred_rf)

print("\n--- Random Forest Results ---")
print(f"MSE:  {mse_rf:.4f}")
print(f"RMSE: {rmse_rf:.4f}")
print(f"MAE:  {mae_rf:.4f}")
print(f"R²:   {r2_rf:.4f}")



from xgboost import XGBRegressor

# 1. XGBoost-Modell erstellen
xgb_model = XGBRegressor(
    n_estimators=200,
    max_depth=4,
    learning_rate=0.05,
    subsample=0.8,
    colsample_bytree=0.9,
    objective="reg:squarederror",
    random_state=42,
    n_jobs=-1
)

# 2. Modell trainieren
xgb_model.fit(X_train, y_train)

# 3. Vorhersagen für die Validierungsdaten
y_pred_xgb = xgb_model.predict(X_val)

# 4. Vorhersagen auf unsere Skala von 1 bis 10 begrenzen
y_pred_xgb = np.clip(y_pred_xgb, 1, 10)

# 5. Modellqualität berechnen
mse_xgb = mean_squared_error(y_val, y_pred_xgb)
rmse_xgb = np.sqrt(mse_xgb)
mae_xgb = mean_absolute_error(y_val, y_pred_xgb)
r2_xgb = r2_score(y_val, y_pred_xgb)

print("\n--- XGBoost Results ---")
print(f"MSE:  {mse_xgb:.4f}")
print(f"RMSE: {rmse_xgb:.4f}")
print(f"MAE:  {mae_xgb:.4f}")
print(f"R²:   {r2_xgb:.4f}")



# Ergebnisse aller vier Modelle zusammenfassen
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

# Nach dem kleinsten Fehler sortieren
results = results.sort_values("MSE")

# Ergebnisse als CSV speichern
results.to_csv("model_comparison.csv", index=False)

print("\n--- Model Comparison ---")
print(results.to_string(index=False))
print("\nResults saved to model_comparison.csv")



# --- SVR Hyperparameter Tuning ---

from sklearn.svm import SVR

# Verschiedene Einstellungen testen
C_values = [0.1, 1, 10, 100]
epsilon_values = [0.1, 0.2, 0.5]

best_mse = float("inf")
best_params = None

print("\n--- SVR Hyperparameter Tuning ---")

for C in C_values:
    for epsilon in epsilon_values:

        model = Pipeline([
            ("scaler", StandardScaler()),
            ("model", SVR(kernel="rbf", C=C, epsilon=epsilon))
        ])

        # Trainieren
        model.fit(X_train, y_train)

        # Auf Validierungsdaten vorhersagen
        predictions = np.clip(model.predict(X_val), 1, 10)

        # MSE berechnen
        score = mean_squared_error(y_val, predictions)

        print(f"C={C}, epsilon={epsilon}: MSE={score:.4f}")

        if score < best_mse:
            best_mse = score
            best_params = (C, epsilon)

print("\nBest SVR Parameters:")
print("C:", best_params[0])
print("epsilon:", best_params[1])
print(f"Best Validation MSE: {best_mse:.4f}")


# --- Bestes SVR-Modell erstellen ---

best_svr_model = Pipeline([
    ("scaler", StandardScaler()),
    ("model", SVR(
        kernel="rbf",
        C=best_params[0],
        epsilon=best_params[1]
    ))
])

print("\nBestes SVR-Modell vorbereitet.")
print("C =", best_params[0])
print("epsilon =", best_params[1])


# --- Final Model Training & Testing ---

# 1. Trainings- und Validierungsdaten zusammenführen
X_train_final = pd.concat([X_train, X_val])
y_train_final = pd.concat([y_train, y_val])

# 2. Bestes SVR-Modell mit allen verfügbaren Trainingsdaten trainieren
best_svr_model.fit(X_train_final, y_train_final)

# 3. Vorhersagen für die bisher unbekannten Testdaten
y_test_pred = best_svr_model.predict(X_test)

# 4. Vorhersagen auf unsere Skala von 1 bis 10 begrenzen
y_test_pred = np.clip(y_test_pred, 1, 10)

# 5. Abschliessende Modellqualität berechnen
test_mse = mean_squared_error(y_test, y_test_pred)
test_rmse = np.sqrt(test_mse)
test_mae = mean_absolute_error(y_test, y_test_pred)
test_r2 = r2_score(y_test, y_test_pred)

print("\n--- FINAL TEST RESULTS (SVR) ---")
print(f"MSE:  {test_mse:.4f}")
print(f"RMSE: {test_rmse:.4f}")
print(f"MAE:  {test_mae:.4f}")
print(f"R²:   {test_r2:.4f}")



# --- FINAL TEST: LINEAR REGRESSION ---

# 1. Linear Regression mit Training + Validation neu trainieren
linear_model.fit(X_train_final, y_train_final)

# 2. Vorhersagen auf dem Testdatensatz
y_test_pred_linear = linear_model.predict(X_test)

# 3. Vorhersagen auf unsere Skala von 1 bis 10 begrenzen
y_test_pred_linear = np.clip(y_test_pred_linear, 1, 10)

# 4. Evaluationsmetriken berechnen
linear_test_mse = mean_squared_error(y_test, y_test_pred_linear)
linear_test_rmse = np.sqrt(linear_test_mse)
linear_test_mae = mean_absolute_error(y_test, y_test_pred_linear)
linear_test_r2 = r2_score(y_test, y_test_pred_linear)

print("\n--- FINAL TEST RESULTS (LINEAR REGRESSION) ---")
print(f"MSE:  {linear_test_mse:.4f}")
print(f"RMSE: {linear_test_rmse:.4f}")
print(f"MAE:  {linear_test_mae:.4f}")
print(f"R²:   {linear_test_r2:.4f}")



# --- Plausibilitätstest des SVR-Modells ---

# Eine Beispielwanderung aus unserem Datensatz
example = X_test.iloc[[0]].copy()

# Ursprüngliche Vorhersage
base_rating = best_svr_model.predict(example)[0]

# Test 1: Höhere Fitness
more_fitness = example.copy()
more_fitness["fitness_level"] = 5
less_fitness = example.copy()
less_fitness["fitness_level"] = 1

rating_fit_1 = best_svr_model.predict(less_fitness)[0]
rating_fit_5 = best_svr_model.predict(more_fitness)[0]

# Test 2: Mehr Wandererfahrung
less_experience = example.copy()
less_experience["experience_level"] = 1
more_experience = example.copy()
more_experience["experience_level"] = 5

rating_exp_1 = best_svr_model.predict(less_experience)[0]
rating_exp_5 = best_svr_model.predict(more_experience)[0]

# Test 3: Mehr Höhenmeter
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

joblib.dump(best_svr_model, "best_endurance_model.joblib")

print("\nSVR-Modell erfolgreich gespeichert!")
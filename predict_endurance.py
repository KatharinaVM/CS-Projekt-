import joblib
import pandas as pd

# Trainiertes Modell laden
model = joblib.load("best_endurance_model.joblib")


def predict_endurance(distance_km, duration_min, ascent_m, descent_m,
                      fitness_level, experience_level, age):

    # Die sieben Eingabewerte in der richtigen Reihenfolge
    data = pd.DataFrame([{
        "distance_km": distance_km,
        "duration_min": duration_min,
        "ascent_m": ascent_m,
        "descent_m": descent_m,
        "fitness_level": fitness_level,
        "experience_level": experience_level,
        "age": age
    }])

    # Persönliche Anstrengung vorhersagen
    prediction = model.predict(data)[0]

    # Bewertung auf 1–10 begrenzen und runden
    return round(max(1, min(10, float(prediction))), 1)


# Beispielvorhersage zum Testen
if __name__ == "__main__":
    rating = predict_endurance(
        distance_km=12,
        duration_min=240,
        ascent_m=650,
        descent_m=600,
        fitness_level=3,
        experience_level=3,
        age=25
    )

    print("Personal endurance difficulty:", rating, "/10")
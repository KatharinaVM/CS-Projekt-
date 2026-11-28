# The following code was developed with the assistance of OpenAI's ChatGPT.
# Loads the saved ML model and predicts personal endurance ratings for a hiking profile.


import joblib
import pandas as pd

# Load the previously trained model.
model = joblib.load("best_endurance_model.joblib")


def predict_endurance(distance_km, duration_min, ascent_m, descent_m,
                      fitness_level, experience_level, age):

    # Prepare the seven model inputs with their expected column names.
    data = pd.DataFrame([{
        "distance_km": distance_km,
        "duration_min": duration_min,
        "ascent_m": ascent_m,
        "descent_m": descent_m,
        "fitness_level": fitness_level,
        "experience_level": experience_level,
        "age": age
    }])

    # Predict the personal endurance rating.
    prediction = model.predict(data)[0]

    # Limit the rating to 1–10 and round to one decimal place.
    return round(max(1, min(10, float(prediction))), 1)


# Run an example prediction when this file is executed directly.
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
# The following code was developed with the assistance of OpenAI's ChatGPT.

# This script generates synthetic training data for our ML model.
# It combines real hiking data with simulated user profiles (fitness,
# hiking experience and age) to calculate personal endurance ratings from 1 to 10. 
# These ratings are simulated, not collected from real users.

# Import the libraries needed to read hiking data, perform calculations, generate random user profiles and save the results as a CSV file
import csv
import json
import math
import random
from pathlib import Path


SEED = 42 # Set a fixed random seed so the same synthetic data is generated every time
PROFILES_PER_HIKE = 10 # Generate 10 simulated user profiles for each eligible hike.
OUTPUT = "synthetic_endurance_data.csv" # Define the name of the CSV file containing our generated training data.
# Define the columns of our training dataset: hike ID, four hiking characteristics, three user characteristics, and the resulting personal endurance rating.
FIELDNAMES = [
    "hike_id", "distance_km", "duration_min", "ascent_m", "descent_m",
    "fitness_level", "experience_level", "age", "effort_rating",
]

# Selects suitable day hikes from our original hiking database.
# Only hikes with valid distance, duration, ascent and descent data are included. 
# Hikes longer than 30 km or 12 hours are excluded, so our ML model is trained on realistic single-day hikes.
def eligible_hikes(data):
    results = []
    for hike in data:
        try:
            distance = float(hike["distance_km"])
            duration = float(hike["duration_min"])
            ascent = float(hike["ascent_m"])
            descent = float(hike["descent_m"])
            hike_id = str(hike["id"])
        except (KeyError, TypeError, ValueError):
            continue
        if not all(map(math.isfinite, (distance, duration, ascent, descent))):
            continue
        if not (0 < distance <= 30 and 0 < duration <= 720):
            continue
        if ascent < 0 or descent < 0 or not hike_id:
            continue
        results.append((hike_id, distance, duration, ascent, descent))
    return results

# Calculates a simulated personal endurance rating from 1 to 10.
# The rating depends on four hiking characteristics (distance, duration,
# ascent and descent) and three user characteristics (fitness,
# hiking experience and age).
# The calculation is based on our own assumptions, not real user ratings.
def simulated_rating(distance, duration, ascent, descent, fitness, experience, age, rng):
    # Longer and steeper hikes receive higher scores. The weights are assumptions defined for our synthetic data.
    route_load = (
        1.10
        + 0.115 * distance
        + 0.0030 * duration
        + 0.0022 * ascent
        + 0.00045 * descent
    )
    # Higher fitness and more hiking experience reduce the perceived effort,especially on more demanding hikes. Age adds a small additional effect above 55 years.
    load_multiplier = 0.70 + 0.045 * route_load
    fitness_effect = -0.70 * (fitness - 3) * load_multiplier
    experience_effect = -0.30 * (experience - 3) * (0.85 + 0.02 * route_load)
    age_effect = 0.010 * max(0, age - 55)  
    # Adds a small random variation to simulate individual differences between users with similar characteristics.
    # Combines all calculated effects into one personal endurance rating.
    # The final rating is limited to a scale of 1 to 10 and rounded to one decimal place.
    individual_variation = rng.gauss(0, 0.38)
    value = route_load + fitness_effect + experience_effect + age_effect + individual_variation
    return round(min(10.0, max(1.0, value)), 1)

# Generates the synthetic training dataset by creating 10 different user profiles for each eligible hike.
# A fixed random seed ensures reproducible results, while all generated records are collected in a list for later export to a CSV file.
def build_records(hikes, profiles_per_hike=PROFILES_PER_HIKE, seed=SEED):
    rng = random.Random(seed)
    records = []
    for hike_id, distance, duration, ascent, descent in hikes:
        # Creates a balanced mix of fitness and experience levels from 1 to 5.
        # Each level appears twice when generating 10 profiles per hike.
        # The lists are shuffled independently to create different combinations of fitness and hiking experience for our synthetic training data.
        fitness_levels = [1, 2, 3, 4, 5] * math.ceil(profiles_per_hike / 5)
        experience_levels = [1, 2, 3, 4, 5] * math.ceil(profiles_per_hike / 5)
        rng.shuffle(fitness_levels)
        rng.shuffle(experience_levels)
        # Creates different user profiles with fitness, experience and age.
        # Calculates a personal endurance rating for each profile.
        for i in range(profiles_per_hike):
            fitness = fitness_levels[i]
            experience = experience_levels[i]
            age = rng.randint(18, 80)
            rating = simulated_rating(
                distance, duration, ascent, descent, fitness, experience, age, rng
            )
            # Stores each user profile, its hike characteristics and the calculated endurance rating as one training data record.
            records.append({
                "hike_id": hike_id,
                "distance_km": distance,
                "duration_min": duration,
                "ascent_m": ascent,
                "descent_m": descent,
                "fitness_level": fitness,
                "experience_level": experience,
                "age": age,
                "effort_rating": rating,
            })
    return records


# Runs the data generation process and saves the results to a CSV file.
def main():

    # Load the original hiking data from our JSON file.
    with open("hikes_data.json", encoding="utf-8") as f:
        data = json.load(f)

    # Check that the file contains a list of hikes.
    if not isinstance(data, list):
        raise ValueError("Expected a JSON list of hiking objects")

    # Select hikes with valid data that are suitable for one-day trips.
    hikes = eligible_hikes(data)

    if not hikes:
        raise ValueError("No eligible hikes found; check the input fields")

    # Generate synthetic user profiles and personal endurance ratings.
    records = build_records(hikes, PROFILES_PER_HIKE, SEED)

    # Save the generated training data as a CSV file.
    with open(OUTPUT, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDNAMES)
        writer.writeheader()
        writer.writerows(records)

    # Display a summary of the generated training data.
    print(f"Source hikes: {len(data)}")
    print(f"Eligible day hikes: {len(hikes)}")
    print(f"Simulated profiles per hike: {PROFILES_PER_HIKE}")
    print(f"Total rows: {len(records)}")
    print(f"Saved: {Path(OUTPUT).resolve()}")
    print("Note: Ratings are synthetic assumptions, not measured human effort.")


if __name__ == "__main__":
    main()

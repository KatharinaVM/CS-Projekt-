"""Generate synthetic PERSONAL effort labels from the seven agreed features.

No existing difficulty classifications or legacy generated ratings are used.
This is an explicitly hypothetical model of effort, NOT empirical user data.

Run:
    python generate_synthetic_data.py --input hikes_data.json

The output contains 10 simulated user profiles per eligible hiking route.
Only standard-library modules are required.
"""

import argparse
import csv
import json
import math
import random
from pathlib import Path

SEED = 42
PROFILES_PER_HIKE = 10
OUTPUT = "synthetic_endurance_data.csv"
FIELDNAMES = [
    "hike_id", "distance_km", "duration_min", "ascent_m", "descent_m",
    "fitness_level", "experience_level", "age", "effort_rating",
]


def eligible_hikes(data):
    """Keep plausible single-day routes, as a documented project scope decision."""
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


def simulated_rating(distance, duration, ascent, descent, fitness, experience, age, rng):
    """Hypothetical latent effort, with interactions + measurement variability.

    Main effects: distance, time, uphill/downhill load.
    Fitness/experience reduce perceived demand, especially on tough routes.
    Age has a SMALL conditional effect after 55; it is not a fitness substitute.
    Keep noise to reflect individual variability not captured by seven features.
    Coefficients are illustrative assumptions, NOT estimated from users.
    """
    route_load = (
        1.10
        + 0.115 * distance
        + 0.0030 * duration
        + 0.0022 * ascent
        + 0.00045 * descent
    )
    load_multiplier = 0.70 + 0.045 * route_load
    fitness_effect = -0.70 * (fitness - 3) * load_multiplier
    experience_effect = -0.30 * (experience - 3) * (0.85 + 0.02 * route_load)
    age_effect = 0.010 * max(0, age - 55)  # deliberately modest
    individual_variation = rng.gauss(0, 0.38)
    value = route_load + fitness_effect + experience_effect + age_effect + individual_variation
    return round(min(10.0, max(1.0, value)), 1)


def build_records(hikes, profiles_per_hike=PROFILES_PER_HIKE, seed=SEED):
    rng = random.Random(seed)
    records = []
    for hike_id, distance, duration, ascent, descent in hikes:
        # Cycle across all five fitness and experience levels, with shuffled
        # permutations for every hike. This encourages profile diversity.
        fitness_levels = [1, 2, 3, 4, 5] * math.ceil(profiles_per_hike / 5)
        experience_levels = [1, 2, 3, 4, 5] * math.ceil(profiles_per_hike / 5)
        rng.shuffle(fitness_levels)
        rng.shuffle(experience_levels)
        for i in range(profiles_per_hike):
            fitness = fitness_levels[i]
            experience = experience_levels[i]
            age = rng.randint(18, 80)
            rating = simulated_rating(
                distance, duration, ascent, descent, fitness, experience, age, rng
            )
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


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", default="hikes_data.json", help="Path to original hikes JSON array")
    parser.add_argument("--output", default=OUTPUT, help="Path to output CSV")
    parser.add_argument("--profiles", type=int, default=PROFILES_PER_HIKE)
    parser.add_argument("--seed", type=int, default=SEED)
    args = parser.parse_args()
    if args.profiles < 1:
        parser.error("--profiles must be at least 1")
    with open(args.input, encoding="utf-8") as f:
        data = json.load(f)
    if not isinstance(data, list):
        raise ValueError("Expected a JSON list of hiking objects")
    hikes = eligible_hikes(data)
    if not hikes:
        raise ValueError("No eligible hikes found; check the input fields")
    records = build_records(hikes, args.profiles, args.seed)
    with open(args.output, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDNAMES)
        writer.writeheader()
        writer.writerows(records)
    print(f"Source hikes: {len(data)}")
    print(f"Eligible day hikes: {len(hikes)}")
    print(f"Simulated profiles per hike: {args.profiles}")
    print(f"Total rows: {len(records)}")
    print(f"Saved: {Path(args.output).resolve()}")
    print("Note: Ratings are synthetic assumptions, not measured human effort.")


if __name__ == "__main__":
    main()

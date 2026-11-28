# The following code was developed with the assistance of OpenAI's ChatGPT.

# Checks the quality and consistency of our synthetic Machine Learning training data.
# Ensures the dataset contains valid values and plausible ratings.

import argparse
import csv
import math
import statistics
from collections import Counter, defaultdict

# Defines the required columns of our synthetic training dataset to check that the CSV file has the correct structure.
EXPECTED_COLUMNS = {
    "hike_id", "distance_km", "duration_min", "ascent_m", "descent_m",
    "fitness_level", "experience_level", "age", "effort_rating",
}

# Reads the synthetic training dataset and checks that all required columns and data records are present.
def audit(path):
    with open(path, newline="", encoding="utf-8") as file:
        reader = csv.DictReader(file)
        columns = set(reader.fieldnames or [])
        if columns != EXPECTED_COLUMNS:
            raise ValueError(f"Unexpected columns. Missing: {EXPECTED_COLUMNS-columns}; extra: {columns-EXPECTED_COLUMNS}")
        rows = list(reader)
    if not rows:
        raise ValueError("Empty dataset")
    
    # Prepares the data for statistical analysis and checks that all user characteristics, hiking values and ratings are numeric.
    by_hike = defaultdict(list)
    ratings = []
    bins = Counter()
    for index, row in enumerate(rows, 2):
        try:
            fitness, experience, age = (int(row[k]) for k in ("fitness_level", "experience_level", "age"))
            rating = float(row["effort_rating"])
            physical = [float(row[k]) for k in ("distance_km", "duration_min", "ascent_m", "descent_m")]
        except (ValueError, TypeError) as error:
            raise ValueError(f"Invalid numeric value at CSV line {index}") from error
        # Checks that user characteristics and ratings are within valid ranges, hiking values are finite, and each hike has an ID.
        if not (1 <= fitness <= 5 and 1 <= experience <= 5 and 18 <= age <= 80):
            raise ValueError(f"User feature out of range at line {index}")
        if not (1 <= rating <= 10 and all(map(math.isfinite, physical))):
            raise ValueError(f"Invalid feature/rating at line {index}")
        if not row["hike_id"]:
            raise ValueError(f"Missing hike ID at line {index}")
        # Collects ratings to analyze their overall distribution and differences between users for the same hike.
        by_hike[row["hike_id"]].append(rating)
        ratings.append(rating)
        bins[max(1, min(10, math.floor(rating + 0.5)))] += 1
    
    # Calculates statistics to examine the distribution of endurance ratings and how much ratings vary between users for the same hike.
    
    spans = [max(vals) - min(vals) for vals in by_hike.values()]
    print(f"Rows: {len(rows):,}; unique hikes: {len(by_hike):,}")
    print(f"Ratings: mean={statistics.mean(ratings):.2f}, median={statistics.median(ratings):.2f}, min={min(ratings):.1f}, max={max(ratings):.1f}")
    print("Rounded rating distribution (nearest integer):")
    for rating in range(1, 11):
        count = bins[rating]
        print(f"  {rating:>2}: {count:>5}  ({100*count/len(rows):5.1f}%)")
    print(f"Per-hike rating span: median={statistics.median(spans):.1f}; >=3 points={sum(x>=3 for x in spans)}/{len(spans)}")
    
    # Prepares 100 example hikes to check whether our rating formula behaves as expected when fitness or ascent changes.
    
    print("\nAutomated consistency checks using paired model assumptions:")
    from generate_synthetic_data import simulated_rating
    import random
    examples = list(by_hike)[:100]
    sample_by_id = {row["hike_id"]: row for row in rows if row["hike_id"] in examples}
    fitness_violations = 0
    ascent_violations = 0

    # Compares ratings for the same hike with different fitness levels and ascent values to check if the results follow our assumptions.
    # Uses the same random variation for a fair comparison
    for hike_id in examples:
        row = sample_by_id[hike_id]
        distance, duration, ascent, descent = [float(row[k]) for k in ("distance_km", "duration_min", "ascent_m", "descent_m")]
        age = 40
        # Same noise seed in each pair: isolates the one changed feature.
        base = simulated_rating(distance, duration, ascent, descent, 2, 3, age, random.Random(99))
        fitter = simulated_rating(distance, duration, ascent, descent, 4, 3, age, random.Random(99))
        steeper = simulated_rating(distance, duration, ascent + 400, descent, 2, 3, age, random.Random(99))
        fitness_violations += fitter > base
        ascent_violations += steeper < base

    # Displays how many tests violated our assumptions.
    print(f"  More fitness increases predicted effort: {fitness_violations}/{len(examples)} pairs")
    print(f"  +400 m ascent decreases predicted effort: {ascent_violations}/{len(examples)} pairs")
    print("Reminder: these are generator checks, NOT accuracy on real users.")

# Starts the validation of our synthetic training dataset.
def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", default="synthetic_endurance_data.csv")
    args = parser.parse_args()
    audit(args.input)


if __name__ == "__main__":
    main()

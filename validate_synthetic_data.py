"""Audit the seven-feature synthetic dataset, without any difficulty labels.

Run:
    python validate_synthetic_data.py --input synthetic_endurance_data.csv

All checks use the standard library; this is a data audit, not ML evaluation.
"""

import argparse
import csv
import math
import statistics
from collections import Counter, defaultdict

EXPECTED_COLUMNS = {
    "hike_id", "distance_km", "duration_min", "ascent_m", "descent_m",
    "fitness_level", "experience_level", "age", "effort_rating",
}


def audit(path):
    with open(path, newline="", encoding="utf-8") as file:
        reader = csv.DictReader(file)
        columns = set(reader.fieldnames or [])
        if columns != EXPECTED_COLUMNS:
            raise ValueError(f"Unexpected columns. Missing: {EXPECTED_COLUMNS-columns}; extra: {columns-EXPECTED_COLUMNS}")
        rows = list(reader)
    if not rows:
        raise ValueError("Empty dataset")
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
        if not (1 <= fitness <= 5 and 1 <= experience <= 5 and 18 <= age <= 80):
            raise ValueError(f"User feature out of range at line {index}")
        if not (1 <= rating <= 10 and all(map(math.isfinite, physical))):
            raise ValueError(f"Invalid feature/rating at line {index}")
        if not row["hike_id"]:
            raise ValueError(f"Missing hike ID at line {index}")
        by_hike[row["hike_id"]].append(rating)
        ratings.append(rating)
        bins[max(1, min(10, math.floor(rating + 0.5)))] += 1
    spans = [max(vals) - min(vals) for vals in by_hike.values()]
    print(f"Rows: {len(rows):,}; unique hikes: {len(by_hike):,}")
    print(f"Ratings: mean={statistics.mean(ratings):.2f}, median={statistics.median(ratings):.2f}, min={min(ratings):.1f}, max={max(ratings):.1f}")
    print("Rounded rating distribution (nearest integer):")
    for rating in range(1, 11):
        count = bins[rating]
        print(f"  {rating:>2}: {count:>5}  ({100*count/len(rows):5.1f}%)")
    print(f"Per-hike rating span: median={statistics.median(spans):.1f}; >=3 points={sum(x>=3 for x in spans)}/{len(spans)}")
    print("\nAutomated consistency checks using paired model assumptions:")
    from generate_synthetic_data import simulated_rating
    import random
    examples = list(by_hike)[:100]
    sample_by_id = {row["hike_id"]: row for row in rows if row["hike_id"] in examples}
    fitness_violations = 0
    ascent_violations = 0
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
    print(f"  More fitness increases predicted effort: {fitness_violations}/{len(examples)} pairs")
    print(f"  +400 m ascent decreases predicted effort: {ascent_violations}/{len(examples)} pairs")
    print("Reminder: these are generator checks, NOT accuracy on real users.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", default="synthetic_endurance_data.csv")
    args = parser.parse_args()
    audit(args.input)


if __name__ == "__main__":
    main()

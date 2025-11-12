#!/usr/bin/env python3
"""
Extract and wrangle FoodData Central data into a simplified CSV format.
"""

import csv
from collections import defaultdict
from pathlib import Path

# Nutrient IDs from FoodData Central
NUTRIENT_IDS = {
    "calories": 1008,  # Energy (KCAL)
    "protein": 1003,  # Protein (G)
    "fat": 1004,  # Total lipid (fat) (G)
    "carbs": 1005,  # Carbohydrate, by difference (G)
}

DATA_DIR = Path(__file__).parent.parent / "data" / "FoodData_Central_csv_2025-04-24"
OUTPUT_FILE = Path(__file__).parent.parent / "data" / "fda_foods.csv"


def load_foods():
    """Load food descriptions from food.csv"""
    foods = {}
    food_file = DATA_DIR / "food.csv"

    if not food_file.exists():
        raise FileNotFoundError(f"Food file not found: {food_file}")

    with food_file.open(newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            try:
                fdc_id = int(row["fdc_id"])
                description = row["description"].strip()
                if description:
                    foods[fdc_id] = description
            except (ValueError, KeyError):
                continue

    return foods


def load_nutrients():
    """Load nutrient values from food_nutrient.csv"""
    nutrients = defaultdict(lambda: {})
    nutrient_file = DATA_DIR / "food_nutrient.csv"

    if not nutrient_file.exists():
        raise FileNotFoundError(f"Nutrient file not found: {nutrient_file}")

    with nutrient_file.open(newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            try:
                fdc_id = int(row["fdc_id"])
                nutrient_id = int(row["nutrient_id"])
                amount = float(row["amount"])

                # Map nutrient IDs to our keys
                if nutrient_id == NUTRIENT_IDS["calories"]:
                    nutrients[fdc_id]["calories"] = amount
                elif nutrient_id == NUTRIENT_IDS["protein"]:
                    nutrients[fdc_id]["protein"] = amount
                elif nutrient_id == NUTRIENT_IDS["fat"]:
                    nutrients[fdc_id]["fat"] = amount
                elif nutrient_id == NUTRIENT_IDS["carbs"]:
                    nutrients[fdc_id]["carbs"] = amount
            except (ValueError, KeyError):
                continue

    return nutrients


def load_measure_units():
    """Load measure unit names"""
    units = {}
    unit_file = DATA_DIR / "measure_unit.csv"

    if not unit_file.exists():
        return units

    with unit_file.open(newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            try:
                unit_id = int(row["id"])
                unit_name = row["name"].strip()
                units[unit_id] = unit_name
            except (ValueError, KeyError):
                continue

    return units


def load_portions():
    """Load food portions/serving sizes with gram weights"""
    portions = defaultdict(list)
    portion_file = DATA_DIR / "food_portion.csv"

    if not portion_file.exists():
        return portions

    units = load_measure_units()

    with portion_file.open(newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            try:
                fdc_id = int(row["fdc_id"])
                amount = float(row["amount"])
                measure_unit_id = int(row["measure_unit_id"])
                portion_desc = row["portion_description"].strip()
                modifier = row["modifier"].strip()
                gram_weight = (
                    float(row["gram_weight"]) if row.get("gram_weight") else None
                )

                # Build serving description
                serving_parts = []
                if amount > 0:
                    serving_parts.append(
                        str(amount) if amount != int(amount) else str(int(amount))
                    )

                if measure_unit_id in units and measure_unit_id != 9999:
                    serving_parts.append(units[measure_unit_id])
                elif portion_desc:
                    serving_parts.append(portion_desc)

                if modifier and modifier not in serving_parts:
                    serving_parts.append(modifier)

                serving = " ".join(serving_parts) if serving_parts else "1 serving"

                portions[fdc_id].append(
                    {"serving": serving, "gram_weight": gram_weight}
                )
            except (ValueError, KeyError):
                continue

    return portions


def format_serving(portions_list):
    """Get the first serving size with gram weight"""
    if not portions_list:
        return "100g", None

    # Return the first serving
    first = portions_list[0]
    return first["serving"], first.get("gram_weight")


def main():
    print("Loading FoodData Central data...")

    # Load all data
    foods = load_foods()
    print(f"Loaded {len(foods)} foods")

    nutrients = load_nutrients()
    print(f"Loaded nutrients for {len(nutrients)} foods")

    portions = load_portions()
    print(f"Loaded portions for {len(portions)} foods")

    # Combine data
    records = []
    for fdc_id, description in foods.items():
        # Skip if missing required nutrients
        food_nutrients = nutrients.get(fdc_id, {})
        if not all(
            key in food_nutrients for key in ["calories", "protein", "fat", "carbs"]
        ):
            continue

        # Skip if any nutrient value is negative (likely malformed)
        if any(v < 0 for v in food_nutrients.values()):
            continue

        # Get serving size and gram weight
        serving, gram_weight = format_serving(portions.get(fdc_id, []))

        # Nutrients in FoodData Central are per 100g
        # Scale by gram_weight/100 if we have a serving size with weight
        if gram_weight and gram_weight > 0:
            scale_factor = gram_weight / 100.0
            scaled_nutrients = {
                "calories": round(food_nutrients["calories"] * scale_factor, 1),
                "protein": round(food_nutrients["protein"] * scale_factor, 1),
                "fat": round(food_nutrients["fat"] * scale_factor, 1),
                "carbs": round(food_nutrients["carbs"] * scale_factor, 1),
            }
        else:
            # No serving size info, use per 100g values
            scaled_nutrients = {
                "calories": round(food_nutrients["calories"], 1),
                "protein": round(food_nutrients["protein"], 1),
                "fat": round(food_nutrients["fat"], 1),
                "carbs": round(food_nutrients["carbs"], 1),
            }
            # Update serving to indicate it's per 100g
            if serving == "100g":
                pass  # Already correct
            else:
                serving = "100g"

        records.append(
            {
                "item": description,
                "serving": serving,
                "calories": scaled_nutrients["calories"],
                "protein": scaled_nutrients["protein"],
                "fat": scaled_nutrients["fat"],
                "carbs": scaled_nutrients["carbs"],
            }
        )

    print(f"Created {len(records)} valid records")

    # Write to CSV
    output_file = OUTPUT_FILE
    output_file.parent.mkdir(parents=True, exist_ok=True)

    with output_file.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(
            f, fieldnames=["item", "serving", "calories", "protein", "fat", "carbs"]
        )
        writer.writeheader()
        writer.writerows(records)

    print(f"Wrote {len(records)} records to {output_file}")


if __name__ == "__main__":
    main()

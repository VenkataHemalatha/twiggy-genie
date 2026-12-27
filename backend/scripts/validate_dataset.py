"""Validate and normalize the official Twiggy Genie dataset."""

import argparse
import csv
import json
import re
from collections import Counter
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_DATA_DIR = PROJECT_ROOT / "data" / "raw"

CITIES = frozenset(
    {
        "Bengaluru",
        "Mumbai",
        "Delhi",
        "Hyderabad",
        "Chennai",
        "Pune",
    }
)

DIETS = frozenset(
    {
        "veg",
        "jain",
        "eggetarian",
        "nonveg",
    }
)

VEG_TYPES = frozenset(
    {
        "veg",
        "egg",
        "nonveg",
    }
)

ALLERGENS = {
    "dairy": "Dairy",
    "gluten": "Gluten",
    "soy": "Soy",
    "peanut": "Peanut",
    "tree_nut": "Tree Nut",
    "egg": "Egg",
    "shellfish": "Shellfish",
}

ALLERGEN_ALIASES = {
    "tree nut": "tree_nut",
    "tree nuts": "tree_nut",
    "tree_nuts": "tree_nut",
    "tree-nut": "tree_nut",
    "tree-nuts": "tree_nut",
    "treenut": "tree_nut",
    "treenuts": "tree_nut",
    "peanuts": "peanut",
    "eggs": "egg",
}

RESTAURANT_FIELDS = {
    "id",
    "name",
    "city",
    "cuisine",
    "description",
    "lat",
    "lng",
    "rating",
    "open_hours",
    "is_open",
    "price_band",
}

DISH_FIELDS = {
    "id",
    "restaurant_id",
    "name",
    "veg_type",
    "jain_friendly",
    "spice_level",
    "allergens",
    "price",
    "prep_minutes",
    "rating",
}


class DatasetValidationError(ValueError):
    """Raised when dataset content violates its expected contract."""


@dataclass
class Dataset:
    restaurants: list[dict]
    dishes: list[dict]
    intents: list[dict]


def require(condition: bool, message: str) -> None:
    if not condition:
        raise DatasetValidationError(message)


def read_json(path: Path) -> list:
    with path.open(encoding="utf-8-sig") as stream:
        records = json.load(
            stream,
            parse_float=Decimal,
        )

    require(
        isinstance(records, list),
        f"{path.name} must contain a JSON array.",
    )

    return records


def validate_fields(
    record: dict,
    expected: set,
    context: str,
) -> None:
    require(
        isinstance(record, dict),
        f"{context}: expected an object.",
    )

    require(
        set(record) == expected,
        f"{context}: invalid fields. "
        f"Missing={expected - set(record)}, "
        f"Unexpected={set(record) - expected}",
    )


def normalize_text(
    value,
    field: str,
    max_length: int | None = None,
) -> str:
    require(
        isinstance(value, str) and bool(value.strip()),
        f"{field}: expected nonempty text.",
    )

    value = value.strip()

    if max_length is not None:
        require(
            len(value) <= max_length,
            f"{field}: exceeds maximum length.",
        )

    return value


def normalize_decimal(
    value,
    field: str,
    minimum: Decimal,
    maximum: Decimal,
    scale: int,
) -> Decimal:
    require(
        not isinstance(value, bool),
        f"{field}: boolean is not numeric.",
    )

    try:
        number = Decimal(str(value))
    except (InvalidOperation, ValueError, TypeError) as error:
        raise DatasetValidationError(f"{field}: invalid decimal.") from error

    require(
        number.is_finite(),
        f"{field}: number must be finite.",
    )

    require(
        minimum <= number <= maximum,
        f"{field}: outside permitted range.",
    )

    quantum = Decimal(1).scaleb(-scale)

    return number.quantize(quantum)


def normalize_integer(
    value,
    field: str,
    minimum: int,
    maximum: int,
) -> int:
    require(
        type(value) is int,
        f"{field}: expected an integer.",
    )

    require(
        minimum <= value <= maximum,
        f"{field}: outside permitted range.",
    )

    return value


def normalize_boolean(value, field: str) -> bool:
    require(
        type(value) is bool,
        f"{field}: expected a boolean.",
    )

    return value


def normalize_allergen(value: str) -> str:
    code = normalize_text(value, "allergen").lower()

    code = ALLERGEN_ALIASES.get(code, code)

    require(
        code in ALLERGENS,
        f"Unknown allergen: {code}",
    )

    return code


def normalize_allergens(values: list) -> list[str]:
    require(
        isinstance(values, list),
        "Allergens must be a list.",
    )

    normalized = [normalize_allergen(value) for value in values]

    require(
        len(normalized) == len(set(normalized)),
        "Duplicate allergen association.",
    )

    return sorted(normalized)


def normalize_restaurant(record: dict) -> dict:
    validate_fields(
        record,
        RESTAURANT_FIELDS,
        "Restaurant",
    )

    restaurant_id = normalize_text(record["id"], "id")

    require(
        re.fullmatch(r"R[0-9]{3}", restaurant_id) is not None,
        f"Invalid restaurant ID: {restaurant_id}",
    )

    city = normalize_text(record["city"], "city", 50)

    require(city in CITIES, f"Unsupported city: {city}")

    hours = normalize_text(
        record["open_hours"],
        "open_hours",
        20,
    )

    require(
        re.fullmatch(
            r"(?:[01]\d|2[0-3]):[0-5]\d-"
            r"(?:[01]\d|2[0-3]):[0-5]\d",
            hours,
        )
        is not None,
        f"{restaurant_id}: invalid opening hours.",
    )

    require(
        isinstance(record["description"], str),
        f"{restaurant_id}: invalid description.",
    )

    return {
        "id": restaurant_id,
        "name": normalize_text(record["name"], "name", 150),
        "city": city,
        "cuisine": normalize_text(record["cuisine"], "cuisine", 50),
        # Preserve untrusted source data without interpreting it.
        "description": record["description"],
        "latitude": normalize_decimal(
            record["lat"],
            "latitude",
            Decimal(-90),
            Decimal(90),
            6,
        ),
        "longitude": normalize_decimal(
            record["lng"],
            "longitude",
            Decimal(-180),
            Decimal(180),
            6,
        ),
        "rating": normalize_decimal(
            record["rating"],
            "rating",
            Decimal(0),
            Decimal(5),
            1,
        ),
        "open_hours": hours,
        "is_open": normalize_boolean(record["is_open"], "is_open"),
        "price_band": normalize_integer(record["price_band"], "price_band", 1, 4),
    }


def normalize_dish(record: dict) -> dict:
    validate_fields(record, DISH_FIELDS, "Dish")

    dish_id = normalize_text(record["id"], "id")

    require(
        re.fullmatch(r"D[0-9]{4}", dish_id) is not None,
        f"Invalid dish ID: {dish_id}",
    )

    restaurant_id = normalize_text(
        record["restaurant_id"],
        "restaurant_id",
    )

    require(
        re.fullmatch(r"R[0-9]{3}", restaurant_id) is not None,
        f"{dish_id}: invalid restaurant ID.",
    )

    veg_type = normalize_text(record["veg_type"], "veg_type")

    require(
        veg_type in VEG_TYPES,
        f"{dish_id}: invalid vegetarian classification.",
    )

    jain_friendly = normalize_boolean(
        record["jain_friendly"],
        "jain_friendly",
    )

    require(
        not jain_friendly or veg_type == "veg",
        f"{dish_id}: Jain dish must be vegetarian.",
    )

    return {
        "id": dish_id,
        "restaurant_id": restaurant_id,
        "name": normalize_text(record["name"], "name", 200),
        "veg_type": veg_type,
        "jain_friendly": jain_friendly,
        "spice_level": normalize_integer(record["spice_level"], "spice_level", 0, 5),
        "allergens": normalize_allergens(record["allergens"]),
        "price": normalize_decimal(
            record["price"],
            "price",
            Decimal("0.01"),
            Decimal("99999999.99"),
            2,
        ),
        "prep_minutes": normalize_integer(
            record["prep_minutes"],
            "prep_minutes",
            1,
            32767,
        ),
        "rating": normalize_decimal(
            record["rating"],
            "rating",
            Decimal(0),
            Decimal(5),
            1,
        ),
    }


def validate_intents(records: list) -> list[dict]:
    seen = set()

    for record in records:
        validate_fields(
            record,
            {"id", "profile", "text", "expect"},
            "Intent",
        )

        intent_id = record["id"]

        require(
            isinstance(intent_id, (str, int)) and not isinstance(intent_id, bool),
            "Invalid intent ID.",
        )

        require(
            intent_id not in seen,
            f"Duplicate intent: {intent_id}",
        )

        seen.add(intent_id)

        profile = record["profile"]

        require(
            isinstance(profile, dict),
            f"{intent_id}: invalid profile.",
        )

        require(
            profile.get("diet") in DIETS,
            f"{intent_id}: invalid diet.",
        )

        require(
            profile.get("city") in CITIES,
            f"{intent_id}: invalid city.",
        )

        normalize_allergens(profile.get("allergens"))

        if "budget" in profile:
            normalize_decimal(
                profile["budget"],
                "budget",
                Decimal("0.01"),
                Decimal("99999999.99"),
                2,
            )

        normalize_text(record["text"], "intent text")

        require(
            isinstance(record["expect"], dict) and bool(record["expect"]),
            f"{intent_id}: invalid expectations.",
        )

    return records


def parse_csv_boolean(value: str) -> bool:
    normalized = value.strip().lower()

    require(
        normalized in {"true", "false", "1", "0"},
        f"Invalid CSV boolean: {value}",
    )

    return normalized in {"true", "1"}


def load_csv_restaurants(path: Path) -> list[dict]:
    result = []

    with path.open(encoding="utf-8-sig", newline="") as stream:
        for record in csv.DictReader(stream):
            record["is_open"] = parse_csv_boolean(record["is_open"])

            record["price_band"] = int(record["price_band"])

            result.append(normalize_restaurant(record))

    return result


def load_csv_dishes(path: Path) -> list[dict]:
    result = []

    with path.open(encoding="utf-8-sig", newline="") as stream:
        for record in csv.DictReader(stream):
            record["jain_friendly"] = parse_csv_boolean(record["jain_friendly"])

            record["spice_level"] = int(record["spice_level"])

            record["prep_minutes"] = int(record["prep_minutes"])

            record["allergens"] = [
                value.strip()
                for value in record["allergens"].split(";")
                if value.strip()
            ]

            result.append(normalize_dish(record))

    return result


def index_records(records: list[dict]) -> dict:
    indexed = {}

    for record in records:
        identifier = record["id"]

        require(
            identifier not in indexed,
            f"Duplicate identifier: {identifier}",
        )

        indexed[identifier] = record

    return indexed


def load_dataset(
    directory: Path = DEFAULT_DATA_DIR,
) -> Dataset:
    restaurants = [
        normalize_restaurant(record)
        for record in read_json(directory / "restaurants.json")
    ]

    dishes = [normalize_dish(record) for record in read_json(directory / "dishes.json")]

    intents = validate_intents(read_json(directory / "intents.json"))

    restaurant_index = index_records(restaurants)
    dish_index = index_records(dishes)

    require(
        set(restaurant_index) == {f"R{i:03d}" for i in range(1, 121)},
        "Unexpected restaurant ID inventory.",
    )

    require(
        set(dish_index) == {f"D{i:04d}" for i in range(1, 3001)},
        "Unexpected dish ID inventory.",
    )

    require(
        len(intents) == 40,
        "Expected 40 evaluation intents.",
    )

    city_counts = Counter(record["city"] for record in restaurants)

    require(
        city_counts == {city: 20 for city in CITIES},
        "Expected 20 restaurants per city.",
    )

    restaurant_counts = Counter(record["restaurant_id"] for record in dishes)

    require(
        restaurant_counts == {identifier: 25 for identifier in restaurant_index},
        "Invalid restaurant-to-dish associations.",
    )

    csv_restaurants = index_records(load_csv_restaurants(directory / "restaurants.csv"))

    csv_dishes = index_records(load_csv_dishes(directory / "dishes.csv"))

    require(
        restaurant_index == csv_restaurants,
        "Restaurant JSON and CSV data disagree.",
    )

    require(
        dish_index == csv_dishes,
        "Dish JSON and CSV data disagree.",
    )

    return Dataset(
        restaurants=restaurants,
        dishes=dishes,
        intents=intents,
    )


def dataset_summary(dataset: Dataset) -> dict:
    return {
        "restaurants": len(dataset.restaurants),
        "dishes": len(dataset.dishes),
        "intents": len(dataset.intents),
        "cities": dict(Counter(record["city"] for record in dataset.restaurants)),
        "open_restaurants": sum(record["is_open"] for record in dataset.restaurants),
        "closed_restaurants": sum(
            not record["is_open"] for record in dataset.restaurants
        ),
        "veg_types": dict(Counter(record["veg_type"] for record in dataset.dishes)),
        "jain_friendly": sum(record["jain_friendly"] for record in dataset.dishes),
        "allergen_associations": sum(
            len(record["allergens"]) for record in dataset.dishes
        ),
        "allergen_counts": dict(
            Counter(
                allergen
                for record in dataset.dishes
                for allergen in record["allergens"]
            )
        ),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Validate the official dataset.")

    parser.add_argument(
        "--data-dir",
        type=Path,
        default=DEFAULT_DATA_DIR,
    )

    arguments = parser.parse_args()

    dataset = load_dataset(arguments.data_dir)

    print(
        json.dumps(
            dataset_summary(dataset),
            indent=2,
        )
    )

    print("DATASET VALIDATION PASSED")


if __name__ == "__main__":
    main()

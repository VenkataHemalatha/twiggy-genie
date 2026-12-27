"""Transactionally seed the Twiggy Genie commerce catalogue."""

import argparse
import json
from pathlib import Path

from sqlalchemy import delete, func, select, text
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

import app.models  # noqa: F401
from app.core.database import Base, SessionLocal
from scripts.validate_dataset import (
    ALLERGENS,
    DEFAULT_DATA_DIR,
    Dataset,
    dataset_summary,
    load_dataset,
)

ALLERGEN_TABLE = Base.metadata.tables["allergens"]
RESTAURANT_TABLE = Base.metadata.tables["restaurants"]
DISH_TABLE = Base.metadata.tables["dishes"]
DISH_ALLERGEN_TABLE = Base.metadata.tables["dish_allergens"]

EXPECTED_REVISION = "1cc5c136087d"
BATCH_SIZE = 500


def batches(records: list, size: int = BATCH_SIZE):
    for start in range(0, len(records), size):
        yield records[start : start + size]


def upsert_records(
    session: Session,
    table,
    records: list[dict],
    conflict_columns: list[str],
    update_columns: list[str],
) -> None:
    for batch in batches(records):
        statement = insert(table).values(batch)

        updates = {name: statement.excluded[name] for name in update_columns}

        if "updated_at" in table.c:
            updates["updated_at"] = func.now()

        statement = statement.on_conflict_do_update(
            index_elements=[table.c[name] for name in conflict_columns],
            set_=updates,
        )

        session.execute(statement)


def verify_migration(session: Session) -> None:
    revisions = (
        session.execute(text("SELECT version_num FROM alembic_version")).scalars().all()
    )

    if revisions != [EXPECTED_REVISION]:
        raise RuntimeError(
            "Initial database migration is not applied. "
            "Run Alembic upgrade before ingestion."
        )


def seed_catalogue(
    session: Session,
    dataset: Dataset,
) -> dict:
    """Seed within the caller's transaction; never commit here."""

    verify_migration(session)

    # Prevent concurrent catalogue seed operations.
    session.execute(text("SELECT pg_advisory_xact_lock(81724061)"))

    allergen_records = [
        {
            "code": code,
            "display_name": display_name,
        }
        for code, display_name in sorted(ALLERGENS.items())
    ]

    upsert_records(
        session,
        ALLERGEN_TABLE,
        allergen_records,
        ["code"],
        ["display_name"],
    )

    allergen_ids = dict(
        session.execute(
            select(
                ALLERGEN_TABLE.c.code,
                ALLERGEN_TABLE.c.id,
            )
        ).all()
    )

    upsert_records(
        session,
        RESTAURANT_TABLE,
        dataset.restaurants,
        ["id"],
        [
            "name",
            "city",
            "cuisine",
            "description",
            "latitude",
            "longitude",
            "rating",
            "open_hours",
            "is_open",
            "price_band",
        ],
    )

    dish_records = [
        {key: value for key, value in dish.items() if key != "allergens"}
        for dish in dataset.dishes
    ]

    upsert_records(
        session,
        DISH_TABLE,
        dish_records,
        ["id"],
        [
            "restaurant_id",
            "name",
            "veg_type",
            "jain_friendly",
            "spice_level",
            "price",
            "prep_minutes",
            "rating",
        ],
    )

    dish_ids = [dish["id"] for dish in dataset.dishes]

    # Replace only the imported dishes' allergen associations.
    # User allergen preferences remain untouched.
    for batch in batches(dish_ids):
        session.execute(
            delete(DISH_ALLERGEN_TABLE).where(DISH_ALLERGEN_TABLE.c.dish_id.in_(batch))
        )

    associations = [
        {
            "dish_id": dish["id"],
            "allergen_id": allergen_ids[code],
        }
        for dish in dataset.dishes
        for code in dish["allergens"]
    ]

    for batch in batches(associations):
        session.execute(
            insert(DISH_ALLERGEN_TABLE),
            batch,
        )

    result = verify_catalogue(session, dataset)

    return result


def verify_catalogue(
    session: Session,
    dataset: Dataset,
) -> dict:
    tables = {
        "allergens": ALLERGEN_TABLE,
        "restaurants": RESTAURANT_TABLE,
        "dishes": DISH_TABLE,
        "dish_allergens": DISH_ALLERGEN_TABLE,
    }

    counts = {
        name: session.scalar(select(func.count()).select_from(table))
        for name, table in tables.items()
    }

    expected = {
        "allergens": len(ALLERGENS),
        "restaurants": len(dataset.restaurants),
        "dishes": len(dataset.dishes),
        "dish_allergens": sum(len(dish["allergens"]) for dish in dataset.dishes),
    }

    if counts != expected:
        raise RuntimeError(
            f"Catalogue count mismatch: expected={expected}, actual={counts}"
        )

    actual_restaurants = {
        row["id"]: dict(row)
        for row in session.execute(select(RESTAURANT_TABLE)).mappings()
    }

    for restaurant in dataset.restaurants:
        actual = actual_restaurants[restaurant["id"]]

        for key, value in restaurant.items():
            if actual[key] != value:
                raise RuntimeError(f"Restaurant mismatch: {restaurant['id']}.{key}")

    actual_dishes = {
        row["id"]: dict(row) for row in session.execute(select(DISH_TABLE)).mappings()
    }

    for dish in dataset.dishes:
        actual = actual_dishes[dish["id"]]

        for key, value in dish.items():
            if key == "allergens":
                continue

            if actual[key] != value:
                raise RuntimeError(f"Dish mismatch: {dish['id']}.{key}")

    actual_associations = set(
        session.execute(
            select(
                DISH_ALLERGEN_TABLE.c.dish_id,
                ALLERGEN_TABLE.c.code,
            ).join(
                ALLERGEN_TABLE,
                DISH_ALLERGEN_TABLE.c.allergen_id == ALLERGEN_TABLE.c.id,
            )
        ).all()
    )

    expected_associations = {
        (dish["id"], code) for dish in dataset.dishes for code in dish["allergens"]
    }

    if actual_associations != expected_associations:
        raise RuntimeError("Dish allergen associations do not match dataset.")

    return counts


def seed_database(
    directory: Path = DEFAULT_DATA_DIR,
) -> dict:
    dataset = load_dataset(directory)

    print("Dataset validated successfully.")

    with SessionLocal.begin() as session:
        result = seed_catalogue(session, dataset)

    print(
        json.dumps(
            {
                "database_counts": result,
                "dataset_summary": dataset_summary(dataset),
            },
            indent=2,
        )
    )

    print("DATABASE INGESTION PASSED")

    return result


def main() -> None:
    parser = argparse.ArgumentParser(description="Seed the Twiggy Genie database.")

    parser.add_argument(
        "--data-dir",
        type=Path,
        default=DEFAULT_DATA_DIR,
    )

    arguments = parser.parse_args()

    seed_database(arguments.data_dir)


if __name__ == "__main__":
    main()

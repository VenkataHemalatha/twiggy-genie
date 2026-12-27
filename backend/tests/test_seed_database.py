"""Integration tests for transactional catalogue ingestion."""

import os

import pytest
from sqlalchemy import create_engine, func, select, update
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session

from scripts.seed_database import (
    DISH_TABLE,
    seed_catalogue,
    verify_catalogue,
)
from scripts.validate_dataset import (
    DEFAULT_DATA_DIR,
    load_dataset,
)

TEST_DATABASE_URL = os.getenv("TEST_DATABASE_URL")

pytestmark = pytest.mark.skipif(
    not TEST_DATABASE_URL,
    reason="TEST_DATABASE_URL is not configured.",
)


@pytest.fixture(scope="module")
def dataset():
    return load_dataset(DEFAULT_DATA_DIR)


@pytest.fixture(scope="module")
def test_engine():
    url = make_url(TEST_DATABASE_URL)

    if url.database != "twiggy_genie_test":
        pytest.fail("Seed tests require twiggy_genie_test.")

    engine = create_engine(
        url,
        hide_parameters=True,
    )

    yield engine

    engine.dispose()


def test_seeded_catalogue(test_engine, dataset):
    with Session(test_engine) as session:
        result = verify_catalogue(session, dataset)

    assert result == {
        "allergens": 7,
        "restaurants": 120,
        "dishes": 3000,
        "dish_allergens": 3133,
    }


def test_seed_is_idempotent(test_engine, dataset):
    with Session(test_engine) as session:
        try:
            first = seed_catalogue(session, dataset)
            second = seed_catalogue(session, dataset)

            assert first == second

            assert second["dishes"] == 3000
            assert second["dish_allergens"] == 3133

        finally:
            session.rollback()


def test_seed_transaction_rollback(test_engine, dataset):
    with Session(test_engine) as session:
        original_price = session.scalar(
            select(DISH_TABLE.c.price).where(DISH_TABLE.c.id == "D0001")
        )

        session.rollback()

        with pytest.raises(RuntimeError), session.begin():
            seed_catalogue(session, dataset)

            session.execute(
                update(DISH_TABLE)
                .where(DISH_TABLE.c.id == "D0001")
                .values(price=original_price + 10)
            )

            raise RuntimeError("Simulated transaction failure")

        restored_price = session.scalar(
            select(DISH_TABLE.c.price).where(DISH_TABLE.c.id == "D0001")
        )

        assert restored_price == original_price

        count = session.scalar(select(func.count()).select_from(DISH_TABLE))

        assert count == 3000


def test_seed_preserves_restaurant_ids(test_engine):
    with Session(test_engine) as session:
        restaurant_ids = set(
            session.execute(select(DISH_TABLE.c.restaurant_id).distinct()).scalars()
        )

    assert restaurant_ids == {f"R{i:03d}" for i in range(1, 121)}

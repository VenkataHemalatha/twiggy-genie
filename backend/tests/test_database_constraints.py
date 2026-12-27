"""PostgreSQL integration tests for schema and data integrity."""

import os
from uuid import uuid4

import pytest
from sqlalchemy import (
    create_engine,
    insert,
    inspect,
    select,
)
from sqlalchemy.engine import make_url
from sqlalchemy.exc import IntegrityError

import app.models  # noqa: F401
from app.core.database import Base

TEST_DATABASE_URL = os.getenv("TEST_DATABASE_URL")

pytestmark = pytest.mark.skipif(
    not TEST_DATABASE_URL,
    reason="TEST_DATABASE_URL is not configured.",
)

TABLES = Base.metadata.tables


@pytest.fixture(scope="module")
def test_engine():
    url = make_url(TEST_DATABASE_URL)

    if url.database != "twiggy_genie_test":
        pytest.fail("Integration tests require twiggy_genie_test.")

    engine = create_engine(
        url,
        pool_pre_ping=True,
        hide_parameters=True,
    )

    yield engine

    engine.dispose()


@pytest.fixture
def connection(test_engine):
    with test_engine.connect() as connection:
        transaction = connection.begin()

        try:
            yield connection
        finally:
            transaction.rollback()


def insert_row(connection, table_name, **values):
    return connection.execute(insert(TABLES[table_name]).values(**values))


def create_user(connection):
    user_id = uuid4()

    insert_row(
        connection,
        "users",
        id=user_id,
        email=f"{user_id}@example.test",
        full_name="Integration Test User",
        is_eval_user=True,
    )

    return user_id


def create_address(connection, user_id, **overrides):
    values = {
        "id": uuid4(),
        "user_id": user_id,
        "label": "Home",
        "recipient_name": "Test User",
        "address_line1": "Test Address",
        "city": "Bengaluru",
        "latitude": 12.9716,
        "longitude": 77.5946,
        "is_default": True,
        "is_active": True,
    }

    values.update(overrides)

    insert_row(connection, "addresses", **values)

    return values["id"]


def create_cart(connection, user_id, **overrides):
    values = {
        "id": uuid4(),
        "user_id": user_id,
        "restaurant_id": "R001",
        "status": "active",
    }

    values.update(overrides)

    insert_row(connection, "carts", **values)

    return values["id"]


def restaurant_values(**overrides):
    values = {
        "id": "R999",
        "name": "Test Restaurant",
        "city": "Bengaluru",
        "cuisine": "South Indian",
        "description": "Integration test",
        "latitude": 12.9716,
        "longitude": 77.5946,
        "rating": 4.0,
        "open_hours": "10:00-23:00",
        "is_open": True,
        "price_band": 2,
    }

    values.update(overrides)

    return values


def dish_values(**overrides):
    values = {
        "id": "D9999",
        "restaurant_id": "R001",
        "name": "Test Dish",
        "veg_type": "veg",
        "jain_friendly": True,
        "spice_level": 0,
        "price": 150,
        "prep_minutes": 15,
        "rating": 4.0,
    }

    values.update(overrides)

    return values


def test_physical_table_inventory(test_engine):
    inspector = inspect(test_engine)

    assert set(inspector.get_table_names()) == (set(TABLES) | {"alembic_version"})


def test_physical_column_inventory(test_engine):
    inspector = inspect(test_engine)

    for name, table in TABLES.items():
        actual = {column["name"] for column in inspector.get_columns(name)}

        assert actual == set(table.c.keys())


def test_primary_keys(test_engine):
    inspector = inspect(test_engine)

    for name, table in TABLES.items():
        actual = inspector.get_pk_constraint(name)

        assert set(actual["constrained_columns"]) == {
            column.name for column in table.primary_key.columns
        }


def test_foreign_keys(test_engine):
    inspector = inspect(test_engine)

    for name, table in TABLES.items():
        actual = inspector.get_foreign_keys(name)

        assert len(actual) == len(table.foreign_key_constraints)


def test_explicit_indexes(test_engine):
    inspector = inspect(test_engine)

    for name, table in TABLES.items():
        actual = {index["name"] for index in inspector.get_indexes(name)}

        expected = {index.name for index in table.indexes}

        assert expected <= actual


def test_partial_unique_indexes(test_engine):
    inspector = inspect(test_engine)

    for table_name, index_name in [
        ("carts", "uq_carts_active_per_user"),
        ("addresses", "uq_addresses_default_per_user"),
    ]:
        indexes = inspector.get_indexes(table_name)

        index = next(item for item in indexes if item["name"] == index_name)

        assert index["unique"]
        assert index["dialect_options"].get("postgresql_where")


def test_duplicate_email_rejected(connection):
    user_id = create_user(connection)

    with pytest.raises(IntegrityError):
        insert_row(
            connection,
            "users",
            id=uuid4(),
            email=f"{user_id}@example.test",
            full_name="Duplicate",
            is_eval_user=True,
        )


def test_regular_user_requires_password(connection):
    with pytest.raises(IntegrityError):
        insert_row(
            connection,
            "users",
            id=uuid4(),
            email=f"{uuid4()}@example.test",
            full_name="Regular User",
            is_eval_user=False,
            password_hash=None,
        )


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("diet", "invalid"),
        ("default_budget", -1),
    ],
)
def test_invalid_profile_rejected(
    connection,
    field,
    value,
):
    user_id = create_user(connection)

    values = {
        "user_id": user_id,
        "diet": "veg",
        "city": "Bengaluru",
        "default_budget": 500,
    }

    values[field] = value

    with pytest.raises(IntegrityError):
        insert_row(
            connection,
            "user_profiles",
            **values,
        )


def test_duplicate_user_allergen_rejected(connection):
    user_id = create_user(connection)

    allergen_id = connection.execute(
        select(TABLES["allergens"].c.id).limit(1)
    ).scalar_one()

    values = {
        "user_id": user_id,
        "allergen_id": allergen_id,
    }

    insert_row(connection, "user_allergens", **values)

    with pytest.raises(IntegrityError):
        insert_row(
            connection,
            "user_allergens",
            **values,
        )


def test_multiple_default_addresses_rejected(connection):
    user_id = create_user(connection)

    create_address(connection, user_id)

    with pytest.raises(IntegrityError):
        create_address(connection, user_id)


def test_inactive_default_address_rejected(connection):
    user_id = create_user(connection)

    with pytest.raises(IntegrityError):
        create_address(
            connection,
            user_id,
            is_active=False,
        )


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("latitude", 100),
        ("longitude", 200),
        ("rating", 6),
        ("price_band", 5),
    ],
)
def test_invalid_restaurant_rejected(
    connection,
    field,
    value,
):
    with pytest.raises(IntegrityError):
        insert_row(
            connection,
            "restaurants",
            **restaurant_values(**{field: value}),
        )


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("restaurant_id", "R999"),
        ("spice_level", 6),
        ("price", -10),
        ("prep_minutes", 0),
        ("veg_type", "nonveg"),
    ],
)
def test_invalid_dish_rejected(
    connection,
    field,
    value,
):
    with pytest.raises(IntegrityError):
        insert_row(
            connection,
            "dishes",
            **dish_values(**{field: value}),
        )


def test_zero_spice_level_accepted(connection):
    insert_row(
        connection,
        "dishes",
        **dish_values(spice_level=0),
    )


def test_duplicate_dish_name_accepted(connection):
    name = connection.execute(
        select(TABLES["dishes"].c.name)
        .where(TABLES["dishes"].c.restaurant_id == "R001")
        .limit(1)
    ).scalar_one()

    insert_row(
        connection,
        "dishes",
        **dish_values(name=name),
    )


def test_one_active_cart_per_user(connection):
    user_id = create_user(connection)

    create_cart(connection, user_id)

    with pytest.raises(IntegrityError):
        create_cart(connection, user_id)


def test_cross_user_address_rejected(connection):
    first_user = create_user(connection)
    second_user = create_user(connection)

    address_id = create_address(
        connection,
        first_user,
    )

    with pytest.raises(IntegrityError):
        create_cart(
            connection,
            second_user,
            address_id=address_id,
        )


def test_cross_restaurant_cart_item_rejected(connection):
    user_id = create_user(connection)
    cart_id = create_cart(connection, user_id)

    other_dish = connection.execute(
        select(TABLES["dishes"].c.id)
        .where(TABLES["dishes"].c.restaurant_id != "R001")
        .limit(1)
    ).scalar_one()

    with pytest.raises(IntegrityError):
        insert_row(
            connection,
            "cart_items",
            id=uuid4(),
            cart_id=cart_id,
            restaurant_id="R001",
            dish_id=other_dish,
            quantity=1,
        )


@pytest.mark.parametrize("quantity", [0, -1, 101])
def test_invalid_cart_quantity_rejected(
    connection,
    quantity,
):
    user_id = create_user(connection)
    cart_id = create_cart(connection, user_id)

    dish_id = connection.execute(
        select(TABLES["dishes"].c.id)
        .where(TABLES["dishes"].c.restaurant_id == "R001")
        .limit(1)
    ).scalar_one()

    with pytest.raises(IntegrityError):
        insert_row(
            connection,
            "cart_items",
            id=uuid4(),
            cart_id=cart_id,
            restaurant_id="R001",
            dish_id=dish_id,
            quantity=quantity,
        )


def test_duplicate_cart_item_rejected(connection):
    user_id = create_user(connection)
    cart_id = create_cart(connection, user_id)

    dish_id = connection.execute(
        select(TABLES["dishes"].c.id)
        .where(TABLES["dishes"].c.restaurant_id == "R001")
        .limit(1)
    ).scalar_one()

    values = {
        "cart_id": cart_id,
        "restaurant_id": "R001",
        "dish_id": dish_id,
        "quantity": 1,
    }

    insert_row(
        connection,
        "cart_items",
        id=uuid4(),
        **values,
    )

    with pytest.raises(IntegrityError):
        insert_row(
            connection,
            "cart_items",
            id=uuid4(),
            **values,
        )

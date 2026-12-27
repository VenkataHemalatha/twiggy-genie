"""Metadata and ORM validation for all database models."""

import itertools

from sqlalchemy import (
    CheckConstraint,
    ForeignKeyConstraint,
    UniqueConstraint,
)
from sqlalchemy.dialects import postgresql
from sqlalchemy.orm import configure_mappers
from sqlalchemy.schema import CreateIndex, CreateTable

import app.models
from app.core.database import Base
from app.models.enums import (
    ALLOWED_ORDER_TRANSITIONS,
    CANCELLABLE_ORDER_STATUSES,
    TERMINAL_ORDER_STATUSES,
    OrderStatus,
)

EXPECTED_TABLES = {
    "users",
    "user_profiles",
    "addresses",
    "allergens",
    "user_allergens",
    "restaurants",
    "dishes",
    "dish_allergens",
    "carts",
    "cart_items",
    "order_confirmations",
    "orders",
    "order_items",
    "order_events",
}


def test_all_models_registered():
    """All expected tables must be registered."""

    assert set(Base.metadata.tables) == EXPECTED_TABLES
    assert len(app.models.__all__) == 14


def test_orm_mappers_configure():
    """All ORM relationships must resolve."""

    configure_mappers()


def test_every_table_has_primary_key():
    """Every table must have a primary key."""

    for table in Base.metadata.tables.values():
        assert len(table.primary_key.columns) >= 1, table.name


def test_postgresql_table_compilation():
    """All tables must compile for PostgreSQL."""

    dialect = postgresql.dialect()

    for table in Base.metadata.sorted_tables:
        ddl = str(CreateTable(table).compile(dialect=dialect))

        assert "CREATE TABLE" in ddl


def test_postgresql_index_compilation():
    """All explicit indexes must compile."""

    dialect = postgresql.dialect()

    for table in Base.metadata.tables.values():
        for index in table.indexes:
            ddl = str(CreateIndex(index).compile(dialect=dialect))

            assert "INDEX" in ddl


def test_foreign_key_targets_resolve():
    """Foreign keys must reference registered tables."""

    for table in Base.metadata.tables.values():
        for foreign_key in table.foreign_keys:
            assert foreign_key.column.table.name in EXPECTED_TABLES


def test_user_profile_primary_key():
    """Each user can have at most one profile."""

    table = Base.metadata.tables["user_profiles"]

    assert list(table.primary_key.columns.keys()) == ["user_id"]


def test_user_allergen_composite_primary_key():
    """Duplicate user-allergen associations are prohibited."""

    table = Base.metadata.tables["user_allergens"]

    assert set(table.primary_key.columns.keys()) == {
        "user_id",
        "allergen_id",
    }


def test_dish_allergen_composite_primary_key():
    """Duplicate dish-allergen associations are prohibited."""

    table = Base.metadata.tables["dish_allergens"]

    assert set(table.primary_key.columns.keys()) == {
        "dish_id",
        "allergen_id",
    }


def test_single_active_cart_index():
    """Active cart uniqueness must be represented."""

    table = Base.metadata.tables["carts"]

    index = next(
        item for item in table.indexes if item.name == "uq_carts_active_per_user"
    )

    assert index.unique is True

    predicate = index.dialect_options["postgresql"]["where"]

    assert predicate is not None
    assert str(predicate) == "status = 'active'"


def test_single_default_address_index():
    """Default address uniqueness must be represented."""

    table = Base.metadata.tables["addresses"]

    index = next(
        item for item in table.indexes if item.name == "uq_addresses_default_per_user"
    )

    assert index.unique is True

    predicate = index.dialect_options["postgresql"]["where"]

    assert predicate is not None
    assert "is_default" in str(predicate)
    assert "is_active" in str(predicate)


def test_cart_item_restaurant_constraints():
    """Cart items must belong to the correct restaurant."""

    table = Base.metadata.tables["cart_items"]

    constraints = {
        item.name
        for item in table.constraints
        if isinstance(item, ForeignKeyConstraint)
    }

    assert "fk_cart_items_cart_restaurant" in constraints
    assert "fk_cart_items_dish_restaurant" in constraints


def test_cart_address_ownership_constraint():
    """Cart address ownership must be represented."""

    table = Base.metadata.tables["carts"]

    constraints = {item.name for item in table.foreign_key_constraints}

    assert "fk_carts_owned_address" in constraints


def test_confirmation_ownership_constraints():
    """Confirmations must reference owned resources."""

    table = Base.metadata.tables["order_confirmations"]

    constraints = {item.name for item in table.foreign_key_constraints}

    assert "fk_order_confirmations_owned_cart" in constraints
    assert "fk_order_confirmations_owned_address" in constraints


def test_order_ownership_constraints():
    """Orders must reference owned carts and confirmations."""

    table = Base.metadata.tables["orders"]

    constraints = {item.name for item in table.foreign_key_constraints}

    assert "fk_orders_owned_cart_restaurant" in constraints
    assert "fk_orders_owned_confirmation" in constraints


def test_order_duplicate_prevention_constraints():
    """A cart and confirmation can each produce one order."""

    table = Base.metadata.tables["orders"]

    constraints = {
        item.name for item in table.constraints if isinstance(item, UniqueConstraint)
    }

    assert "uq_orders_cart_id" in constraints
    assert "uq_orders_confirmation_id" in constraints


def test_confirmation_safety_constraints():
    """Confirmation integrity checks must exist."""

    table = Base.metadata.tables["order_confirmations"]

    constraints = {
        item.name for item in table.constraints if isinstance(item, CheckConstraint)
    }

    assert "ck_order_confirmations_expiry" in constraints
    assert "ck_order_confirmations_total" in constraints
    assert "ck_order_confirmations_consumption" in constraints
    assert "ck_order_confirmations_high_value" in constraints

    assert "ck_order_confirmations_high_value_consumed" in constraints


def test_order_item_price_constraint():
    """Historical line totals must be validated."""

    table = Base.metadata.tables["order_items"]

    constraints = {
        item.name for item in table.constraints if isinstance(item, CheckConstraint)
    }

    assert "ck_order_items_line_total" in constraints


def test_order_event_sequence_constraint():
    """Each order event sequence number must be unique."""

    table = Base.metadata.tables["order_events"]

    constraints = {
        item.name for item in table.constraints if isinstance(item, UniqueConstraint)
    }

    assert "uq_order_events_order_sequence" in constraints


def test_terminal_order_states_have_no_transitions():
    """Terminal orders must not advance."""

    for status in TERMINAL_ORDER_STATUSES:
        assert not ALLOWED_ORDER_TRANSITIONS[status]


def test_cancellation_policy():
    """Cancellation is permitted only before preparation."""

    for status, transitions in ALLOWED_ORDER_TRANSITIONS.items():
        assert (OrderStatus.CANCELLED in transitions) == (
            status in CANCELLABLE_ORDER_STATUSES
        )


def test_complete_order_lifecycle():
    """The normal order lifecycle must be supported."""

    lifecycle = [
        OrderStatus.PLACED,
        OrderStatus.ACCEPTED,
        OrderStatus.PREPARING,
        OrderStatus.OUT_FOR_DELIVERY,
        OrderStatus.DELIVERED,
    ]

    for current, following in itertools.pairwise(lifecycle):
        assert following in ALLOWED_ORDER_TRANSITIONS[current]

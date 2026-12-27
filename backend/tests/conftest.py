"""Shared isolated API integration fixtures."""

import os

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.main import app


@pytest.fixture(scope="session")
def auth_test_engine():
    database_url = os.getenv("TEST_DATABASE_URL")

    if not database_url:
        pytest.skip("TEST_DATABASE_URL is not configured.")

    url = make_url(database_url)

    if url.database != "twiggy_genie_test":
        pytest.fail("API integration tests require twiggy_genie_test.")

    engine = create_engine(
        url,
        pool_pre_ping=True,
        hide_parameters=True,
    )

    yield engine

    engine.dispose()


@pytest.fixture
def api_client(auth_test_engine):
    connection = auth_test_engine.connect()
    transaction = connection.begin()

    def override_get_db():
        with Session(
            bind=connection,
            join_transaction_mode="create_savepoint",
            expire_on_commit=False,
        ) as session:
            try:
                yield session
            except Exception:
                session.rollback()
                raise

    app.dependency_overrides[get_db] = override_get_db

    try:
        with TestClient(app) as client:
            yield client

    finally:
        app.dependency_overrides.pop(
            get_db,
            None,
        )

        if transaction.is_active:
            transaction.rollback()

        connection.close()


@pytest.fixture
def committed_api_client(auth_test_engine, monkeypatch):
    """Integration client with independent committed transactions."""

    from sqlalchemy import delete, select
    from sqlalchemy.orm import sessionmaker

    from app.models.address import Address
    from app.models.allergen import UserAllergen
    from app.models.cart import Cart, CartItem
    from app.models.order import Order, OrderItem
    from app.models.order_confirmation import OrderConfirmation
    from app.models.order_event import OrderEvent
    from app.models.user import User
    from app.models.user_profile import UserProfile
    from app.services import order_simulator

    assert auth_test_engine.url.database == "twiggy_genie_test"

    factory = sessionmaker(
        bind=auth_test_engine,
        autoflush=False,
        expire_on_commit=False,
    )

    users = User.__table__
    carts = Cart.__table__
    orders = Order.__table__

    with factory() as session:
        existing_users = set(session.execute(select(users.c.id)).scalars())

    def override_get_db():
        with factory() as session:
            try:
                yield session
            except Exception:
                session.rollback()
                raise

    previous_override = app.dependency_overrides.get(get_db)

    app.dependency_overrides[get_db] = override_get_db

    monkeypatch.setattr(
        order_simulator,
        "SessionLocal",
        factory,
    )

    try:
        # Do not start the background lifespan worker.
        # Simulator tests invoke advance_due explicitly.
        client = TestClient(app)

        try:
            yield client
        finally:
            client.close()

    finally:
        if previous_override is None:
            app.dependency_overrides.pop(get_db, None)
        else:
            app.dependency_overrides[get_db] = previous_override

        with factory.begin() as session:
            current_users = set(session.execute(select(users.c.id)).scalars())

            created_users = current_users - existing_users

            if created_users:
                order_ids = select(orders.c.id).where(
                    orders.c.user_id.in_(created_users)
                )

                cart_ids = select(carts.c.id).where(carts.c.user_id.in_(created_users))

                session.execute(
                    delete(OrderEvent.__table__).where(
                        OrderEvent.__table__.c.order_id.in_(order_ids)
                    )
                )

                session.execute(
                    delete(OrderItem.__table__).where(
                        OrderItem.__table__.c.order_id.in_(order_ids)
                    )
                )

                session.execute(
                    delete(orders).where(orders.c.user_id.in_(created_users))
                )

                session.execute(
                    delete(OrderConfirmation.__table__).where(
                        OrderConfirmation.__table__.c.user_id.in_(created_users)
                    )
                )

                session.execute(
                    delete(CartItem.__table__).where(
                        CartItem.__table__.c.cart_id.in_(cart_ids)
                    )
                )

                session.execute(delete(carts).where(carts.c.user_id.in_(created_users)))

                for model in (
                    UserAllergen,
                    Address,
                    UserProfile,
                ):
                    table = model.__table__

                    session.execute(
                        delete(table).where(table.c.user_id.in_(created_users))
                    )

                session.execute(delete(users).where(users.c.id.in_(created_users)))

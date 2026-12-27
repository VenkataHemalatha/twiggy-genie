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

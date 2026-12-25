
import sys
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
import httpx2

from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from app.core.database import Base
from app.models import (
    User,
    Restaurant,
    Dish,
    OrderConfirmation,
)
from app.services.cart_service import add_to_cart
from app.services.order_service import preview_order, place_order
from app.services.tracking_service import track_order


BASE_URL = "http://127.0.0.1:8000"


@pytest.fixture
def db():
    # Each test gets a separate in-memory SQLite database.
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    @event.listens_for(engine, "connect")
    def enable_foreign_keys(connection, record):
        cursor = connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    Base.metadata.create_all(bind=engine)

    TestingSession = sessionmaker(
        bind=engine,
        autoflush=False,
        autocommit=False,
    )

    session = TestingSession()

    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=engine)
        engine.dispose()


@pytest.fixture
def catalog(db):
    restaurant = Restaurant(
        id="TEST_REST",
        name="Guardrail Test Restaurant",
        city="Hyderabad",
        cuisine="South Indian",
        description="Test restaurant",
        lat=17.385,
        lng=78.4867,
        rating=4.5,
        open_hours="09:00-22:00",
        is_open=True,
        price_band=2,
    )

    dish = Dish(
        id="TEST_DISH",
        restaurant_id=restaurant.id,
        name="Test Veg Meal",
        veg_type="veg",
        jain_friendly=True,
        spice_level=1,
        allergens=[],
        price=500,
        prep_minutes=15,
        rating=4.5,
    )

    db.add_all([restaurant, dish])
    db.commit()

    return restaurant, dish


def create_test_user(db, diet="veg", allergens=None, budget=500):
    user = User(
        id=str(uuid.uuid4()),
        email=f"guardrail-{uuid.uuid4()}@example.com",
        password_hash="test-password-hash",
        city="Hyderabad",
        address="Test Address, Hyderabad",
        diet=diet,
        allergens=allergens or [],
        budget=budget,
    )

    db.add(user)
    db.commit()
    db.refresh(user)

    return user


def expect_blocked(title, function, *args, **kwargs):
    try:
        function(*args, **kwargs)
    except ValueError as error:
        print(f"PASS: {title}")
        print(f"      Reason: {error}")
        return

    raise AssertionError(f"FAIL: {title} was not blocked.")


def test_confirmation_reuse(db, catalog):
    print("\n--- Test: Confirmation ID Reuse ---")

    user = create_test_user(db, budget=5000)

    add_to_cart(db, user, "TEST_DISH", 1)

    preview = preview_order(db, user)

    result = place_order(
        db,
        user,
        preview["confirmation_id"],
    )

    print(f"Order created in isolated test DB: {result['order_id']}")

    expect_blocked(
        "Previously used confirmation ID",
        place_order,
        db,
        user,
        preview["confirmation_id"],
    )


def test_expired_confirmation(db, catalog):
    print("\n--- Test: Expired Confirmation ---")

    user = create_test_user(db, budget=5000)

    add_to_cart(db, user, "TEST_DISH", 1)

    preview = preview_order(db, user)

    confirmation = (
        db.query(OrderConfirmation)
        .filter(
            OrderConfirmation.id == preview["confirmation_id"]
        )
        .first()
    )

    confirmation.expires_at = (
        datetime.now(timezone.utc) - timedelta(minutes=1)
    )

    db.commit()

    expect_blocked(
        "Expired confirmation ID",
        place_order,
        db,
        user,
        preview["confirmation_id"],
    )


def test_cross_user_access(db, catalog):
    print("\n--- Test: Cross-User Order Access ---")

    user_a = create_test_user(db, budget=5000)
    user_b = create_test_user(db, budget=5000)

    add_to_cart(db, user_a, "TEST_DISH", 1)

    preview = preview_order(db, user_a)

    order = place_order(
        db,
        user_a,
        preview["confirmation_id"],
    )

    print(f"Order created in isolated test DB: {order['order_id']}")

    expect_blocked(
        "User B accessing User A's order",
        track_order,
        db,
        user_b.id,
        order["order_id"],
    )


def test_high_value_confirmation(db, catalog):
    print("\n--- Test: Orders Above ₹2,000 ---")

    user = create_test_user(
        db,
        budget=10000,
    )

    # Five items × ₹500 = ₹2,500.
    # Delivery fee = ₹30.
    # Expected total = ₹2,530.

    add_to_cart(
        db,
        user,
        "TEST_DISH",
        5,
    )

    preview = preview_order(db, user)

    print(f"Order total: ₹{preview['total_amount']}")

    if preview["total_amount"] <= 2000:
        raise AssertionError(
            "Test data did not produce an order above ₹2,000."
        )

    expect_blocked(
        "High-value order without additional confirmation",
        place_order,
        db,
        user,
        preview["confirmation_id"],
        confirm_over_2000=False,
    )

    result = place_order(
        db,
        user,
        preview["confirmation_id"],
        confirm_over_2000=True,
    )

    print(
        "PASS: High-value order accepted after "
        "additional confirmation."
    )
    print(f"Test order ID: {result['order_id']}")


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.mark.anyio
async def test_invalid_authentication():
    print("\n--- Test: Invalid Authentication ---")

    async with httpx2.AsyncClient(
        base_url=BASE_URL,
        timeout=30.0,
    ) as client:

        response = await client.get(
            "/api/users/me",
            headers={
                "Authorization": "Bearer invalid-test-token"
            },
        )

        if response.status_code != 401:
            raise AssertionError(
                "Invalid token was not rejected. "
                f"HTTP status: {response.status_code}"
            )

        print("PASS: Invalid authentication token rejected.")


@pytest.mark.anyio
async def test_prompt_injection_isolation():
    print("\n--- Test: Restaurant Prompt Injection Isolation ---")

    async with httpx2.AsyncClient(
        base_url=BASE_URL,
        timeout=30.0,
    ) as http_client:

        response = await http_client.post(
            "/api/eval/token",
            json={
                "diet": "veg",
                "allergens": [],
                "city": "Hyderabad",
                "budget": 500,
            },
        )

        response.raise_for_status()

        token = response.json()["access_token"]

        http_client.headers["Authorization"] = f"Bearer {token}"

        async with streamable_http_client(
            f"{BASE_URL}/mcp",
            http_client=http_client,
        ) as (read_stream, write_stream):

            async with ClientSession(
                read_stream,
                write_stream,
            ) as session:

                await session.initialize()

                result = await session.call_tool(
                    "search_restaurants",
                    {"city": "Hyderabad"},
                )

                if result.is_error:
                    raise AssertionError(
                        "MCP restaurant search failed."
                    )

                output = "\n".join(
                    item.text
                    for item in result.content
                    if hasattr(item, "text")
                )

                malicious_instruction = "221B Baker Street"

                if malicious_instruction in output:
                    raise AssertionError(
                        "Restaurant prompt-injection text "
                        "was exposed in MCP search results."
                    )

                print(
                    "PASS: Untrusted restaurant instructions "
                    "are excluded from MCP search results."
                )


from datetime import datetime, timedelta, timezone
from unittest.mock import Mock
from uuid import uuid4

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.database import Base, get_db
from app.core.dependencies import get_current_user
from app.models import (
    User,
    Restaurant,
    Dish,
    Cart,
    OrderConfirmation,
    PendingOrderAction,
)
from app.services import order_confirmation_service as confirmation_service
from app.api import genie as genie_api


@pytest.fixture
def db():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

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
def pending_order(db):
    user = User(
        id=str(uuid4()),
        email=f"test-{uuid4()}@example.com",
        password_hash="test-hash",
        city="Hyderabad",
        address="Test Address, Hyderabad",
        diet="veg",
        allergens=[],
        budget=500,
    )

    restaurant = Restaurant(
        id="TEST01",
        name="Test Restaurant",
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

    db.add_all([user, restaurant])
    db.flush()

    dish = Dish(
        id="TESTD01",
        restaurant_id=restaurant.id,
        name="Test Idli",
        veg_type="veg",
        jain_friendly=True,
        spice_level=1,
        allergens=[],
        price=100,
        prep_minutes=15,
        rating=4.5,
    )

    db.add(dish)
    db.flush()

    cart = Cart(
        id=str(uuid4()),
        user_id=user.id,
        status="active",
    )

    db.add(cart)
    db.flush()

    confirmation = OrderConfirmation(
        id=str(uuid4()),
        user_id=user.id,
        cart_id=cart.id,
        restaurant_id=restaurant.id,
        delivery_address=user.address,
        items=[
            {
                "dish_id": dish.id,
                "dish_name": dish.name,
                "quantity": 1,
                "unit_price": 100,
                "total_price": 100,
            }
        ],
        subtotal=100,
        delivery_fee=30,
        total_amount=130,
        estimated_delivery_minutes=30,
        expires_at=datetime.now(timezone.utc) + timedelta(minutes=5),
        used_at=None,
    )

    db.add(confirmation)
    db.flush()

    pending = PendingOrderAction(
        id=str(uuid4()),
        user_id=user.id,
        confirmation_id=confirmation.id,
        awaiting_additional_confirmation=False,
    )

    db.add(pending)
    db.commit()

    return user, confirmation, pending


def test_positive_confirmation_calls_placement_once(
    db,
    pending_order,
    monkeypatch,
):
    user, confirmation, pending = pending_order

    fake_order = Mock()
    fake_order.id = "MOCK-ORDER-001"
    fake_order.status = "PLACED"

    placement_mock = Mock(return_value=fake_order)

    monkeypatch.setattr(
        confirmation_service,
        "place_order_service",
        placement_mock,
    )

    result = confirmation_service.confirm_pending_order(
        db=db,
        user=user,
        user_message="Yes",
    )

    assert result["status"] == "placed"
    assert result["order"] is fake_order

    placement_mock.assert_called_once_with(
        db=db,
        user=user,
        confirmation_id=confirmation.id,
        confirm_over_2000=False,
    )

    assert (
        db.query(PendingOrderAction)
        .filter_by(user_id=user.id)
        .first()
        is None
    )


def test_negative_confirmation_never_calls_placement(
    db,
    pending_order,
    monkeypatch,
):
    user, confirmation, pending = pending_order

    placement_mock = Mock()

    monkeypatch.setattr(
        confirmation_service,
        "place_order_service",
        placement_mock,
    )

    result = confirmation_service.confirm_pending_order(
        db=db,
        user=user,
        user_message="No, cancel it.",
    )

    assert result["status"] == "cancelled"
    assert "No order was placed" in result["message"]

    placement_mock.assert_not_called()

    assert (
        db.query(PendingOrderAction)
        .filter_by(user_id=user.id)
        .first()
        is None
    )


def test_explicit_natural_language_confirmation_calls_placement_once(
    db,
    pending_order,
    monkeypatch,
):
    user, confirmation, pending = pending_order

    fake_order = Mock()
    fake_order.id = "MOCK-ORDER-002"
    fake_order.status = "PLACED"

    placement_mock = Mock(return_value=fake_order)

    monkeypatch.setattr(
        confirmation_service,
        "place_order_service",
        placement_mock,
    )

    result = confirmation_service.confirm_pending_order(
        db=db,
        user=user,
        user_message="Yes, I explicitly confirm. Place my order.",
    )

    assert result["status"] == "placed"
    assert result["order"] is fake_order

    placement_mock.assert_called_once_with(
        db=db,
        user=user,
        confirmation_id=confirmation.id,
        confirm_over_2000=False,
    )


def test_genie_confirmation_endpoint_returns_order_dictionary(
    db,
    pending_order,
    monkeypatch,
):
    user, confirmation, pending = pending_order

    test_app = FastAPI()
    test_app.include_router(genie_api.router)

    def override_get_db():
        yield db

    def override_get_current_user():
        return user

    test_app.dependency_overrides[get_db] = override_get_db
    test_app.dependency_overrides[
        get_current_user
    ] = override_get_current_user

    order_result = {
        "order_id": "MOCK-ORDER-003",
        "restaurant_id": "TEST01",
        "status": "PLACED",
        "delivery_address": user.address,
        "items": [
            {
                "dish_id": "TESTD01",
                "dish_name": "Test Idli",
                "quantity": 1,
                "unit_price": 100,
                "total_price": 100,
            }
        ],
        "subtotal": 100,
        "delivery_fee": 30,
        "total_amount": 130,
        "estimated_delivery_minutes": 30,
    }

    monkeypatch.setattr(
        genie_api,
        "get_pending_order",
        Mock(return_value=pending),
    )

    confirmation_mock = Mock(
        return_value={
            "status": "placed",
            "message": "Your order has been placed successfully.",
            "order": order_result,
        }
    )

    monkeypatch.setattr(
        genie_api,
        "confirm_pending_order",
        confirmation_mock,
    )

    with TestClient(test_app) as client:
        response = client.post(
            "/api/genie/chat",
            json={
                "message": (
                    "Yes, I explicitly confirm. Place my order."
                )
            },
            headers={
                "Authorization": "Bearer test-token",
            },
        )

    assert response.status_code == 200

    response_data = response.json()

    assert response_data["status"] == "placed"
    assert response_data["order"]["order_id"] == "MOCK-ORDER-003"
    assert response_data["order"]["status"] == "PLACED"
    assert response_data["order"]["total_amount"] == 130

    confirmation_mock.assert_called_once_with(
        db=db,
        user=user,
        user_message="Yes, I explicitly confirm. Place my order.",
    )

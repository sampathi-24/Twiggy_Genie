
from datetime import datetime, timedelta, timezone
from unittest.mock import Mock
from uuid import uuid4

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.database import Base
from app.models import (
    User,
    Restaurant,
    Dish,
    Cart,
    OrderConfirmation,
    PendingOrderAction,
)
from app.services import order_confirmation_service as confirmation_service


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

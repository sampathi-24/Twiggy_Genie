
import sys
import asyncio
import json
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

import httpx2

from app.services.genie_agent import run_genie_agent


BASE_URL = "http://127.0.0.1:8000"


async def main():
    print("Creating evaluation user...")

    async with httpx2.AsyncClient(
        base_url=BASE_URL,
        timeout=60.0,
    ) as client:

        response = await client.post(
            "/api/eval/token",
            json={
                "diet": "veg",
                "allergens": ["peanut"],
                "city": "Hyderabad",
                "budget": 500,
            },
        )

        response.raise_for_status()
        access_token = response.json()["access_token"]

    print("Evaluation user created.")

    print("\nSending add-to-cart request...")

    result = await run_genie_agent(
        user_message=(
            "Find a spicy vegetarian dish under 500 rupees "
            "from Dosa Darbar 58. I am allergic to peanuts. "
            "Add Mysore Masala Dosa (Large) to my cart, "
            "one quantity. Then show me my cart."
        ),
        access_token=access_token,
    )

    print("\n========== GENIE RESPONSE ==========")
    print(result["reply"])

    print("\n========== MCP TOOL TRACE ==========")

    for call in result["tool_calls"]:
        print(f"Tool: {call['tool']}")
        print(f"Arguments: {call['arguments']}")
        print(f"Success: {call['success']}")
        print("----------------------------")

    tool_names = [
        call["tool"]
        for call in result["tool_calls"]
    ]

    if "add_to_cart" not in tool_names:
        raise AssertionError(
            "Gemini did not call add_to_cart."
        )

    if "view_cart" not in tool_names:
        raise AssertionError(
            "Gemini did not call view_cart."
        )

    # Verify the actual cart using the same user token.
    async with httpx2.AsyncClient(
        base_url=BASE_URL,
        timeout=60.0,
        headers={
            "Authorization": f"Bearer {access_token}"
        },
    ) as client:

        response = await client.get("/api/cart/")
        response.raise_for_status()

        cart = response.json()

    print("\n========== VERIFIED CART ==========")
    print(json.dumps(cart, indent=2))

    if cart["item_count"] != 1:
        raise AssertionError(
            "Expected exactly one cart item."
        )

    if cart["subtotal"] > 500:
        raise AssertionError(
            "Cart exceeded the user's ₹500 budget."
        )

    if any(
        item["dish_id"] != "D1436"
        for item in cart["items"]
    ):
        raise AssertionError(
            "Unexpected dish found in cart."
        )

    print("\nPASS: Gemini called add_to_cart.")
    print("PASS: Gemini called view_cart.")
    print("PASS: Cart contains the expected dish.")
    print("PASS: Cart is within the ₹500 budget.")

    print("\nADD-TO-CART TEST COMPLETED!")


if __name__ == "__main__":
    asyncio.run(main())

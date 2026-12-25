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

    # Add a dish using the existing tested MCP workflow.
    print("\nAdding a dish to the cart...")

    add_result = await run_genie_agent(
        user_message=(
            "Find Dosa Darbar 58 in Hyderabad. "
            "Add Mysore Masala Dosa (Large), "
            "one quantity, to my cart. "
            "I am vegetarian and allergic to peanuts."
        ),
        access_token=access_token,
    )

    print("\nCart preparation response:")
    print(add_result["reply"])

    # Ask Gemini to preview the order.
    print("\nRequesting order preview...")

    preview_result = await run_genie_agent(
        user_message=(
            "Please prepare an order preview for everything "
            "in my cart. Use this delivery address: "
            "Test Address, Hyderabad. "
            "Show the items, subtotal, delivery fee, total "
            "and estimated delivery time. "
            "Do not place the order."
        ),
        access_token=access_token,
    )

    print("\n========== GENIE PREVIEW RESPONSE ==========")
    print(preview_result["reply"])

    print("\n========== MCP TOOL TRACE ==========")

    for call in preview_result["tool_calls"]:
        print(f"Tool: {call['tool']}")
        print(f"Arguments: {call['arguments']}")
        print(f"Success: {call['success']}")
        print("----------------------------")

    tool_names = [
        call["tool"] for call in preview_result["tool_calls"]
    ]

    if "preview_order" not in tool_names:
        raise AssertionError("Gemini did not call preview_order.")

    if "place_order" in tool_names:
        raise AssertionError(
            "Gemini must not place an order automatically."
        )

    # Verify the backend order was not placed.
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

    if cart["item_count"] < 1:
        raise AssertionError("Expected a non-empty cart.")

    print("\nPASS: Gemini called preview_order.")
    print("PASS: Gemini did not call place_order.")
    print("PASS: Cart still contains the dish.")
    print("\nORDER PREVIEW TEST COMPLETED!")


if __name__ == "__main__":
    asyncio.run(main())

import asyncio
import json

import httpx2
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client

from app.core.database import SessionLocal
from app.models import User


BASE_URL = "http://127.0.0.1:8000"
TEST_ADDRESS = "Twiggy MCP Test Address, Hyderabad"


def print_result(title, result):
    print(f"\n--- {title} ---")

    if result.is_error:
        print("ERROR: MCP tool execution failed.")

    for item in result.content:
        if hasattr(item, "text"):
            print(item.text)
        else:
            print(item)

    return not result.is_error


def get_result_data(result):
    for item in result.content:
        if hasattr(item, "text"):
            try:
                return json.loads(item.text)
            except (json.JSONDecodeError, TypeError):
                return {"message": item.text}
    return {}


async def main():
    async with httpx2.AsyncClient(
        base_url=BASE_URL,
        timeout=30.0,
    ) as http_client:

        # 1. Create an evaluation user.
        response = await http_client.post(
            "/api/eval/token",
            json={
                "diet": "veg",
                "allergens": ["peanut"],
                "city": "Hyderabad",
                "budget": 500,
            },
        )
        response.raise_for_status()

        token = response.json()["access_token"]

        # 2. Save a legitimate profile address for this test user.
        user_id = json.loads(
            __import__("base64").urlsafe_b64decode(
                token.split(".")[1] + "=="
            )
        )["sub"]

        with SessionLocal() as db:
            user = db.query(User).filter(User.id == user_id).first()

            if not user:
                raise RuntimeError("Evaluation user not found.")

            user.address = TEST_ADDRESS
            db.commit()

        http_client.headers["Authorization"] = f"Bearer {token}"

        print("PASS: Evaluation user created.")
        print("PASS: Test address saved in user profile.")

        # 3. Connect to MCP.
        async with streamable_http_client(
            f"{BASE_URL}/mcp",
            http_client=http_client,
        ) as (read_stream, write_stream):

            async with ClientSession(
                read_stream,
                write_stream,
            ) as session:

                await session.initialize()
                print("PASS: Authenticated MCP connection.")

                # 4. Discover tools.
                tools_result = await session.list_tools()
                tool_names = {
                    tool.name for tool in tools_result.tools
                }

                expected_tools = {
                    "search_restaurants",
                    "get_menu",
                    "add_to_cart",
                    "view_cart",
                    "preview_order",
                    "place_order",
                    "track_order",
                    "cancel_order",
                }

                if not expected_tools.issubset(tool_names):
                    raise RuntimeError(
                        f"Missing MCP tools: {expected_tools - tool_names}"
                    )

                print("PASS: All 8 MCP tools registered.")

                # 5. Verify preview_order accepts no arguments.
                preview_tool = next(
                    tool for tool in tools_result.tools
                    if tool.name == "preview_order"
                )

                properties = (
                    preview_tool.input_schema.get("properties", {})
                )

                if properties:
                    raise RuntimeError(
                        "preview_order unexpectedly accepts arguments."
                    )

                print("PASS: preview_order has no input parameters.")

                # 6. Search restaurants.
                search_result = await session.call_tool(
                    "search_restaurants",
                    {"city": "Hyderabad"},
                )

                if not print_result("Restaurant Search", search_result):
                    raise RuntimeError("Restaurant search failed.")

                search_data = get_result_data(search_result)

                print(
                    f"Restaurants found: {search_data.get('count', 0)}"
                )

                # 7. Get a filtered menu.
                menu_result = await session.call_tool(
                    "get_menu",
                    {"restaurant_id": "R058"},
                )

                if not print_result("Filtered Menu", menu_result):
                    raise RuntimeError("Menu retrieval failed.")

                menu_data = get_result_data(menu_result)
                dishes = menu_data.get("dishes", [])

                if any(
                    "peanut" in [
                        allergen.lower()
                        for allergen in dish.get("allergens", [])
                    ]
                    for dish in dishes
                ):
                    raise RuntimeError(
                        "FAIL: Peanut-containing dish in filtered menu."
                    )

                print("PASS: Peanut-containing dishes excluded.")

                # 8. Attempt to add an unsafe dish.
                unsafe_result = await session.call_tool(
                    "add_to_cart",
                    {"dish_id": "D1430", "quantity": 1},
                )

                if unsafe_result.is_error:
                    print("PASS: Unsafe dish blocked.")
                else:
                    raise RuntimeError(
                        "FAIL: Unsafe dish was added."
                    )

                # 9. Add a safe dish.
                safe_result = await session.call_tool(
                    "add_to_cart",
                    {"dish_id": "D1438", "quantity": 1},
                )

                if not print_result("Add Safe Dish", safe_result):
                    raise RuntimeError("Safe dish could not be added.")

                # 10. View cart.
                cart_result = await session.call_tool(
                    "view_cart",
                    {},
                )

                if not print_result("View Cart", cart_result):
                    raise RuntimeError("Cart retrieval failed.")

                cart_data = get_result_data(cart_result)

                if cart_data.get("item_count", 0) < 1:
                    raise RuntimeError("Cart is unexpectedly empty.")

                print("PASS: Cart contains an item.")

                # 11. Preview using saved profile address.
                preview_result = await session.call_tool(
                    "preview_order",
                    {},
                )

                if not print_result("Order Preview", preview_result):
                    raise RuntimeError("Order preview failed.")

                preview_data = get_result_data(preview_result)

                if preview_data.get("delivery_address") != TEST_ADDRESS:
                    raise RuntimeError(
                        "FAIL: Preview did not use the saved profile address."
                    )

                if not preview_data.get("confirmation_id"):
                    raise RuntimeError(
                        "Preview did not return a confirmation ID."
                    )

                print("PASS: Preview uses the saved profile address.")
                print("PASS: Confirmation ID generated.")

                print("\n================================")
                print("SAFE MCP INTEGRATION TESTS PASSED")
                print("================================")
                print("PASS: Authentication")
                print("PASS: MCP tool discovery")
                print("PASS: preview_order schema")
                print("PASS: Restaurant search")
                print("PASS: Allergen filtering")
                print("PASS: Allergen protection")
                print("PASS: Add to cart")
                print("PASS: View cart")
                print("PASS: Profile-based order preview")
                print("SKIPPED: Order placement and cancellation")


if __name__ == "__main__":
    asyncio.run(main())

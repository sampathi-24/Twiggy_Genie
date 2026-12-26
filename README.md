
# Twiggy Genie

**An AI-powered food ordering assistant built with FastAPI, Google Gemini, and the Model Context Protocol (MCP).**

Twiggy Genie helps users discover restaurants, explore menus, manage carts, and prepare food orders through a conversational AI assistant. It combines a REST API with MCP tools to connect the AI agent to food-ordering functionality.

## Live Demo

- **Live API:** https://twiggy-genie-hw9f.onrender.com
- **Swagger Documentation:** https://twiggy-genie-hw9f.onrender.com/docs
- **MCP Endpoint:** https://twiggy-genie-hw9f.onrender.com/mcp
- **GitHub Repository:** https://github.com/sampathi-24/Twiggy_Genie

## Features

- **AI food-ordering assistant:** Conversational restaurant and dish discovery using Google Gemini.
- **Restaurant search:** Search restaurants by city, cuisine, rating, and availability.
- **Menu discovery:** Retrieve restaurant menus and available dishes.
- **Cart management:** Add, update, remove, clear, and view cart items.
- **Order preview:** Review order details, totals, and delivery information before placement.
- **Order management:** Place, track, and cancel orders through authenticated API endpoints.
- **User profiles:** Manage user details and delivery addresses.
- **Dietary and allergen safeguards:** Apply dietary preferences and allergen checks when retrieving and handling menu items.
- **MCP integration:** Expose food-ordering capabilities through eight MCP tools.
- **Evaluation support:** Includes scripts for testing Gemini connectivity, MCP behavior, guardrails, and assistant performance.

## Technology Stack

| Area | Technologies |
|---|---|
| Backend | Python, FastAPI |
| AI model | Google Gemini |
| AI integration | Google GenAI SDK |
| Agent tools | Model Context Protocol (MCP) |
| Database | SQLite (local), PostgreSQL with Neon (production) |
| ORM | SQLAlchemy |
| Validation | Pydantic |
| Authentication | JWT |
| Testing | Pytest |
| Deployment | Render |
| API documentation | Swagger UI |

## Project Structure

```text
Twiggy_Genie/
├── app/
│   ├── api/              # REST API routes
│   ├── core/             # Configuration, database, security
│   ├── models/           # SQLAlchemy models
│   ├── schemas/          # Pydantic schemas
│   ├── services/         # Business logic and AI services
│   ├── main.py           # FastAPI application
│   └── mcp_server.py     # MCP server and tools
├── data/                 # Restaurant, dish, and intent datasets
├── scripts/              # Database, evaluation, and test scripts
├── tests/                # Automated tests
├── .env.example          # Environment variable template
├── .gitignore
├── requirements.txt
├── ARCHITECTURE.md
└── README.md
```

## Getting Started

### 1. Clone the repository

```bash
git clone https://github.com/sampathi-24/Twiggy_Genie.git
cd Twiggy_Genie
```

### 2. Create a virtual environment

```bash
python -m venv .venv
```

Activate it on Windows PowerShell:

```powershell
.venv\Scripts\Activate.ps1
```

### 3. Install dependencies

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### 4. Configure environment variables

Create a local `.env` file:

```powershell
Copy-Item .env.example .env
```

Configure your own environment values:

```dotenv
SECRET_KEY=your-secure-secret-key
ACCESS_TOKEN_EXPIRE_MINUTES=60
GEMINI_API_KEY=your-google-gemini-api-key
GEMINI_MODEL=your-supported-gemini-model
```

Configure the database URL and other required settings according to `.env.example`.

Get a Gemini API key from [Google AI Studio](https://aistudio.google.com/).

**Important:** Never commit `.env` files, API keys, passwords, database credentials, or other secrets to GitHub.

### 5. Initialize and seed the database

```bash
python scripts/seed_database.py
```

This creates the database tables and loads the supplied restaurant and dish data. Existing records are not inserted again when the script is rerun.

### 6. Start the application

```bash
uvicorn app.main:app --reload
```

The local application will be available at:

| Service | URL |
|---|---|
| Application | http://127.0.0.1:8000/ |
| Health check | http://127.0.0.1:8000/api/health |
| Swagger documentation | http://127.0.0.1:8000/docs |
| MCP endpoint | http://127.0.0.1:8000/mcp |

The application initializes database tables when started.

## Evaluation and Test Login

Evaluators can create their own evaluation user using the evaluation-token endpoint. No shared username or password is required.

### Create an evaluation token

Send a `POST` request to:

```text
/api/eval/token
```

Example request body:

```json
{
  "city": "Hyderabad",
  "diet": "veg",
  "allergens": ["peanut"],
  "budget": 500
}
```

Supported diet values:

- `veg`
- `jain`
- `eggetarian`
- `nonveg`

The `allergens` field accepts a list of strings. The budget must be a positive integer not exceeding 100000.

A successful response contains:

```json
{
  "access_token": "<your-access-token>",
  "token_type": "bearer"
}
```

Use the returned token as a Bearer token when accessing protected endpoints.

In Swagger UI:

1. Open `/docs`.
2. Find **Evaluation – POST /api/eval/token**.
3. Select **Try it out**.
4. Enter the request body and execute.
5. Copy the returned access token.
6. Use the Swagger **Authorize** control to provide the Bearer token for protected operations.

Each request creates a new evaluation user. The user's delivery address initially starts blank. Update the profile address through `PATCH /api/users/me` before testing order previews that require a saved delivery address.

### Regular user registration

Users can also create an account using:

```text
POST /api/auth/register
```

Registration requires an email, password, city, diet preference, and optional address, allergens, and budget.

Existing users can authenticate using:

```text
POST /api/auth/login
```

## REST API Endpoints

Authenticated endpoints require the appropriate access token.

| Method | Endpoint | Purpose |
|---|---|---|
| POST | `/api/auth/register` | Register a user |
| POST | `/api/auth/login` | Log in |
| POST | `/api/eval/token` | Generate an evaluation user token |
| GET | `/api/health` | Check application health |
| GET | `/api/restaurants/search` | Search restaurants |
| GET | `/api/restaurants/{restaurant_id}/menu` | Retrieve a restaurant menu |
| POST | `/api/cart/items` | Add an item to the cart |
| GET | `/api/cart/` | View the cart |
| PUT | `/api/cart/items/{dish_id}` | Update cart item quantity |
| DELETE | `/api/cart/items/{dish_id}` | Remove a cart item |
| DELETE | `/api/cart/` | Clear the cart |
| GET | `/api/users/me` | Retrieve the current user profile |
| PATCH | `/api/users/me` | Update the user profile/address |
| POST | `/api/genie/chat` | Chat with the AI assistant |
| POST | `/api/orders/preview` | Preview an order |
| POST | `/api/orders/place` | Place an order |
| GET | `/api/orders/{order_id}` | Track an order |
| POST | `/api/orders/{order_id}/cancel` | Cancel an order |

See `/docs` for request schemas, response models, and authentication details.

## MCP Tools

Twiggy Genie exposes eight tools through its MCP server:

1. `search_restaurants` — Search for restaurants.
2. `get_menu` — Retrieve restaurant menus.
3. `add_to_cart` — Add dishes to the cart.
4. `view_cart` — View cart contents.
5. `preview_order` — Preview an order before placement.
6. `place_order` — Place an order through the MCP server's order workflow.
7. `track_order` — Track an order.
8. `cancel_order` — Cancel an order.

### Order confirmation workflow

The Gemini agent's tool allowlist intentionally excludes `place_order`. The agent can prepare and preview an order, but placement requires explicit confirmation through the order workflow.

Additional confirmation is required for orders exceeding ₹2,000.

The backend validates confirmation ownership, expiry, and reuse to prevent unauthorized or repeated order placement.

## Safety and AI Guardrails

- Authenticated access and user-specific operations.
- Dietary preference and allergen filtering.
- Validation of menu and cart operations.
- Restaurant descriptions are treated as untrusted data rather than instructions.
- Restaurant descriptions are not exposed as instructions to the AI agent.
- User city is not invented when it has not been explicitly provided.
- Order placement requires explicit confirmation.
- Confirmation ownership, expiry, and reuse are validated.
- Orders exceeding ₹2,000 require additional confirmation.
- Users cannot access or modify another user's orders.

Important safety and business rules are enforced by backend validation rather than relying only on AI-generated responses.

## Feature Status

| Feature | Status |
|---|---|
| User registration and authentication | Implemented |
| Evaluation-token generation | Implemented |
| Restaurant search | Implemented |
| Menu retrieval | Implemented |
| Dietary and allergen filtering | Implemented |
| Cart operations | Implemented |
| Order preview | Implemented |
| Explicit order confirmation | Implemented |
| Order tracking and cancellation | Implemented |
| Gemini conversational integration | Implemented |
| MCP server and food-ordering tools | Implemented |
| Automated guardrail tests | Implemented |
| Public GitHub repository | Available |
| Cloud deployment | Live on Render |

## AI Usage Log

Google Gemini is used as the conversational AI model for understanding food-ordering requests and coordinating application functionality.

The AI integration uses MCP tools to interact with restaurant search, menu retrieval, cart operations, order previews, and order-related workflows.

AI-assisted development was used during implementation and debugging, including help with code structure, documentation, test design, and troubleshooting.

Important design decisions include:

- Treating restaurant-provided descriptions as untrusted input.
- Keeping dietary and allergen restrictions in application-side validation.
- Separating order preview from order placement.
- Requiring explicit confirmation before placing an order.
- Applying additional confirmation for orders above ₹2,000.

The application uses deterministic backend validation for important safety and business rules rather than relying only on AI-generated responses.

## Testing

Run the automated test suite:

```bash
python -m pytest -v
```

The latest local verification run passed all **11 automated tests**.

The test suite covers:

- Gemini connection.
- MCP confirmation reuse protection.
- Expired confirmation protection.
- Cross-user access protection.
- High-value order confirmation.
- Invalid authentication handling.
- Prompt-injection isolation.
- Positive order confirmation.
- Negative order confirmation.
- Natural-language order confirmation.
- Order confirmation response regression.

Additional scripts are available in `scripts/` for Gemini connectivity, MCP connection checks, guardrail validation, and assistant evaluation.

## Dataset

The `data/` directory contains restaurant, dish, and sample intent data used by the project.

The supplied dataset includes:

- 120 restaurants.
- 3,000 dishes.
- 40 sample user intents.
- Restaurant data across Bengaluru, Mumbai, Delhi, Hyderabad, Chennai, and Pune.

Refer to `data/README.md` for dataset details and usage notes.

## Future Improvements

- Improve response latency and resilience to temporary AI API failures.
- Expand automated evaluation and test coverage.
- Improve monitoring and production observability.
- Enhance conversational understanding and recommendation quality.

## Architecture

See [ARCHITECTURE.md](ARCHITECTURE.md) for the system architecture, application structure, database design, MCP integration, order workflow, security controls, and design trade-offs.

## Author

**Sampathi Varaprasad**

- GitHub: https://github.com/sampathi-24
- LinkedIn: https://www.linkedin.com/in/sampathi-varaprasad-85b5a92b

---

*Twiggy Genie is a portfolio project demonstrating AI application development, REST API design, MCP integration, database operations, and safety-conscious AI tool orchestration.*

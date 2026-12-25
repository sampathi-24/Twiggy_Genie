# Twiggy Genie 🍽️

**An AI-powered food ordering assistant built with FastAPI, Google Gemini, and the Model Context Protocol (MCP).**

Twiggy Genie helps users discover restaurants, explore menus, manage carts, and prepare food orders through a conversational AI assistant. It combines a REST API with MCP tools to connect the AI agent to food-ordering functionality.

## Features

- **AI food-ordering assistant:** Conversational restaurant and dish discovery using Google Gemini.
- **Restaurant search:** Search restaurants by city, cuisine, rating, and availability.
- **Menu discovery:** Retrieve restaurant menus and available dishes.
- **Cart management:** Add, update, remove, and view cart items.
- **Order preview:** Review order details, totals, and delivery information before placing an order.
- **Order management:** Place, track, and cancel orders through authenticated API endpoints.
- **User profiles:** Manage user details and delivery addresses.
- **Dietary and allergen safeguards:** Apply dietary preferences and allergen checks when retrieving and handling menu items.
- **MCP integration:** Expose food-ordering capabilities through MCP tools.
- **Evaluation support:** Includes scripts for testing Gemini connectivity, MCP behavior, guardrails, and assistant performance.

## Technology Stack

| Area | Technologies |
|---|---|
| Backend | Python, FastAPI |
| AI model | Google Gemini |
| AI integration | Google GenAI SDK |
| Agent tools | Model Context Protocol (MCP) |
| Database | SQLite, SQLAlchemy |
| Validation | Pydantic |
| Authentication | JWT |
| Testing | Pytest |
| API documentation | Swagger UI |

## Project Structure

```text
Twiggy_Genie/
│
├── app/
│   ├── api/              # REST API routes
│   ├── core/             # Configuration, database, security
│   ├── models/           # SQLAlchemy models
│   ├── schemas/          # Pydantic schemas
│   ├── services/         # Business logic and AI services
│   ├── main.py           # FastAPI application
│   └── mcp_server.py     # MCP server and tools
│
├── data/                 # Restaurant, dish, and intent datasets
├── scripts/              # Database, evaluation, and test scripts
├── tests/                # Automated tests
│
├── .env.example          # Environment variable template
├── .gitignore
├── requirements.txt
└── README.md
```

## Getting Started

### 1. Clone the repository

```bash
git clone https://github.com/YOUR_GITHUB_USERNAME/Twiggy_Genie.git
cd Twiggy_Genie
```

Replace `YOUR_GITHUB_USERNAME` with the GitHub account that hosts the repository.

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

Create your local `.env` file from the example:

```powershell
Copy-Item .env.example .env
```

Open `.env` and provide your own values:

```dotenv
SECRET_KEY=your-secure-secret-key
ACCESS_TOKEN_EXPIRE_MINUTES=60
GEMINI_API_KEY=your-google-gemini-api-key
GEMINI_MODEL=gemini-3.5-flash-lite
```

Get a Gemini API key from [Google AI Studio](https://aistudio.google.com/).

**Important:** Never commit your `.env` file or publish API keys, passwords, or other credentials.

### 5. Start the application

```bash
uvicorn app.main:app --reload
```

The API will be available at:

- Application: `http://127.0.0.1:8000/`
- Health check: `http://127.0.0.1:8000/health`
- Swagger documentation: `http://127.0.0.1:8000/docs`
- MCP endpoint: `http://127.0.0.1:8000/mcp`

The application creates its SQLite database tables during startup. Run the database seeding script if you need to populate the local database with the supplied dataset:

```bash
python scripts/seed_database.py
```

## REST API Endpoints

Authenticated endpoints require the appropriate access token.

| Method | Endpoint | Purpose |
|---|---|---|
| POST | `/api/auth/register` | Register a user |
| POST | `/api/auth/login` | Log in |
| POST | `/api/eval/token` | Generate an evaluation user token |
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

Twiggy Genie exposes the following tools through its MCP server:

1. `search_restaurants` — Search for restaurants.
2. `get_menu` — Retrieve restaurant menus.
3. `add_to_cart` — Add dishes to the cart.
4. `view_cart` — View cart contents.
5. `preview_order` — Preview an order before placement.
6. `place_order` — Place an order through the MCP server's order workflow.
7. `track_order` — Track an order.
8. `cancel_order` — Cancel an order.

**Order safety:** The Gemini agent's tool allowlist intentionally excludes `place_order`. The agent can prepare and preview an order, while order placement is handled through the application's explicit confirmation workflow. Additional confirmation is required for orders above ₹2,000.

## Safety and Guardrails

- User authentication and access control.
- Dietary preference and allergen filtering.
- Validation of menu and cart operations.
- Restaurant descriptions are treated as untrusted data rather than instructions.
- Restaurant descriptions are not exposed as instructions to the AI agent.
- User location or city should not be guessed when it has not been explicitly provided.
- Order placement requires explicit confirmation.
- Higher-value orders require additional confirmation.

## Testing

Run the automated test suite:

```bash
python -m pytest -v
```

Additional scripts are available in `scripts/` for Gemini connectivity, MCP connection checks, guardrail validation, and assistant evaluation.

The project has passed **9 automated tests** in its recorded local verification run. Evaluation scripts are included so the assistant can be tested against the supplied intent dataset.

## Dataset

The `data/` directory contains restaurant, dish, and sample intent data used by the project.

The supplied dataset includes:

- 120 restaurants
- 3,000 dishes
- 40 sample user intents
- Restaurant data across Bengaluru, Mumbai, Delhi, Hyderabad, Chennai, and Pune

Refer to `data/README.md` for dataset details and usage notes.

## Future Improvements

- Deploy the application to a cloud hosting platform.
- Improve response latency and resilience to temporary AI API failures.
- Expand automated evaluation and test coverage.
- Improve monitoring and production observability.

## Author

**Sampathi Varaprasad**

- GitHub: https://github.com/sampathi-24
- LinkedIn: https://www.linkedin.com/in/sampathi-varaprasad-85b5a92b

---

*Twiggy Genie is a portfolio project demonstrating AI application development, REST API design, MCP integration, database operations, and safety-conscious AI tool orchestration.*
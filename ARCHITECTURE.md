
# Twiggy Genie — System Architecture

## 1. Overview

Twiggy Genie is an AI-powered food ordering application built with FastAPI, Google Gemini, Model Context Protocol (MCP), SQLAlchemy, and SQLite.

The application allows authenticated users to discover restaurants, explore menus, manage shopping carts, preview orders, place confirmed orders, and track or cancel eligible orders.

The AI assistant uses Gemini to understand natural-language requests and interact with application capabilities through controlled tools.

## 2. Technology Stack

| Layer | Technology |
|---|---|
| Backend API | FastAPI |
| AI model | Google Gemini |
| AI integration | Google GenAI SDK |
| Tool integration | Model Context Protocol (MCP) |
| Database | SQLite |
| ORM | SQLAlchemy |
| Data validation | Pydantic |
| Authentication | JWT |
| Password security | Argon2 |
| Testing | Pytest |
| API documentation | Swagger / OpenAPI |

## 3. High-Level Architecture

```mermaid
flowchart TD
    U[User / Client] --> API[FastAPI Application]

    API --> AUTH[Authentication and JWT]
    API --> ROUTES[REST API Routers]
    API --> AGENT[Gemini AI Agent]

    AGENT --> GEMINI[Google Gemini]
    AGENT --> MCP[MCP Client / Tool Integration]

    MCP --> SERVER[MCP Server]
    SERVER --> VERIFY[JWT Token Verification]
    VERIFY --> SERVICES[Business Logic Services]

    ROUTES --> SERVICES

    SERVICES --> DIET[Diet and Allergen Validation]
    SERVICES --> ORDER[Cart and Order Processing]

    DIET --> DB[(SQLite Database)]
    ORDER --> DB
```

## 4. Application Structure

```text
Twiggy_Genie/
│
├── app/
│   ├── api/
│   │   ├── auth.py
│   │   ├── cart.py
│   │   ├── eval.py
│   │   ├── genie.py
│   │   ├── menu.py
│   │   ├── orders.py
│   │   ├── restaurants.py
│   │   └── users.py
│   │
│   ├── core/
│   │   ├── config.py
│   │   ├── database.py
│   │   ├── dependencies.py
│   │   └── security.py
│   │
│   ├── models/
│   │   ├── restaurant.py
│   │   ├── dish.py
│   │   ├── user.py
│   │   ├── cart.py
│   │   ├── order.py
│   │   ├── order_confirmation.py
│   │   └── pending_order_action.py
│   │
│   ├── schemas/
│   ├── services/
│   ├── main.py
│   └── mcp_server.py
│
├── data/
├── scripts/
├── tests/
├── .env.example
├── .gitignore
├── requirements.txt
└── README.md
```

### Main responsibilities

- `api/`: REST API endpoints and request handling.
- `core/`: Configuration, database connections, security, and dependencies.
- `models/`: SQLAlchemy database models.
- `schemas/`: Request and response validation.
- `services/`: Business logic for restaurants, menus, carts, allergens, orders, and tracking.
- `genie_agent.py`: Gemini-powered conversational agent and tool orchestration.
- `mcp_server.py`: Authenticated MCP server and food-ordering tools.
- `data/`: Restaurant, dish, and evaluation datasets.
- `scripts/`: Database seeding, evaluation, and testing utilities.
- `tests/`: Automated tests.

## 5. Database Design

Twiggy Genie uses SQLite with SQLAlchemy ORM.

### Database entities

| Entity | Responsibility |
|---|---|
| Restaurant | Restaurant details, location, cuisine, rating, and availability |
| Dish | Menu items, prices, dietary type, allergens, and preparation time |
| User | Account details, delivery address, dietary preferences, allergens, and budget |
| Cart | User's active shopping cart |
| CartItem | Dishes and quantities added to a cart |
| Order | Confirmed order, delivery address, amount, and status |
| OrderItem | Individual items belonging to an order |
| OrderConfirmation | Saved order preview, totals, and confirmation expiry |
| PendingOrderAction | Tracks a user's pending order confirmation |

### Entity relationship diagram

```mermaid
erDiagram
    RESTAURANT ||--o{ DISH : offers
    USER ||--o{ CART : owns
    CART ||--o{ CART_ITEM : contains
    DISH ||--o{ CART_ITEM : selected
    USER ||--o{ ORDER : places
    RESTAURANT ||--o{ ORDER : receives
    ORDER ||--o{ ORDER_ITEM : contains
    DISH ||--o{ ORDER_ITEM : references
    USER ||--o{ ORDER_CONFIRMATION : creates
    CART ||--o{ ORDER_CONFIRMATION : previews
    RESTAURANT ||--o{ ORDER_CONFIRMATION : selected
    USER ||--o| PENDING_ORDER_ACTION : has
    ORDER_CONFIRMATION ||--o| PENDING_ORDER_ACTION : referenced_by
```

### Important database decisions

- UUIDs are used for user, cart, order, and confirmation-related identifiers.
- Restaurant and dish records use string identifiers.
- Foreign keys maintain relationships between database entities.
- SQLite foreign-key enforcement is enabled.
- Cart items have a unique constraint on the combination of cart and dish.
- Order items preserve dish names and prices as order-time snapshots.
- Dietary restrictions and allergen lists are stored as JSON fields.
- Order confirmation records preserve the preview details and expiry information.

## 6. Gemini and MCP Integration

Gemini provides natural-language understanding and helps interpret food-ordering requests.

The MCP server exposes eight application tools:

1. `search_restaurants`
2. `get_menu`
3. `add_to_cart`
4. `view_cart`
5. `preview_order`
6. `place_order`
7. `track_order`
8. `cancel_order`

The MCP server uses a custom JWT token verifier to identify authenticated users.

### AI request flow

```mermaid
sequenceDiagram
    participant U as User
    participant A as FastAPI
    participant G as Gemini Agent
    participant M as MCP Server
    participant S as Business Services
    participant D as SQLite

    U->>A: Natural-language request
    A->>G: Process user message
    G->>G: Understand intent
    G->>M: Request appropriate tool
    M->>M: Verify authentication
    M->>S: Execute tool
    S->>D: Read or update data
    D-->>S: Return database result
    S-->>M: Return validated result
    M-->>G: Return tool result
    G-->>A: Generate response
    A-->>U: Return assistant response
```

The AI-facing tool permissions are controlled separately from the tools registered on the MCP server. Order placement follows an explicit confirmation workflow rather than being treated as an ordinary search or menu operation.

## 7. Order Confirmation Workflow

Order placement is protected by a preview-and-confirmation process.

1. The user adds dishes to their cart.
2. The application validates dietary and allergen restrictions.
3. The user requests an order preview.
4. The application calculates the subtotal, delivery fee, total amount, and estimated delivery time.
5. A confirmation record is saved with an expiry time.
6. The user must explicitly approve the order.
7. Orders above ₹2,000 require additional confirmation.
8. The order is placed only after the confirmation checks succeed.

Confirmation records include user ownership, cart details, restaurant, delivery address, item snapshots, totals, and expiry information.

## 8. Security and AI Guardrails

The application includes the following safeguards:

- JWT-based authentication.
- Password hashing using Argon2.
- Authenticated MCP tool access.
- User-specific order and cart operations.
- Dietary preference filtering.
- Allergen validation.
- Restaurant and menu content treated as untrusted data.
- Restaurant descriptions excluded from MCP search results to reduce prompt-injection exposure.
- Saved user delivery address used for order previews.
- Explicit order confirmation before placement.
- Additional confirmation for orders exceeding ₹2,000.
- Confirmation expiry and reuse protection.

Business services enforce important commerce restrictions independently of the AI's natural-language interpretation.

## 9. Design Trade-offs

### SQLite

SQLite provides a lightweight database that is simple to configure and suitable for a self-contained prototype. A production deployment with multiple concurrent users may benefit from PostgreSQL.

### SQLAlchemy ORM

SQLAlchemy separates database operations from business logic and makes database models easier to maintain.

### Gemini

Gemini provides natural-language understanding and tool-calling capabilities. The application retains control over business rules and validates operations outside the language model.

### MCP

MCP provides a standardized interface between the AI agent and application capabilities. It separates tool execution from conversational reasoning.

### Explicit order confirmation

Separating order preview from order placement reduces accidental purchases and gives users an opportunity to review totals before committing.

## 10. Current Limitations and Future Improvements

Potential improvements include:

- Production database migration to PostgreSQL.
- Cloud deployment with persistent database storage.
- Improved AI response latency and retry handling.
- More extensive automated integration tests.
- Structured monitoring and observability.
- Improved evaluation coverage and conversation-quality measurements.
- Production-grade rate limiting and operational monitoring.

---

## Author

**Sampathi Varaprasad**

- GitHub: https://github.com/sampathi-24
- LinkedIn: https://www.linkedin.com/in/sampathi-varaprasad-85b5a92b

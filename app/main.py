
from contextlib import asynccontextmanager
from urllib.parse import urlparse

from fastapi import FastAPI
from mcp.server.transport_security import TransportSecuritySettings

from app.core.config import settings
from app.core.database import Base, engine
from app.models import Restaurant, Dish, User

from app.api.auth import router as auth_router
from app.api.users import router as users_router
from app.api.eval import router as eval_router
from app.api.restaurants import router as restaurants_router
from app.api.menu import router as menu_router
from app.api.cart import router as cart_router
from app.api.orders import router as orders_router
from app.api.genie import router as genie_router

from app.mcp_server import mcp


# Create database tables.
Base.metadata.create_all(bind=engine)


# Determine the trusted public hostname from configuration.
PUBLIC_HOST = urlparse(settings.PUBLIC_BASE_URL).hostname

if not PUBLIC_HOST:
    raise ValueError("PUBLIC_BASE_URL must contain a valid hostname")


# Allow the production hostname and local development hosts.
# DNS-rebinding protection remains enabled.
mcp_transport_security = TransportSecuritySettings(
    enable_dns_rebinding_protection=True,
    allowed_hosts=[
        PUBLIC_HOST,
        f"{PUBLIC_HOST}:*",
        "localhost",
        "localhost:*",
        "127.0.0.1",
        "127.0.0.1:*",
    ],
)


# Create the MCP Streamable HTTP application.
mcp_app = mcp.streamable_http_app(
    transport_security=mcp_transport_security,
)


# Manage the MCP session manager lifecycle.
@asynccontextmanager
async def lifespan(app: FastAPI):
    async with mcp.session_manager.run():
        yield


# Create FastAPI application.
app = FastAPI(
    title=settings.APP_NAME,
    description="AI-powered food ordering platform with MCP integration.",
    version="1.0.0",
    lifespan=lifespan,
)


# Register REST API routers.
app.include_router(auth_router)
app.include_router(users_router)
app.include_router(eval_router)
app.include_router(restaurants_router)
app.include_router(menu_router)
app.include_router(cart_router)
app.include_router(orders_router)
app.include_router(genie_router)


@app.get("/")
def home():
    return {
        "message": "Welcome to Twiggy Genie API!",
        "status": "running",
        "mcp_endpoint": "/mcp",
    }


@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "database": "connected",
        "mcp": "configured",
    }


# Mount MCP last so existing FastAPI routes remain accessible.
app.mount("/", mcp_app)

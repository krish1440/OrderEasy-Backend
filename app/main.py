import asyncio
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse
from starlette.middleware.sessions import SessionMiddleware
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import SECRET_KEY
from app.core.logger import get_logger
from app.core.docs_ui import get_api_portal_html
from app.core.scheduler import self_ping_task

# Routers
from app.auth.routes import router as auth_router
from app.orders.routes import router as orders_router
from app.deliveries.routes import router as deliveries_router
from app.analytics.routes import router as analytics_router
from app.admin.routes import router as admin_router
from app.analytics.forecasting import router as forecast_router
from app.exports.routes import router as export_router
from app.analytics.rfm import router as rfm_router
from app.analytics.advanced_routes import router as advanced_analytics_router
from app.upload.routes import router as upload_router

logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: spawn background task for 14-minute self-ping loop
    task = asyncio.create_task(self_ping_task())
    yield
    # Shutdown: cancel task cleanly
    task.cancel()
    try:
        await task
    except asyncio.CancelledError:
        pass


# -------------------------------------------------
# App Initialization
# -------------------------------------------------
app = FastAPI(
    title="OrderEasy Analytics",
    description="Enterprise Order & Business Intelligence Platform",
    version="2.4.1",
    redoc_url=None,
    lifespan=lifespan
)

# -------------------------------------------------
# CORS Middleware (Frontend Access)
# -------------------------------------------------
# Must exactly match the browser's "Origin" header
import os

# Determine if running in production (Render)
is_production = os.getenv("RENDER") or False

# Must exactly match the browser's "Origin" header
origins = [
    "http://localhost:3000",
    "http://127.0.0.1:3000",
    "http://localhost:5173",
    "http://127.0.0.1:5173",
    "http://localhost:5174",
    "http://127.0.0.1:5174",
    "https://order-easy-blond.vercel.app",
    "https://order-easy-blond.vercel.app/",
]

cors_kwargs = {
    "allow_origins": origins,
    "allow_credentials": True,
    "allow_methods": ["*"],
    "allow_headers": ["*"],
}

# Allow local IP connections (e.g. 192.168.x.x for mobile testing) only in development
if not is_production:
    cors_kwargs["allow_origin_regex"] = r"^http://(localhost|127\.0\.0\.1|192\.168\.\d+\.\d+|10\.\d+\.\d+\.\d+)(:\d+)?$"

app.add_middleware(CORSMiddleware, **cors_kwargs)

# -------------------------------------------------
# Session Middleware
# -------------------------------------------------
app.add_middleware(
    SessionMiddleware,
    secret_key=SECRET_KEY,
    same_site="none" if is_production else "lax",
    https_only=True if is_production else False  # set True in production with HTTPS
)

# -------------------------------------------------
# Router Registration
# -------------------------------------------------
app.include_router(auth_router, prefix="/auth", tags=["Authentication"])
app.include_router(orders_router, prefix="/orders", tags=["Orders"])
app.include_router(deliveries_router, prefix="/deliveries", tags=["Deliveries"])
app.include_router(analytics_router, prefix="/analytics", tags=["Analytics"])
app.include_router(admin_router, prefix="/admin", tags=["Admin"])
app.include_router(forecast_router, prefix="/analytics", tags=["Forecasting"])
app.include_router(export_router, prefix="/exports", tags=["Exports"])
app.include_router(rfm_router, prefix="/analytics", tags=["RFM Analysis"])
app.include_router(
    advanced_analytics_router,
    prefix="/analytics",
    tags=["Advanced Analytics"]
)
app.include_router(upload_router, prefix="/upload", tags=["Uploads"])


# ------------------------------------------------
# Root & Health Check
# -------------------------------------------------
@app.get("/", response_class=HTMLResponse)
def root(request: Request, format: str = None):
    # If client specifically requests JSON format or header
    accept_header = request.headers.get("accept", "")
    if format == "json" or "application/json" in accept_header and "text/html" not in accept_header:
        return {
            "status": "online",
            "message": "OrderEasy Analytics Backend is Live 🚀"
        }
    
    return HTMLResponse(content=get_api_portal_html(), status_code=200)

@app.get("/health")
def health_check():
    return {
        "status": "ok",
        "service": "OrderEasy Analytics Backend"
    }

@app.get("/ping")
def ping_check():
    return {
        "status": "alive",
        "message": "Keep-alive ping received",
        "service": "OrderEasy Analytics Backend"
    }

logger.info("OrderEasy Analytics backend initialized")

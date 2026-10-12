from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware

from core.config import settings
from core.database import init_db, close_db
from api import routes_transactions, routes_alerts, routes_models, routes_compliance


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    yield
    await close_db()


app = FastAPI(
    title="SentinelAML API",
    version="1.3.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_middleware(GZipMiddleware, minimum_size=1000)

app.include_router(routes_transactions.router, prefix="/api/v1", tags=["transactions"])
app.include_router(routes_alerts.router, prefix="/api/v1", tags=["alerts"])
app.include_router(routes_models.router, prefix="/api/v1", tags=["models"])
app.include_router(routes_compliance.router, prefix="/api/v1", tags=["compliance"])


@app.get("/health")
async def health_check():
    return {"status": "healthy", "version": settings.APP_VERSION}
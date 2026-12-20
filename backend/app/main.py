
import logging
import time
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, HTTPException, status
from sqlalchemy import text

from .database import engine

from .api.customers import router as customers_router
from .api.products import router as products_router
from .api.orders import router as orders_router
from .api.auth import router as auth_router

from .core.logging_config import setup_logging, get_logger


setup_logging()
logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Starting BizOps Platform...")

    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))

        logger.info("Database connection verified.")

    except Exception:
        logger.exception("Database connection failed during startup.")
        raise

    logger.info("BizOps Platform started successfully.")

    yield

    logger.info("Shutting down BizOps Platform...")
    engine.dispose()
    logger.info("Application shutdown complete.")


app = FastAPI(
    title="BizOps Platform",
    description="Cloud-native Business Management Platform",
    version="1.0.0",
    lifespan=lifespan
)


@app.middleware("http")
async def log_requests(request: Request, call_next):
    start_time = time.perf_counter()

    try:
        response = await call_next(request)

        duration = time.perf_counter() - start_time

        logger.info(
            "%s %s | Status: %s | Duration: %.3fs",
            request.method,
            request.url.path,
            response.status_code,
            duration
        )

        return response

    except Exception:
        duration = time.perf_counter() - start_time

        logger.exception(
            "%s %s | Request failed | Duration: %.3fs",
            request.method,
            request.url.path,
            duration
        )

        raise


app.include_router(customers_router)
app.include_router(products_router)
app.include_router(orders_router)
app.include_router(auth_router)


@app.get("/")
def home():
    return {
        "message": "Welcome to BizOps Platform",
        "status": "running"
    }


@app.get("/health")
def health_check():
    return {"status": "healthy"}


@app.get("/health/database")
def database_health():
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))

        return {"database": "connected"}

    except Exception:
        logger.exception("Database health check failed.")

        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database is currently unavailable."
        ) from None

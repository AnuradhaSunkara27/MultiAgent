import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.config import settings
from app.api.routes import router
from app.database.connection import test_connection, get_engine
from app.database.seed import seed_database

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s"
)
logger = logging.getLogger("multi_agent_nl_sql")


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Initializing Multi-Agent NL to SQL Analytics System...")
    # Verify database connection and seed if necessary
    try:
        conn_test = test_connection()
        logger.info(f"Database connection status: {conn_test}")
        # Auto-seed if database is empty
        seed_database(reset=False)
    except Exception as e:
        logger.warning(f"Database startup check warning: {e}")
    yield
    logger.info("Shutting down Multi-Agent NL to SQL Analytics System.")


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="Production-style Multi-Agent Natural Language to SQL Analytics System for E-Commerce Data",
    lifespan=lifespan,
)

# CORS Middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router)


@app.get("/")
def root():
    return {
        "app": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "docs": "/docs",
        "health": "/health",
    }

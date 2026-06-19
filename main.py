import structlog
from contextlib import asynccontextmanager

import redis
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware

from api.core.db import create_db_and_tables, redis_pool
from api.core.exceptions import register_exception_handlers

# import redis
from api.core.logging import setup_logging
from api.core.middlewares import register_middleware
from api.modules.auth.routes import router as auth_routes
from api.modules.user.routes import router as user_routes
from api.modules.wallet.routes import router as wallet_routes
from api.modules.transactions.routes import router as transaction_routes

setup_logging()
logger = structlog.get_logger()


@asynccontextmanager
async def lifespan(app: FastAPI):
    print("Initializing services...")
    app.state.redis_available = None
    setup_logging()

    try:
        r = redis.Redis(connection_pool=redis_pool)
        r.ping()
        logger.info("Redis connected")
        app.state.redis_available = True
    except Exception as e:
        logger.warning("Redis unavailable at startup: ", reason=e)

    create_db_and_tables()
    # app.state.redis = redis.Redis(connection_pool=redis_pool)

    yield

    # Shutdown
    if app.state.redis_available:
        redis_pool.disconnect()
        app.state.redis_available = None
    logger.info("Shutdown complete")


app = FastAPI(lifespan=lifespan, title="Apex Pay API", version="0.1.0")

origins = [
    "http://localhost:5173",
]


register_exception_handlers(app)
register_middleware(app)

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(user_routes, prefix="/api/v1")
app.include_router(auth_routes, prefix="/api/v1")
app.include_router(wallet_routes, prefix="/api/v1")
app.include_router(transaction_routes, prefix="/api/v1")


@app.get("/")
async def root(request: Request):
    return {"message": "Hello I am GROOT!"}

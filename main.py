from contextlib import asynccontextmanager
import logging
from fastapi import FastAPI
import redis
# import redis


from api.core.db import create_db_and_tables, redis_pool

from api.modules.user.routes import router as user_routes
from api.modules.auth.routes import router as auth_routes
from api.modules.wallet.routes import router as wallet_routes


logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    print("Initializing services...")
    app.state.redis_available = None

    try:
        r = redis.Redis(connection_pool=redis_pool)
        r.ping()
        logger.info("Redis connected")
        app.state.redis_available = True
    except Exception as e:
        logger.warning("Redis unavailable at startup %s - continuing without cache", e)

    create_db_and_tables()
    # app.state.redis = redis.Redis(connection_pool=redis_pool)

    yield

    # Shutdown
    if app.state.redis_available:
        redis_pool.disconnect()
    logger.info("Shutdown complete")


app = FastAPI(lifespan=lifespan)
app.include_router(user_routes)
app.include_router(auth_routes)
app.include_router(wallet_routes)


@app.get("/")
async def root():
    return {"message": "Hello I am GROOT!"}

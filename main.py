from contextlib import asynccontextmanager
from fastapi import FastAPI
from api.core.db import create_db_and_tables

# from .dependencies import get_query_token, get_token_header
# from .internal import admin
from api.modules.user.routes import router as user_routes
from api.modules.auth.routes import router as auth_routes

@asynccontextmanager
async def lifespan(app):
    print("Initializing services...")

    create_db_and_tables()
    yield
    print("Closing DB Connection")
    # app.state.db.close()

app = FastAPI(lifespan=lifespan)

# @asynccontextmanager
# async def lifespan(app: FastAPI):
#     try:
#         app.state.db = create_db_and_tables()
#         yield
#         app.state.db.close()
#     except Exception as e:
#         print(e)
#         pass
#     finally:
#         app.state.db.close()


app = FastAPI(lifespan=lifespan)
app.include_router(user_routes)
app.include_router(auth_routes)

# app.include_router(
#     admin.router,
#     prefix="/admin",
#     tags=["admin"],
#     dependencies=[Depends(get_token_header)],
#     responses={418: {"description": "I'm a teapot"}},
# )


@app.get("/")
async def root():
    return {"message": "Hello I am GROOT!"}

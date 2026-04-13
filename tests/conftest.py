import pytest
from httpx import ASGITransport, AsyncClient
from sqlmodel import SQLModel, create_engine, Session
from api.main import app
from api.core.db import get_session
from api.core.config import settings as st

# TEST_DATABASE_URL = "sqlite+aiosqlite:///./test.db"
TEST_DATABASE_URL = f"postgresql://{st.database_username}:{st.database_password}@{st.database_hostname}/{st.test_db_name}"


@pytest.fixture(name="session")
async def session_fixture():
    # Setup: Create tables in testDB
    engine = create_engine(TEST_DATABASE_URL)
    SQLModel.metadata.create_all(engine)

    # Provide the session
    with Session(engine) as session:
        yield session

    # Teardown: Drop the tables after the test is done
    # async with engine.begin() as conn:
    SQLModel.metadata.drop_all(engine)


@pytest.fixture(name="client")
async def client_fixture(session):
    # Dependency Override: Tell FastAPI to use our test session
    def get_session_override():
        return session

    app.dependency_overrides[get_session] = get_session_override

    # Create the AsyncClient
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as ac:
        yield ac

    # Clear overrides after test
    app.dependency_overrides.clear()

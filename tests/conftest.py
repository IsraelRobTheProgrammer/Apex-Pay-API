import pytest
from httpx import ASGITransport, AsyncClient
from sqlmodel import SQLModel, create_engine, Session
from api.main import app
from api.core.dependencies import get_current_user
from api.core.db import get_session
from api.core.config import settings as st
from api.modules.user.models import User
from api.modules.wallet.models import Wallet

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
async def client_fixture(session, active_user):
    # Dependency Override: Tell FastAPI to use our test session
    def get_session_override():
        return session

    def mock_get_current_user():
        return active_user

    app.dependency_overrides[get_session] = get_session_override
    app.dependency_overrides[get_current_user] = mock_get_current_user

    # Create the AsyncClient
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as ac:
        yield ac

    # Clear overrides after test
    app.dependency_overrides.clear()


@pytest.fixture(name="active_user")
async def active_user_with_wallet(session):
    auth_user = User(
        email="auth_user@gmail.com",
        hashed_password="auth_user_password",
        is_active=True,
    )

    session.add(auth_user)
    session.commit()

    new_wallet = Wallet(user_id=auth_user.id)
    session.add(new_wallet)
    session.commit()

    return auth_user


@pytest.fixture(name="active_receiver")
async def active_reciever_with_wallet(session):
    auth_user = User(
        email="receiver_auth_user@gmail.com",
        hashed_password="auth_user_password",
        is_active=True,
    )

    session.add(auth_user)
    session.commit()

    new_wallet = Wallet(user_id=auth_user.id)
    session.add(new_wallet)
    session.commit()

    return auth_user


@pytest.fixture(name="non_active_user")
async def non_active_user_with_wallet(session):
    auth_user = User(
        email="non_active_user@gmail.com",
        hashed_password="auth_user_password",
        is_active=False,
    )

    session.add(auth_user)
    session.commit()

    new_wallet = Wallet(user_id=auth_user.id)
    session.add(new_wallet)
    session.commit()

    return auth_user

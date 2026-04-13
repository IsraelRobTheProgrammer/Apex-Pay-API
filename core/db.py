from sqlalchemy import create_engine
from sqlmodel import SQLModel, Session
from api.core.config import settings as st

sqlite_file_name = "database.db"
sqlite_url = f"sqlite:///{sqlite_file_name}"

SQL_ALCHEMY_DATABASE_URL = f"postgresql+pyscopg2://{st.database_username}:{st.database_password}@{st.database_hostname}/{st.database_name}"


connect_args = {"check_same_thread": False}
engine = create_engine(
    SQL_ALCHEMY_DATABASE_URL,
    echo=True,
)


def create_db_and_tables():
    SQLModel.metadata.create_all(engine)


def get_session():
    with Session(engine) as session:
        yield session

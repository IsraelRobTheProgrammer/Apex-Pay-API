from uuid import UUID, uuid4
from sqlmodel import SQLModel, Field, Relationship
from datetime import datetime, timezone


from typing import TYPE_CHECKING


if TYPE_CHECKING:
    from wallet.models import Wallet, UserVirtualAccount


class User(SQLModel, table=True):
    id: UUID = Field(default_factory=uuid4, primary_key=True)
    firstname: str
    lastname: str
    email: str = Field(unique=True, index=True)
    hashed_password: str
    is_active: bool = False
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    hashed_refresh_token: str = ""

    wallet: "Wallet" = Relationship(back_populates="user")
    virtual_acct: "UserVirtualAccount" = Relationship(back_populates="user")

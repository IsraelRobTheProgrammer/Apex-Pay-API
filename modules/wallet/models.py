from uuid import UUID, uuid4
from sqlalchemy import Column, Numeric, CheckConstraint
from sqlmodel import SQLModel, Field, Relationship
from datetime import datetime, timezone

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from user.models import User


class Wallet(SQLModel, table=True):
    __table_args__ = (
        CheckConstraint("balance >=0", name="min_balance_check"),
        CheckConstraint("currency ~ '^[A-Z]{3}$'", name="valid_currency_code"),
    )
    id: UUID = Field(default_factory=uuid4, primary_key=True)
    user_id: UUID = Field(foreign_key="user.id", unique=True)
    balance: float = Field(default=0.0, sa_column=Column(Numeric(20, 2)))
    currency: str = Field(default="NGN", max_length=3)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    user: "User" = Relationship(back_populates="wallet")

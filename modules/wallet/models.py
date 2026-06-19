from enum import Enum
from uuid import UUID, uuid4
from sqlalchemy import Column, Numeric, CheckConstraint
from sqlmodel import SQLModel, Field, Relationship
from datetime import datetime, timezone

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from user.models import User


class SupportedCurrency(str, Enum):
    NGN = "NGN"
    USD = "USD"
    CAD = "CAD"


class Wallet(SQLModel, table=True):
    __table_args__ = (
        CheckConstraint("balance >=0", name="min_balance_check"),
        CheckConstraint("currency ~ '^[A-Z]{3}$'", name="valid_currency_code"),
    )
    id: UUID = Field(default_factory=uuid4, primary_key=True)
    user_id: UUID = Field(foreign_key="user.id", unique=True)
    balance: float = Field(default=0.0, sa_column=Column(Numeric(20, 2)))
    currency: SupportedCurrency = Field(max_length=3)
    provider_wallet_id: str | None = None
    address: str | None = Field(max_length=10, default=None)
    
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    user: "User" = Relationship(back_populates="wallet")
    virtual_acct: "UserVirtualAccount" = Relationship(back_populates="wallet")


class UserVirtualAccount(SQLModel, table=True):
    id: UUID = Field(default_factory=uuid4, primary_key=True)
    user_id: UUID = Field(foreign_key="user.id", unique=True)
    wallet_id: UUID = Field(foreign_key="wallet.id", unique=True)
    currency: SupportedCurrency = Field(default="NGN", max_length=3)
    status: str
    va_id: str
    bank_name: str
    bank_account_number: str
    bank_routing_number: str
    bank_beneficiary_name: str

    user: "User" = Relationship(back_populates="virtual_acct")
    wallet: "Wallet" = Relationship(back_populates="virtual_acct")

    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

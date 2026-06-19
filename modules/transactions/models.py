from enum import Enum
from uuid import UUID, uuid4
from sqlalchemy import CheckConstraint, Column, Index, Numeric
from sqlmodel import SQLModel, Field, JSON
from datetime import datetime, timezone
from typing_extensions import TypedDict


class TransactionType(str, Enum):
    CREDIT = "credit"
    WITHDRAWAL = "withdrawal"
    DEBIT = "debit"


class TransactionStatus(str, Enum):
    PENDING = "pending"
    SUCCESS = "success"
    FAILED = "failed"


class TransactionMetadata(TypedDict):
    direction: str
    counterparty_user_id: UUID
    counterparty_email: str
    transfer_reference: str


class TransactionMethod(str, Enum):
    WALLET = "wallet"
    CARD = "card"


class Transactions(SQLModel, table=True):
    __table_args__ = (
        Index("ix_transaction_wallet", "wallet_id", "created_at"),
        # Index("ix_transaction_receiver_created", "receiver_wallet_id", "created_at"),
        CheckConstraint("amount > 0", name="positive_amount_check"),
        CheckConstraint(
            "(transaction_type = 'TRANSFER' AND user_id IS NOT NULL AND wallet_id IS NOT NULL) OR "
            "(transaction_type IN ('DEPOSIT', 'WITHDRAWAL'))",
            name="transfer_identity_check",
        ),
    )

    id: UUID = Field(default_factory=uuid4, primary_key=True)
    user_id: UUID = Field(default=None)
    wallet_id: UUID | None = Field(default=None, foreign_key="wallet.id")
    # receiver_wallet_id: UUID | None = Field(default=None, foreign_key="wallet.id")
    amount: float = Field(sa_column=Column(Numeric(20, 2)))
    transaction_type: TransactionType = Field(index=True)
    currency: str
    tx_method: TransactionMethod = Field(index=True)
    tx_metadata: TransactionMetadata = Field(default={}, sa_type=JSON)
    remark: str | None = Field(default=None, nullable=True)
    reference: str = Field(unique=True, index=True, nullable=False)
    status: TransactionStatus = Field(default="pending", index=True)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

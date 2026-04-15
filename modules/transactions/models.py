from enum import Enum
from uuid import UUID, uuid4
from sqlalchemy import CheckConstraint, Column, Index, Numeric
from sqlmodel import SQLModel, Field
from datetime import datetime, timezone


class TransactionType(str, Enum):
    DEPOSIT = "deposit"
    WITHDRAWAL = "withdrawal"
    TRANSFER = "transfer"


class TransactionStatus(str, Enum):
    PENDING = "pending"
    SUCCESS = "success"
    FAILED = "failed"


class Transactions(SQLModel, table=True):
    __table_args__ = (
        Index("ix_transaction_sender_created", "sender_wallet_id", "created_at"),
        Index("ix_transaction_receiver_created", "receiver_wallet_id", "created_at"),
        CheckConstraint("amount > 0", name="positive_amount_check"),
        CheckConstraint(
            "(transaction_type = 'TRANSFER' AND sender_wallet_id IS NOT NULL AND receiver_wallet_id IS NOT NULL) OR "
            "(transaction_type IN ('DEPOSIT', 'WITHDRAWAL'))",
            name="transfer_identity_check",
        ),
    )

    id: UUID = Field(default_factory=uuid4, primary_key=True)
    sender_wallet_id: UUID | None = Field(default=None, foreign_key="wallet.id")
    receiver_wallet_id: UUID | None = Field(default=None, foreign_key="wallet.id")
    amount: float = Field(sa_column=Column(Numeric(20, 2)))
    transaction_type: TransactionType = Field(index=True)
    reference: str = Field(unique=True, index=True, nullable=False)
    status: TransactionStatus = Field(default="pending", index=True)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

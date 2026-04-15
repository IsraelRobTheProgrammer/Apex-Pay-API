from decimal import Decimal
from uuid import uuid4, UUID

from fastapi import HTTPException, status
from sqlalchemy.orm import selectinload
from sqlmodel import Session, select

from api.modules.transactions.models import (
    Transactions,
    TransactionType,
    TransactionStatus,
)
from api.modules.user.models import User
from api.modules.wallet.models import Wallet


class WalletService:
    @staticmethod
    async def transfer_money(
        session: Session, sender_id: UUID, receiver_email: str, amount: Decimal
    ):
        if amount <= 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Amount must be positive",
            )

        # 1. Fetch Receiver
        receiver_stmt = select(User).where(User.email == receiver_email)
        receiver = session.exec(receiver_stmt).first()
        if not receiver:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Receiver not found"
            )

        # 2. START ATOMIC TRANSACTION WITH LOCKING
        # We use 'with_for_update()' to lock these rows in the DB
        # so no other process can touch them until we are done.
        try:
            sender_wallet = session.exec(
                select(Wallet).where(Wallet.user_id == sender_id).with_for_update()
            ).one()

            receiver_wallet = session.exec(
                select(Wallet).where(Wallet.user_id == receiver.id).with_for_update()
            ).one()

            # 3. Validation
            if sender_wallet.balance < amount:
                raise HTTPException(status_code=400, detail="Insufficient funds")

            # 4. Perform the Math
            sender_wallet.balance -= amount  # type: ignore
            receiver_wallet.balance += amount  # type: ignore

            # 5. Create Ledger Entry
            txn = Transactions(
                sender_wallet_id=sender_wallet.id,
                receiver_wallet_id=receiver_wallet.id,
                amount=amount,  # type: ignore
                transaction_type=TransactionType.TRANSFER,
                status=TransactionStatus.SUCCESS,
                reference=f"TXN-{uuid4().hex[:8].upper()}",
            )

            session.add(sender_wallet)
            session.add(receiver_wallet)
            session.add(txn)

            # 6. Commit all changes at once
            session.commit()
            return sender_wallet.balance

        except Exception as e:
            session.rollback()  # If anything fails, undo everything!
            raise e

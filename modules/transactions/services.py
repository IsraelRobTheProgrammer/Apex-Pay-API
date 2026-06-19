from uuid import UUID

from fastapi import HTTPException, status
from sqlmodel import Session, select, or_

from api.modules.transactions.models import Transactions
from api.modules.user.models import User


class TransactionService:
    @staticmethod
    async def fetch_all(session: Session, user_id: UUID):
        user = session.get(User, user_id)

        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found",
            )

        user_wallet_id = user.wallet.id

        statement = select(Transactions).where(
            or_(
                Transactions.sender_wallet_id == user_wallet_id,
                Transactions.receiver_wallet_id == user_wallet_id,
            )
        )
        results = session.exec(statement).all()

        return results

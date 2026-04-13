from sqlmodel import Session, select
from fastapi import HTTPException, status
from api.modules.user.models import User
from api.modules.wallet.models import Wallet
from api.core.security import hash_pswd


class Auth:
    @staticmethod
    async def register_user(session: Session, email: str, password: str) -> User:
        statement = select(User).where(User.email == email)
        if session.exec(statement).first():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Email already registered",
            )

        new_user = User(
            email=email, hashed_password=hash_pswd(password), is_active=False
        )

        session.add(new_user)
        session.commit()
        session.refresh(new_user)

        new_wallet = Wallet(user_id=new_user.id)
        session.add(new_wallet)
        session.commit()

        return new_user

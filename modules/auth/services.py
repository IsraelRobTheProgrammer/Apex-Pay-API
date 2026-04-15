from fastapi import BackgroundTasks, HTTPException, status
from redis import Redis
from sqlmodel import Session, select

from api.core.security import generate_verification_token, hash_pswd, verify_pswd
from api.modules.user.models import User
from api.modules.wallet.models import Wallet
from api.utils.emails import EmailUtil


class Auth:
    @staticmethod
    async def register_user(
        session: Session,
        email: str,
        password: str,
        background_tasks: BackgroundTasks,
        redis_client: Redis,
    ) -> User:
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

        token = generate_verification_token()
        # Store token in Redis with a 24-hour expiration
        redis_client.setex(f"verify:{token}", 86400, email)

        # Simulating sending email

        EmailUtil.send_verification_email(email, token)

        # background_tasks.add_task(EmailUtil.send_verification_email, email, token)
        return new_user

    @staticmethod
    async def verify_email(token: str, session: Session, redis_client: Redis):
        email = redis_client.get(f"verify:{token}")

        if not email:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid or expired token,",
            )

        statement = select(User).where(User.email == email)
        user = session.exec(statement).first()

        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="User not found"
            )

        user.is_active = True
        session.add(user)
        session.commit()

        redis_client.delete(f"verify:{token}")

        return {"message": "Email verified successfully"}

    @staticmethod
    async def login(email: str, password: str, session: Session):
        statement = select(User).where(User.email == email)
        user = session.exec(statement).first()

        if not user:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST, detail="Incorrect credentials"
            )

        check_password = verify_pswd(password, user.hashed_password)

        if not check_password:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST, detail="Incorrect Credentials"
            )

        if not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST, detail="Account not verified"
            )

        return user

from fastapi import BackgroundTasks, HTTPException, status
from fastapi.responses import JSONResponse
from psycopg2 import DataError
from redis import Redis
from sqlmodel import Session, select
from jose import JWTError, jwt
from api.core.config import settings as st
from api.core.security import (
    create_access_token,
    create_refresh_token,
    generate_verification_token,
    hash_pswd,
    hash_refresh_token,
    verify_pswd,
    verify_refresh_token,
)
from api.modules.user.models import User
# from api.modules.wallet.models import Wallet
from api.utils.emails import EmailUtil


class Auth:
    @staticmethod
    async def register_user(
        session: Session,
        email: str,
        firstname: str,
        lastname: str,
        password: str,
        background_tasks: BackgroundTasks,
        redis_client: Redis,
    ) -> User:
        try:
            statement = select(User).where(User.email == email)
            if session.exec(statement).first():
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Email already registered",
                )

            new_user = User(
                email=email,
                firstname=firstname,
                lastname=lastname,
                hashed_password=hash_pswd(password),
                is_active=False,
            )

            session.add(new_user)
            session.commit()
            session.refresh(new_user)

            # new_wallet = Wallet(user_id=new_user.id)
            # session.add(new_wallet)
            # session.commit()

            token = generate_verification_token()
            # Store token in Redis with a 24-hour expiration
            redis_client.setex(f"verify:{token}", 86400, email)

            EmailUtil.send_verification_email(email, token)

            # background_tasks.add_task(EmailUtil.send_verification_email, email, token)
            return new_user
        except HTTPException:
            session.rollback()
            raise

        except Exception as exc:
            session.rollback()
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Unexpected error while creating the wallet.",
            ) from exc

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
        # 1. Validate credentials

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

        # 2. Generate tokens
        access_token = create_access_token(user.id)
        refresh_token = create_refresh_token(user.id)

        # 3. Hash the refresh token and store it
        hashed_refresh_token = hash_refresh_token(refresh_token)
        user.hashed_refresh_token = hashed_refresh_token

        session.add(user)
        session.commit()

        user_details = {
            "id": str(user.id),
            "is_active": user.is_active,
        }

        # 4. Craft response with the tokens
        content = {
            "access_token": access_token,
            "token_type": "bearer",
            "user": user_details,
        }
        response = JSONResponse(content=content)
        response.set_cookie(
            key="refresh_token",
            value=refresh_token,
            httponly=True,
            secure=True,  # Only send over HTTPS
            samesite="strict",
        )

        return response

    @staticmethod
    async def rotate_tokens(refresh_token: str, session: Session):
        # 1. Some safety checks
        credentials_exception = HTTPException(
            status_code=403,
            detail="Could not validate credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )

        # decode the token received
        try:
            print(st.jwt_secret_key, "st", refresh_token)
            payload = jwt.decode(
                refresh_token, st.jwt_secret_key, algorithms=[st.algorithm]
            )
            user_id = payload.get("sub")
            if user_id is None:
                raise credentials_exception

        except JWTError as err:
            print("In refresh JWTError", err)
            raise credentials_exception

        try:
            user = session.get(User, user_id)

            if not user:
                raise credentials_exception
        except DataError as err:
            raise credentials_exception

        if not user.is_active:
            credentials_exception.detail = "Account not verified"
            raise credentials_exception

        # verify refresh_token
        check_token = verify_refresh_token(refresh_token, user.hashed_refresh_token)

        if not check_token:
            raise credentials_exception

        # 2. Generate tokens
        access_token = create_access_token(user_id)
        refresh_token = create_refresh_token(user_id)

        # 3. Hashed our new refresh tokens and store it
        hashed_refresh_token = hash_refresh_token(refresh_token)
        user.hashed_refresh_token = hashed_refresh_token

        session.add(user)
        session.commit()

        # 4. Craft response with the tokens
        content = {"access_token": access_token, "token_type": "bearer"}

        response = JSONResponse(content=content)
        response.set_cookie(
            key="refresh_token",
            value=refresh_token,
            httponly=True,
            secure=True,  # Only send over HTTPS
            samesite="strict",
        )
        return response

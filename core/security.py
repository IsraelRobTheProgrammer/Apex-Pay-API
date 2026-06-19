from datetime import datetime, timedelta, timezone
from typing import Any
from jose import jwt
from passlib.context import CryptContext
from api.core.config import settings as st
import secrets


pswd_context = CryptContext(schemes=["argon2"], deprecated="auto")


def generate_verification_token() -> str:
    return secrets.token_urlsafe(32)


def hash_pswd(password: str) -> str:
    return pswd_context.hash(password)


def hash_refresh_token(refresh_token: str) -> str:
    return pswd_context.hash(refresh_token)


def verify_pswd(plain_password: str, hashed_password: str) -> bool:
    return pswd_context.verify(plain_password, hashed_password)


def verify_refresh_token(plain_token: str, hashed_token: str) -> bool:
    return pswd_context.verify(plain_token, hashed_token)


def create_token(subject: str | Any, expires_delta: timedelta, token_type: str):
    expire = datetime.now(timezone.utc) + expires_delta
    to_encode = {"exp": expire, "sub": str(subject), "type": token_type}
    return jwt.encode(to_encode, st.jwt_secret_key, algorithm=st.algorithm)


def create_access_token(subject: str | Any) -> str:
    return create_token(
        subject, timedelta(minutes=st.access_token_expire_minutes), "access"
    )


def create_refresh_token(subject: str | Any) -> str:
    return create_token(
        subject, timedelta(days=st.refresh_token_expire_days), "refresh"
    )

import logging
from typing import Annotated

from fastapi import Depends, HTTPException, Request, status
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError, jwt
from redis import Redis
from sqlmodel import Session

from api.core.config import settings as st
from api.core.db import get_session, redis_pool
from api.modules.user.models import User

logger = logging.getLogger(__name__)


oauth2_scheme = OAuth2PasswordBearer(tokenUrl="auth/login")


async def get_current_user(session: "SessionDep", token: str = Depends(oauth2_scheme)):
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )

    try:
        payload = jwt.decode(token, st.jwt_secret_key, algorithms=[st.algorithm])
        user_id = payload.get("sub")
        if user_id is None:
            raise credentials_exception

    except JWTError:
        raise credentials_exception

    user = session.get(User, user_id)
    if not user:
        raise credentials_exception

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Inactive user. Please verify email.",
        )

    return user


async def get_redis(request: Request):
    # if request.app.state.redis_available is None:
    #     return None
    try:
        return Redis(connection_pool=redis_pool)
    except Exception:
        return None


SessionDep = Annotated[Session, Depends(get_session)]
RedisDep = Annotated[Redis, Depends(get_redis)]
CurrentUserDep = Annotated[User, Depends(get_current_user)]

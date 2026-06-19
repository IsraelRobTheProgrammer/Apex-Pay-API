from sqlmodel import Session
from api.modules.user.models import User
from jose import JWTError, jwt
from fastapi import HTTPException, Request, status

# from psycopg2.errors import DataError, InvalidTextRepresentation
from sqlalchemy.exc import DataError
from api.core.config import settings as st


class UserService:
    @staticmethod
    async def fetch_user(bearer_token: str, session: Session):
        # decode the token received
        token = bearer_token.split(" ")[1]

        print(token, "undecoded token")

        credentials_exception = HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Could not validate credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )

        try:
            payload = jwt.decode(token, st.jwt_secret_key, algorithms=[st.algorithm])
            print(payload, "payload")
            user_id = payload.get("sub")
            print(user_id, type(user_id), "user_id gotten")
            if user_id is None:
                raise credentials_exception

        except JWTError as err:
            print("in jwterror", err)
            credentials_exception.status_code = 401
            raise credentials_exception

        try:
            user = session.get(User, user_id)
            if not user:
                print("checking user")
                raise credentials_exception

        except DataError as err:
            print("in data error", err)
            raise credentials_exception

        if not user.is_active:
            credentials_exception.detail = "Account not verified"
            raise credentials_exception

        return user
        # return {"user_data": "some data"}

from typing import Annotated
from fastapi import Depends
from sqlmodel import Session

from api.core.db import get_session

SessionDep = Annotated[Session, Depends(get_session)]
# async def get_current_active_user(
#     current_user: User = Depends(get_current_user)
# ):
#     if not current_user.is_active:
#         raise HTTPException(status_code=400, detail="Inactive user. Please verify email.")
#     return current_user

# @app.get("/wallets/me")
# async def read_wallet(current_user: User = Depends(get_current_active_user)):
#     return current_user.wallet

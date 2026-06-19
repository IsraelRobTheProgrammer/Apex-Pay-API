from decimal import Decimal
from uuid import UUID
from fastapi.responses import JSONResponse
from pydantic import BaseModel, EmailStr


# User/Auth Related
class UserCreate(BaseModel):
    firstname: str
    lastname: str
    email: EmailStr
    password: str


class UserDummyResponse(BaseModel):
    id: UUID
    is_active: bool


class LoginResponse(BaseModel, JSONResponse):
    access_token: str
    token_type: str
    user: UserDummyResponse


class WalletTransfer(BaseModel):
    receiver_email: EmailStr
    amount: Decimal
    remark: str | None    
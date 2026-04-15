from decimal import Decimal
from pydantic import BaseModel, EmailStr


class UserCreate(BaseModel):
    email: EmailStr
    password: str


class WalletTransfer(BaseModel):
    receiver_email: EmailStr
    amount: Decimal

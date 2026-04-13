from fastapi import APIRouter, status
from fastapi.responses import JSONResponse
from api.core.security import create_access_token, create_refresh_token
from api.core.dependencies import SessionDep

from .service import Auth
from api.core.schema_validation import UserCreate

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/register", status_code=status.HTTP_201_CREATED)
async def register(payload: UserCreate, session: SessionDep):
    user = await Auth.register_user(session, payload.email, payload.password)

    return {
        "id": user.id,
        "email": user.email,
        "is_active": user.is_active,
        "message": "Registration successful. Please check your email for verification.",
    }


# @router.post("/login")
# async def login(payload: UserCreate, session: SessionDep):
#     # 1. Validate credentials via AuthService
#     # 2. Generate tokens
#     access_token = create_access_token(user.id)
#     refresh_token = create_refresh_token(user.id)

#     # Senior Practice: Set refresh token in HttpOnly cookie

#     content = {"access_token": access_token, "token_type": "bearer"}

#     response = JSONResponse(content=content)
#     response.set_cookie(
#         key="refresh_token",
#         value=refresh_token,
#         httponly=True,
#         secure=True,  # Only send over HTTPS
#         samesite="strict",
#     )

#     return response

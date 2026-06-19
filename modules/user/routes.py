from fastapi import APIRouter, HTTPException, Request
import structlog

from api.core.dependencies import SessionDep
from .services import UserService

logger = structlog.get_logger()

router = APIRouter(prefix="/users", tags=["Users"])


@router.get("/me")
async def fetch_user_detail(
    request: Request,
    session: SessionDep,
):
    bearer_token = request.headers.get("authorization")

    print(bearer_token, type(bearer_token), "checking token")
    if not bearer_token:
        raise HTTPException(403, detail="No token found")

    if not bearer_token.startswith("Bearer"):
        print("no bearer")
        raise HTTPException(403, detail="Invalid Token")

    # raise HTTPException(403, detail="")
    user_detail = await UserService.fetch_user(bearer_token, session)

    return user_detail

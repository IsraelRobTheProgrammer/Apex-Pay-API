from typing import Annotated
from fastapi import APIRouter, BackgroundTasks, HTTPException, status, Cookie
from api.core.security import (
    generate_verification_token,
)
from api.core.dependencies import SessionDep, RedisDep
from api.utils.emails import EmailUtil

from .services import Auth
from api.core.schema_validation import LoginResponse, UserCreate

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/register", status_code=status.HTTP_201_CREATED)
async def register(payload: UserCreate, session: SessionDep, redis: RedisDep):
    background_tasks = BackgroundTasks()
    user = await Auth.register_user(
        session,
        payload.email,
        payload.firstname,
        payload.lastname,
        payload.password,
        background_tasks,
        redis,
    )

    return {
        "id": user.id,
        "email": user.email,
        "is_active": user.is_active,
        "message": "Registration successful. Please check your email for verification.",
    }


@router.post("/verify")
async def verify_email(token: str, session: SessionDep, redis: RedisDep):
    response = await Auth.verify_email(token, session, redis)

    return response


@router.post("/login", response_model=LoginResponse)
async def login(payload: UserCreate, session: SessionDep):
    response = await Auth.login(payload.email, payload.password, session)

    return response


@router.post("/refresh")
async def refresh_token(
    session: SessionDep, refresh_token: Annotated[str | None, Cookie()]
):
    print("Hello ")
    if not refresh_token:
        raise HTTPException(403, "No token in cookie")

    print(refresh_token)

    response = await Auth.rotate_tokens(refresh_token, session)

    return response


def write_notification(email: str, message=""):
    with open("log.txt", mode="w") as email_file:
        content = f"notification for {email}: {message}"
        email_file.write(content)


@router.post("/send-notification/{email}")
async def send_notification(email: str, background_tasks: BackgroundTasks):
    token = generate_verification_token()

    background_tasks.add_task(EmailUtil.send_verification_email, email, token)
    return {"message": "Notification sent in the background"}


# def write_notification_redis(email: str, message=""):
#     with open("log.txt", mode="w") as email_file:
#         content = f"notification for {email}: {message}"
#         email_file.write(content)


@router.post("/send-notification-redis/{email}")
async def send_notification_redis(
    email: str, background_tasks: BackgroundTasks, redis_client: RedisDep
):
    token = generate_verification_token()

    redis_client.setex(f"verify:{token}", 86400, email)

    background_tasks.add_task(EmailUtil.send_verification_email, email, token)
    return {"message": "Notification sent in the background"}

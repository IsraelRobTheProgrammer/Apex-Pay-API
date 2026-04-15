from fastapi import APIRouter, BackgroundTasks, status
from fastapi.responses import JSONResponse
from api.core.security import (
    create_access_token,
    create_refresh_token,
    generate_verification_token,
)
from api.core.dependencies import SessionDep, RedisDep
from api.utils.emails import EmailUtil

from .services import Auth
from api.core.schema_validation import UserCreate

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/register", status_code=status.HTTP_201_CREATED)
async def register(payload: UserCreate, session: SessionDep, redis: RedisDep):
    background_tasks = BackgroundTasks()
    user = await Auth.register_user(
        session, payload.email, payload.password, background_tasks, redis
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


@router.post("/login")
async def login(payload: UserCreate, session: SessionDep):
    # 1. Validate credentials via AuthService
    user = await Auth.login(payload.email, payload.password, session)

    # 2. Generate tokens
    access_token = create_access_token(user.id)
    refresh_token = create_refresh_token(user.id)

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

# Work on refresh token and rotation, add th refresh to the schema of the user but hash it
# @router.post("/refresh")
# async def refresh_token(refresh_token: str, session: SessionDep):
#     new_refresh_token = Auth.new_refresh_token(refresh_token, session)

#     return new_refresh_token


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

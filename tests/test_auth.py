import pytest
from unittest.mock import patch
from httpx import AsyncClient

# from sqlmodel import Session


@pytest.mark.anyio
async def test_full_verification_flow(client: AsyncClient):
    email = "tester@lasu.edu.ng"

    # 1. Register and capture the token from the mock
    with patch(
        "api.modules.auth.services.EmailUtil.send_verification_email"
    ) as mock_email:
        await client.post(
            "/auth/register", json={"email": email, "password": "Password123!"}
        )
        # Extract the token passed to the mock
        token = mock_email.call_args[0][1]

    # with patch("app.")

    # 2. Try to verify with that token
    response = await client.post(f"/auth/verify?token={token}")

    assert response.status_code == 200
    assert response.json()["message"] == "Email verified successfully"

    # 3. Final Check: Is the user active?
    user_response = await client.post(
        "/auth/login", json={"email": email, "password": "Password123!"}
    )

    # If the user wasn't active, login should fail or return a specific flag
    assert user_response.status_code == 200

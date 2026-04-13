import pytest
from httpx import AsyncClient


@pytest.mark.anyio
async def test_user_registration_success(client: AsyncClient):
    response = await client.post(
        "/auth/register",
        json={"email": "dev@example.com", "password": "StrongPassword123!"},
    )

    assert response.status_code == 201
    assert "id" in response.json()
    assert response.json()["is_active"] is False  # Must verify email first

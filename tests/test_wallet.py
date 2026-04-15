# tests/test_wallet.py
import pytest
from httpx import AsyncClient
from uuid import uuid4

from sqlmodel import Session

from api.modules.user.models import User


@pytest.mark.anyio
async def test_transfer_funds_success(
    client: AsyncClient, session: Session, active_user: User, active_receiver: User
):
    # Give the sender (authenticated_user) some initial money
    sender_wallet = active_user.wallet
    sender_wallet.balance = 5000.00
    session.add(sender_wallet)
    session.commit()

    response = await client.post(
        "/wallets/transfer",
        json={
            "receiver_email": active_receiver.email,
            "amount": float(2000.00),
        },
    )

    # print(response.json())

    assert response.status_code == 200
    assert response.json()["new_balance"] == 3000.00


@pytest.mark.anyio
async def test_transfer_insufficient_funds_fail(
    client: AsyncClient, active_receiver: User
):
    response = await client.post(
        "/wallets/transfer",
        json={
            "receiver_email": active_receiver.email,
            "amount": float(2000.00),
        },
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "Insufficient funds"

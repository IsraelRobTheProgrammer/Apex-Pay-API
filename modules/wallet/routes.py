from fastapi import APIRouter, status
# from fastapi.responses import JSONResponse

from api.core.dependencies import CurrentUserDep, SessionDep

from .services import WalletService
from api.core.schema_validation import WalletTransfer

router = APIRouter(prefix="/wallets", tags=["Wallet"])


@router.post("/create", status_code=status.HTTP_200_OK)
async def create(payload, session: SessionDep, current_user: CurrentUserDep):
    # initiate wallet creation with flutterwave
    pass


@router.post("/transfer", status_code=status.HTTP_200_OK)
async def transfer(
    payload: WalletTransfer, session: SessionDep, current_user: CurrentUserDep
):
    print(current_user, "curr")
    new_balance = await WalletService.transfer_money(
        session, current_user.id, payload.receiver_email, payload.amount
    )

    return {
        "new_balance": new_balance,
        "message": "Transaction successful.",
    }

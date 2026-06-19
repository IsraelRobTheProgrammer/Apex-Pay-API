from fastapi import APIRouter, status
# from fastapi.responses import JSONResponse

from api.core.dependencies import CurrentUserDep, SessionDep

from .services import WalletService
from api.core.schema_validation import WalletTransfer

router = APIRouter(prefix="/wallets", tags=["Wallet"])


@router.post("/create", status_code=status.HTTP_200_OK)
async def create_flw_wallet(payload, session: SessionDep, current_user: CurrentUserDep):
    va = await WalletService.create_flw_virtual_account(session, current_user)
    return va
    # initiate wallet creation with flutterwave
    pass


@router.get("/me", status_code=status.HTTP_200_OK)
async def wallet(session: SessionDep, current_user: CurrentUserDep):
    wallet_data = await WalletService.fetch_wallet(session, current_user.id)

    return wallet_data


@router.post("/transfer", status_code=status.HTTP_200_OK)
async def transfer(
    payload: WalletTransfer, session: SessionDep, current_user: CurrentUserDep
):
    print(current_user, "curr")
    new_balance = await WalletService.transfer_money_ngn(
        session, current_user.id, payload.receiver_email, payload.amount, payload.remark
    )

    return {
        "new_balance": new_balance,
        "message": "Transaction successful.",
    }

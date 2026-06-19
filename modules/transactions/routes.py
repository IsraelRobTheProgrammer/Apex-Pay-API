from fastapi import APIRouter, status

from api.core.dependencies import CurrentUserDep, SessionDep

from .services import TransactionService

router = APIRouter(prefix="/transactions", tags=["Transaction"])


@router.get("/all", status_code=status.HTTP_200_OK)
async def transactions(session: SessionDep, current_user: CurrentUserDep):
    transaction_data = await TransactionService.fetch_all(session, current_user.id)

    return transaction_data

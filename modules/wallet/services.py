from __future__ import annotations


from decimal import Decimal
from uuid import uuid4, UUID

from fastapi import HTTPException, status
from sqlmodel import Session, select

from sqlalchemy.exc import IntegrityError
from sqlalchemy import func

from api.modules.transactions.models import (
    TransactionMethod,
    Transactions,
    TransactionType,
    TransactionStatus,
)

from api.core.exceptions import FlutterwaveWalletCreationError
from api.utils.flw_client import flutterwave_request
from api.modules.user.models import User
from api.modules.wallet.models import UserVirtualAccount, Wallet
from api.core.config import settings as st

FLUTTERWAVE_PAYOUT_BANK_CODE = st.flutterwave_payout_bank_code or "035"
FLUTTERWAVE_DEFAULT_COUNTRY = st.flutterwave_default_country
FLUTTERWAVE_DEFAULT_CURRENCY = st.flutterwave_default_currency


class WalletService:
    @staticmethod
    async def create_flw_virtual_account(session: Session, user: User):
        """
        Create a Flutterwave payout subaccount for a user, then fetch the static
        account number for funding.

        Returns the local UserVirtualAccount row after persistence.

        Notes:
        - Flutterwave payout subaccounts are NGN-only.
        - Docs recommend storing both account_reference and barter_id.
        - After wallet creation, call the static-account endpoint using account_reference.
        """

        try:
            # Idempotency: if the user already has an active NGN wallet + VA, return it.
            existing_va = session.exec(
                select(UserVirtualAccount).where(
                    UserVirtualAccount.wallet_id == user.wallet.id,
                    UserVirtualAccount.user_id == user.id,
                    UserVirtualAccount.currency == FLUTTERWAVE_DEFAULT_CURRENCY,
                )
            ).first()

            if existing_va:
                raise HTTPException(
                    status.HTTP_409_CONFLICT,
                    "Wallet already exists for this user with the currency",
                )

            # 1) Create payout subaccount (wallet)
            create_wallet_payload = {
                "account_name": f"{user.firstname} {user.lastname}".strip(),
                "email": user.email,
                "country": FLUTTERWAVE_DEFAULT_COUNTRY,
                "bank_code": FLUTTERWAVE_PAYOUT_BANK_CODE,
            }

            wallet_resp = await flutterwave_request(
                "POST",
                "/v3/payout-subaccounts",
                json_body=create_wallet_payload,
            )

            wallet_data = wallet_resp.get("data") or {}
            account_reference = wallet_data.get("account_reference")
            barter_id = wallet_data.get("barter_id")
            bank_name = wallet_data.get("bank_name")
            bank_code = wallet_data.get("bank_code")
            subaccount_status = wallet_data.get("status")

            if not account_reference or not barter_id or not subaccount_status:
                raise FlutterwaveWalletCreationError(
                    "Flutterwave wallet creation succeeded but required identifiers were missing."
                )

            # 2) Fetch static virtual account for that payout subaccount
            static_resp = await flutterwave_request(
                "GET",
                f"/v3/payout-subaccounts/{account_reference}/static-account",
                params={
                    "currency": FLUTTERWAVE_DEFAULT_CURRENCY,
                    "verbose": 1,
                },
            )

            static_data = static_resp.get("data") or {}
            static_account = static_data.get("static_account")
            static_bank_name = static_data.get("bank_name") or bank_name
            static_bank_code = static_data.get("bank_code") or bank_code
            static_currency = (
                static_data.get("currency") or FLUTTERWAVE_DEFAULT_CURRENCY
            )

            if not static_account or not static_bank_name or not static_bank_code:
                raise FlutterwaveWalletCreationError(
                    "Flutterwave static account creation succeeded but some important info was missing."
                )

            # 3) Upsert local wallet
            wallet = session.exec(
                select(Wallet).where(
                    Wallet.user_id == user.id,
                    Wallet.currency == FLUTTERWAVE_DEFAULT_CURRENCY,
                )
            ).first()

            if wallet is None:
                wallet = Wallet(
                    user_id=user.id,
                    currency=FLUTTERWAVE_DEFAULT_CURRENCY,  # type: ignore
                    balance=Decimal("0.00"),
                    provider_wallet_id=barter_id,  # docs: store barter_id
                    address=static_account,  # store the funding account number
                )
                session.add(wallet)
                session.flush()
            else:
                raise HTTPException(
                    status.HTTP_409_CONFLICT,
                    "Wallet already exists for this user with the currency",
                )

            # 4) Upsert local virtual-account row
            va = UserVirtualAccount(
                user_id=user.id,
                wallet_id=wallet.id,
                currency=static_currency,  # type: ignore
                va_id=account_reference,  # docs: account_reference is the unique wallet reference
                bank_name=static_bank_name,
                bank_account_number=static_account,
                bank_routing_number=static_bank_code,
                bank_beneficiary_name=f"{user.firstname} {user.lastname}".strip(),
                # payment_rail="bank_transfer",
                # supported_payment_rails={"bank_transfer": True},
                # metadata={
                #     "flutterwave_wallet": wallet_data,
                #     "flutterwave_static_account": static_data,
                # },
                status=subaccount_status,
            )
            session.add(va)

            session.commit()
            session.refresh(wallet)
            session.refresh(va)

            return va

        except HTTPException:
            session.rollback()
            raise

        except IntegrityError as exc:
            session.rollback()
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="A wallet or virtual account already exists for this user and currency.",
            ) from exc

        except FlutterwaveWalletCreationError as exc:
            session.rollback()
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail=str(exc),
            ) from exc

        except Exception as exc:
            session.rollback()
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Unexpected error while creating the wallet.",
            ) from exc

    @staticmethod
    async def fetch_wallet(session: Session, user_id: UUID):
        user = session.get(User, user_id)

        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="User Not Found"
            )

        user_wallet_details = {
            "balance": user.wallet.balance,
            "currency": user.wallet.currency,
        }

        return user_wallet_details

    @staticmethod
    async def transfer_money_ngn(
        session: Session,
        sender_id: UUID,
        receiver_email: str,
        amount: Decimal,
        remark: str | None,
    ):
        """
        Transfer money from one app user to another user inside the app.

        This is an internal ledger transfer:
        - debit sender wallet
        - credit receiver wallet
        - create two ledger records
        - commit everything atomically

        No Flutterwave call is needed here.
        """
        if amount <= 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Amount must be positive",
            )

        normalized_receiver_email = receiver_email.strip().lower()

        if not normalized_receiver_email:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Receiver email is required",
            )

        transfer_reference = f"TRF-{uuid4().hex[:12].upper()}"

        try:
            # 1) Load sender and receiver
            sender = session.exec(select(User).where(User.id == sender_id)).first()
            if not sender:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Sender not found",
                )

            receiver = session.exec(
                select(User).where(func.lower(User.email) == normalized_receiver_email)
            ).first()
            if not receiver:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Receiver not found",
                )

            if sender.id == receiver.id:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="You cannot transfer money to yourself",
                )

            # 2) Find the wallets for the same currency
            #    If your app supports transfers only within the same currency,
            #    keep it strict and require both wallets to match.
            sender_wallet = session.exec(
                select(Wallet)
                .where(
                    Wallet.user_id == sender.id,
                    Wallet.currency
                    == FLUTTERWAVE_DEFAULT_CURRENCY,  # placeholder kept simple below
                )
                .with_for_update()
            ).first()

            if not sender_wallet:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Sender wallet not found for the selected currency",
                )

            receiver_wallet = session.exec(
                select(Wallet)
                .where(
                    Wallet.user_id == receiver.id,
                    Wallet.currency == sender_wallet.currency,
                )
                .with_for_update()
            ).first()

            if not receiver_wallet:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Receiver wallet not found for the selected currency",
                )

            # 3) Validate sufficient funds
            if sender_wallet.balance < amount:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Insufficient funds",
                )

            # 4) Apply balance changes
            sender_wallet.balance -= amount  # type: ignore
            receiver_wallet.balance += amount  # type: ignore

            # 5) Create ledger records
            sender_tx = Transactions(
                user_id=sender.id,
                wallet_id=sender_wallet.id,
                transaction_type=TransactionType.DEBIT,
                amount=amount,  # type: ignore
                tx_method=TransactionMethod.WALLET,
                currency=sender_wallet.currency,
                status=TransactionStatus.SUCCESS,
                remark=remark or f"Transfer to {receiver.email}",
                reference=transfer_reference,
                metadata={
                    "direction": "outgoing",
                    "counterparty_user_id": receiver.id,
                    "counterparty_email": receiver.email,
                    "transfer_reference": transfer_reference,
                },
            )

            receiver_tx = Transactions(
                user_id=receiver.id,
                wallet_id=receiver_wallet.id,
                transaction_type=TransactionType.CREDIT,
                tx_method=TransactionMethod.WALLET,
                amount=amount,  # type: ignore
                currency=receiver_wallet.currency,
                status=TransactionStatus.SUCCESS,
                remark=remark or f"Transfer from {sender.email}",
                reference=transfer_reference,
                metadata={
                    "direction": "incoming",
                    "counterparty_user_id": sender.id,
                    "counterparty_email": sender.email,
                    "transfer_reference": transfer_reference,
                },
            )

            session.add(sender_wallet)
            session.add(receiver_wallet)
            session.add(sender_tx)
            session.add(receiver_tx)
            session.commit()

            session.refresh(sender_wallet)
            return {
                "message": "Transfer completed successfully",
                "reference": transfer_reference,
                "sender_balance": sender_wallet.balance,
            }

        except HTTPException:
            session.rollback()
            raise

        except Exception as exc:
            session.rollback()
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Transfer failed unexpectedly",
            ) from exc

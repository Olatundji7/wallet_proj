
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field

from models.account import AccountCreate
from models.custom import CustomUser
from repositories.account import (
    create_account,
    get_account_by_id,
    get_my_accounts,
    remove_account,
    deposit_account,
    withdraw_account,
    transfer_account,
    get_account_transactions
)
from auth.user import get_current_user


router = APIRouter(
    tags=["Account Management"],
    prefix="/accounts"
)


class TransactionRequest(BaseModel):
    amount: float = Field(..., gt=0)


class TransferRequest(BaseModel):
    source_account_id: int
    destination_account_id: int
    amount: float = Field(..., gt=0)


@router.post("/create")
def create_account_endpoint(
    account: AccountCreate,
    current_user: CustomUser = Depends(get_current_user)
):
    if account.user_id != current_user.user_id:
        raise HTTPException(
            status_code=403,
            detail="You can only create accounts for yourself."
        )

    new_account = create_account(account)
    return {"message": "Account created successfully", "data": new_account}


@router.get("/all")
def get_my_accounts_endpoint(
    current_user: CustomUser = Depends(get_current_user)
):
    accounts = get_my_accounts(current_user.user_id)
    return {"message": "Account list", "data": accounts}


@router.get("/{account_id}")
def get_account_by_id_endpoint(
    account_id: int,
    current_user: CustomUser = Depends(get_current_user)
):
    account = get_account_by_id(account_id)

    if account is None:
        raise HTTPException(status_code=404, detail="Account not found")

    if account.user_id != current_user.user_id:
        raise HTTPException(status_code=403, detail="Access denied.")

    return {"message": "Account retrieved successfully", "data": account}


@router.delete("/{account_id}")
def remove_user_account(
    account_id: int,
    current_user: CustomUser = Depends(get_current_user)
):
    account = get_account_by_id(account_id)

    if account is None:
        raise HTTPException(status_code=404, detail="Account not found")

    if account.user_id != current_user.user_id:
        raise HTTPException(status_code=403, detail="Access denied.")

    remove_account(current_user.user_id, account_id)

    return {"message": "Account deleted successfully", "data": None}


@router.post("/{account_id}/deposit")
def deposit_endpoint(
    account_id: int,
    transaction: TransactionRequest,
    current_user: CustomUser = Depends(get_current_user)
):
    try:
        result = deposit_account(
            current_user.user_id,
            account_id,
            transaction.amount
        )
        return result
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))


@router.post("/{account_id}/withdraw")
def withdraw_endpoint(
    account_id: int,
    transaction: TransactionRequest,
    current_user: CustomUser = Depends(get_current_user)
):
    try:
        result = withdraw_account(
            current_user.user_id,
            account_id,
            transaction.amount
        )
        return result
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))


@router.post("/transfer")
def transfer_endpoint(
    transfer: TransferRequest,
    current_user: CustomUser = Depends(get_current_user)
):
    try:
        result = transfer_account(
            current_user.user_id,
            transfer.source_account_id,
            transfer.destination_account_id,
            transfer.amount
        )
        return result
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))
    except RuntimeError as error:
        raise HTTPException(status_code=503, detail=str(error))



@router.get("/{account_id}/transactions")
def get_transactions_endpoint(
    account_id: int,
    current_user: CustomUser = Depends(get_current_user)
):
    try:
        transactions = get_account_transactions(
            current_user.user_id,
            account_id
        )

        return {
            "message": "Historique des transactions récupéré avec succès.",
            "account_id": account_id,
            "total": len(transactions),
            "data": transactions
        }

    except ValueError as error:
        raise HTTPException(status_code=404, detail=str(error))

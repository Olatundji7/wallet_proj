
from pydantic import BaseModel, Field
from datetime import datetime
from enum import Enum


class AccountType(str, Enum):
    SAVINGS = "savings"
    CHECKING = "checking"


class AccountCreate(BaseModel):
    user_id: int
    account_type: AccountType = AccountType.SAVINGS
    balance: float = Field(
        default=0.0,
        ge=0,
        description="Initial balance of the account"
    )
    currency: str = Field(
        default="EUR",
        min_length=3,
        max_length=3,
        description="Account currency: EUR, USD, XOF..."
    )


class Account(BaseModel):
    account_id: int
    user_id: int
    account_type: AccountType
    balance: float
    currency: str = "EUR"
    created_at: datetime

    class Config:
        from_attributes = True


class SavingsAccount(Account):
    interest_rate: float

    class Config:
        from_attributes = True


class CheckingAccount(Account):
    overdraft_limit: float

    class Config:
        from_attributes = True

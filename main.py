
from fastapi import FastAPI, Depends, HTTPException
from fastapi.responses import FileResponse
from fastapi.templating import Jinja2Templates
from fastapi import Request

from routers.custom import router as custom_router
from routers.account import router as account_router
from dependencies.database import initialize_database
from services.exchange import call_exchange_api
from auth.user import get_current_user
from repositories.account import (
    get_account_by_id,
    get_account_transactions
)

initialize_database()

app = FastAPI()

templates = Jinja2Templates(directory="templates")

app.include_router(custom_router)
app.include_router(account_router)


@app.get("/")
def read_root():
    return {"Hello": "World"}


@app.get("/exchange/{currency}")
def get_exchange(currency: str):
    data = call_exchange_api(currency)
    return {"message": "success", "data": data}


@app.get("/accounts/{account_id}/statement")
def account_statement(
    account_id: int,
    request: Request,
    current_user=Depends(get_current_user)
):
    account = get_account_by_id(account_id)

    if account is None:
        raise HTTPException(status_code=404, detail="Compte introuvable")

    if account.user_id != current_user.user_id:
        raise HTTPException(status_code=403, detail="Accès interdit")

    transactions = get_account_transactions(
        current_user.user_id,
        account_id
    )

    
    return templates.TemplateResponse(
        request=request,
        name="account_statement.html",
        context={
            "account": account,
            "transactions": transactions
        }
    )


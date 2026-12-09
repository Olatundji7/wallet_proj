
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from main import app
from auth.user import get_current_user
import routers.account as account_routes


@pytest.fixture
def client():
    app.dependency_overrides[get_current_user] = (
        lambda: SimpleNamespace(user_id=1)
    )

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()


def test_acces_sans_authentification():
    app.dependency_overrides.pop(get_current_user, None)

    with TestClient(app) as test_client:
        response = test_client.get("/accounts/all")

    assert response.status_code in (401, 403)


def test_consulter_mes_comptes(client, monkeypatch):
    monkeypatch.setattr(
        account_routes,
        "get_my_accounts",
        lambda user_id: [
            {"account_id": 1, "balance": 5000, "currency": "EUR"}
        ]
    )

    response = client.get("/accounts/all")

    assert response.status_code == 200
    assert len(response.json()["data"]) == 1
    assert response.json()["data"][0]["currency"] == "EUR"


def test_creer_un_compte(client, monkeypatch):
    monkeypatch.setattr(
        account_routes,
        "create_account",
        lambda account: {
            "account_id": 10,
            "user_id": 1,
            "currency": "EUR"
        }
    )

    response = client.post(
        "/accounts/create",
        json={
            "user_id": 1,
            "account_type": "savings",
            "balance": 0,
            "currency": "EUR"
        }
    )

    assert response.status_code == 200
    assert response.json()["data"]["account_id"] == 10


def test_depot_api(client, monkeypatch):
    monkeypatch.setattr(
        account_routes,
        "deposit_account",
        lambda user_id, account_id, amount: {
            "message": "Dépôt effectué avec succès.",
            "account_id": account_id,
            "amount": amount,
            "new_balance": 6000
        }
    )

    response = client.post(
        "/accounts/1/deposit",
        json={"amount": 1000}
    )

    assert response.status_code == 200
    assert response.json()["new_balance"] == 6000


def test_retrait_refuse_api(client, monkeypatch):
    def fake_withdraw(user_id, account_id, amount):
        raise ValueError("Solde insuffisant.")

    monkeypatch.setattr(
        account_routes,
        "withdraw_account",
        fake_withdraw
    )

    response = client.post(
        "/accounts/1/withdraw",
        json={"amount": 1000}
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "Solde insuffisant."


def test_virement_api(client, monkeypatch):
    monkeypatch.setattr(
        account_routes,
        "transfer_account",
        lambda user_id, source, destination, amount: {
            "message": "Virement effectué avec succès.",
            "source_account_id": source,
            "destination_account_id": destination,
            "amount_sent": amount
        }
    )

    response = client.post(
        "/accounts/transfer",
        json={
            "source_account_id": 1,
            "destination_account_id": 2,
            "amount": 500
        }
    )

    assert response.status_code == 200
    assert response.json()["amount_sent"] == 500

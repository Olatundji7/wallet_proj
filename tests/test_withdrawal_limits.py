
import sqlite3
from datetime import datetime

import pytest

from repositories import account as account_repository


@pytest.fixture
def temporary_database(tmp_path, monkeypatch):
    db_path = tmp_path / "test_wallet.db"

    def get_test_connection():
        conn = sqlite3.connect(db_path)
        conn.row_factory = lambda cursor, row: {
            col[0]: row[idx]
            for idx, col in enumerate(cursor.description)
        }
        return conn

    monkeypatch.setattr(
        account_repository,
        "get_db_connection",
        get_test_connection
    )

    conn = get_test_connection()

    conn.execute("""
        CREATE TABLE accounts (
            account_id INTEGER PRIMARY KEY,
            user_id INTEGER NOT NULL,
            account_type TEXT NOT NULL,
            balance REAL NOT NULL,
            currency TEXT NOT NULL,
            updated_at TEXT
        )
    """)

    conn.execute("""
        CREATE TABLE transactions (
            transaction_id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            account_id INTEGER NOT NULL,
            transaction_type TEXT NOT NULL,
            amount REAL NOT NULL,
            currency TEXT NOT NULL,
            created_at TEXT NOT NULL
        )
    """)

    conn.commit()
    conn.close()

    return db_path


def add_account(db_path, account_id, balance, currency):
    conn = sqlite3.connect(db_path)

    conn.execute(
        """
        INSERT INTO accounts
        (account_id, user_id, account_type, balance, currency)
        VALUES (?, ?, ?, ?, ?)
        """,
        (account_id, 1, "checking", balance, currency)
    )

    conn.commit()
    conn.close()


def add_withdrawal(db_path, account_id, amount, currency):
    conn = sqlite3.connect(db_path)

    conn.execute(
        """
        INSERT INTO transactions
        (user_id, account_id, transaction_type,
         amount, currency, created_at)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (
            1,
            account_id,
            "withdrawal",
            amount,
            currency,
            datetime.now().isoformat()
        )
    )

    conn.commit()
    conn.close()


def test_retrait_eur_autorise(temporary_database):
    add_account(temporary_database, 1, 15000, "EUR")

    resultat = account_repository.withdraw_account(1, 1, 500)

    assert resultat["new_balance"] == 14500
    assert resultat["currency"] == "EUR"


def test_plafond_journalier_eur(temporary_database):
    add_account(temporary_database, 1, 15000, "EUR")
    add_withdrawal(temporary_database, 1, 9500, "EUR")

    with pytest.raises(ValueError, match="Plafond journalier dépassé"):
        account_repository.withdraw_account(1, 1, 1000)


def test_plafond_journalier_xof(temporary_database):
    add_account(temporary_database, 2, 3000000, "XOF")
    add_withdrawal(temporary_database, 2, 1900000, "XOF")

    with pytest.raises(ValueError, match="Plafond journalier dépassé"):
        account_repository.withdraw_account(1, 2, 200000)


def test_solde_minimum_eur(temporary_database):
    add_account(temporary_database, 1, 1200, "EUR")

    with pytest.raises(ValueError, match="solde minimum obligatoire"):
        account_repository.withdraw_account(1, 1, 300)


def test_solde_minimum_xof(temporary_database):
    add_account(temporary_database, 2, 120000, "XOF")

    with pytest.raises(ValueError, match="solde minimum obligatoire"):
        account_repository.withdraw_account(1, 2, 30000)

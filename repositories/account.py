
from decimal import Decimal, ROUND_HALF_UP
from datetime import datetime
from dependencies.logger import transaction_logger, error_logger

from models.account import (
    Account,
    AccountType,
    SavingsAccount,
    CheckingAccount,
    AccountCreate,
)
from dependencies.database import get_db_connection
from dependencies.helpers import (
    OVERDRAFT_LIMIT,
    INTEREST_RATE,
    DAILY_WITHDRAWAL_LIMIT_EUR,
    MINIMUM_BALANCE_EUR,
    DAILY_WITHDRAWAL_LIMIT_XOF,
    MINIMUM_BALANCE_XOF,
)

from services.exchange import call_exchange_api


def _build_account(row):
    """Convertit une ligne SQLite en objet compte."""

    account_type = row["account_type"]

    common_data = {
        "account_id": row["account_id"],
        "user_id": row["user_id"],
        "account_type": account_type,
        "balance": row["balance"],
        "currency": row["currency"],
        "created_at": row["created_at"],
    }

    if account_type == AccountType.SAVINGS.value:
        return SavingsAccount(
            **common_data,
            interest_rate=INTEREST_RATE
        )

    if account_type == AccountType.CHECKING.value:
        return CheckingAccount(
            **common_data,
            overdraft_limit=OVERDRAFT_LIMIT
        )

    return None


def create_account(account: AccountCreate) -> Account:
    conn = get_db_connection()

    try:
        cursor = conn.cursor()
        created_at = datetime.now().isoformat()

        cursor.execute(
            """
            INSERT INTO accounts
            (user_id, account_type, balance, currency, created_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                account.user_id,
                account.account_type.value,
                account.balance,
                account.currency.upper(),
                created_at,
            ),
        )

        account_id = cursor.lastrowid
        conn.commit()

        cursor.execute(
            "SELECT * FROM accounts WHERE account_id = ?",
            (account_id,)
        )
        return _build_account(cursor.fetchone())

    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def get_account_by_id(account_id: int) -> Account | None:
    conn = get_db_connection()

    try:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT * FROM accounts WHERE account_id = ?",
            (account_id,)
        )
        row = cursor.fetchone()
        return _build_account(row) if row else None
    finally:
        conn.close()


def get_my_accounts(user_id: int) -> list[Account]:
    conn = get_db_connection()

    try:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT * FROM accounts WHERE user_id = ?",
            (user_id,)
        )
        rows = cursor.fetchall()
        return [
            account
            for row in rows
            if (account := _build_account(row)) is not None
        ]
    finally:
        conn.close()


def remove_account(user_id: int, account_id: int):
    conn = get_db_connection()

    try:
        cursor = conn.cursor()
        cursor.execute(
            """
            DELETE FROM accounts
            WHERE account_id = ? AND user_id = ?
            """,
            (account_id, user_id)
        )

        deleted = cursor.rowcount > 0
        conn.commit()
        return deleted
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def deposit_account(user_id: int, account_id: int, amount: float):
    amount = Decimal(str(amount))

    if amount <= 0:
        raise ValueError("Le montant du dépôt doit être positif.")

    conn = get_db_connection()

    try:
        cursor = conn.cursor()

        cursor.execute(
            """
            SELECT * FROM accounts
            WHERE account_id = ? AND user_id = ?
            """,
            (account_id, user_id)
        )
        account = cursor.fetchone()

        if account is None:
            raise ValueError("Compte introuvable.")

        new_balance = Decimal(str(account["balance"])) + amount
        now = datetime.now().isoformat()

        cursor.execute(
            """
            UPDATE accounts
            SET balance = ?, updated_at = ?
            WHERE account_id = ? AND user_id = ?
            """,
            (float(new_balance), now, account_id, user_id)
        )

        cursor.execute(
            """
            INSERT INTO transactions
            (user_id, account_id, transaction_type, amount,
             currency, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                user_id,
                account_id,
                "deposit",
                float(amount),
                account["currency"],
                now
            )
        )

        
        conn.commit()

        transaction_logger.info(
            "DEPOT | Utilisateur: %s | Compte: %s | Montant: %s %s | Nouveau solde: %s",
            user_id,
            account_id,
            amount,
            account["currency"],
            new_balance
        )

        return {
            "message": "Dépôt effectué avec succès.",
            "account_id": account_id,
            "amount": float(amount),
            "currency": account["currency"],
            "new_balance": float(new_balance)
        }

    except Exception:
        conn.rollback()

        error_logger.exception(
            "Erreur lors du dépôt | Utilisateur: %s | Compte: %s",
            user_id,
            account_id
        )

        raise

    finally:
        conn.close()




def withdraw_account(user_id: int, account_id: int, amount: float):
    amount = Decimal(str(amount))

    if amount <= 0:
        raise ValueError("Le montant du retrait doit être positif.")

    conn = get_db_connection()

    try:
        cursor = conn.cursor()

        cursor.execute(
            """
            SELECT * FROM accounts
            WHERE account_id = ? AND user_id = ?
            """,
            (account_id, user_id)
        )
        account = cursor.fetchone()

        if account is None:
            raise ValueError("Compte introuvable.")

        currency = account["currency"]

        if currency == "EUR":
            daily_limit = Decimal(str(DAILY_WITHDRAWAL_LIMIT_EUR))
            minimum_balance = Decimal(str(MINIMUM_BALANCE_EUR))
        elif currency == "XOF":
            daily_limit = Decimal(str(DAILY_WITHDRAWAL_LIMIT_XOF))
            minimum_balance = Decimal(str(MINIMUM_BALANCE_XOF))
        else:
            raise ValueError(f"Devise non prise en charge : {currency}")

        # Vérifier le plafond journalier
        today = datetime.now().date().isoformat()

        cursor.execute(
            """
            SELECT COALESCE(SUM(amount), 0) AS total_withdrawals
            FROM transactions
            WHERE user_id = ?
              AND account_id = ?
              AND transaction_type = 'withdrawal'
              AND DATE(created_at) = ?
            """,
            (user_id, account_id, today)
        )

        total_withdrawals = Decimal(
            str(cursor.fetchone()["total_withdrawals"])
        )

        if total_withdrawals + amount > daily_limit:
            raise ValueError(
                f"Plafond journalier dépassé. "
                f"Plafond autorisé : {daily_limit} {currency}. "
                f"Déjà retiré aujourd'hui : {total_withdrawals} {currency}."
            )

        # Vérifier le solde minimum
        balance = Decimal(str(account["balance"]))
        new_balance = balance - amount

        if new_balance < minimum_balance:
            raise ValueError(
                f"Retrait refusé : le solde minimum obligatoire est "
                f"de {minimum_balance} {currency}."
            )

        now = datetime.now().isoformat()

        cursor.execute(
            """
            UPDATE accounts
            SET balance = ?, updated_at = ?
            WHERE account_id = ? AND user_id = ?
            """,
            (float(new_balance), now, account_id, user_id)
        )

        cursor.execute(
            """
            INSERT INTO transactions
            (user_id, account_id, transaction_type, amount,
             currency, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                user_id,
                account_id,
                "withdrawal",
                float(amount),
                currency,
                now
            )
        )

        conn.commit()

        transaction_logger.info(
            "RETRAIT | Utilisateur: %s | Compte: %s | "
            "Montant: %s %s | Nouveau solde: %s",
            user_id,
            account_id,
            amount,
            currency,
            new_balance
        )

        return {
            "message": "Retrait effectué avec succès.",
            "account_id": account_id,
            "amount": float(amount),
            "currency": currency,
            "new_balance": float(new_balance),
            "daily_withdrawals": float(total_withdrawals + amount),
            "daily_limit": float(daily_limit),
            "minimum_balance": float(minimum_balance)
        }

    except Exception:
        conn.rollback()

        error_logger.exception(
            "Erreur lors du retrait | Utilisateur: %s | Compte: %s",
            user_id,
            account_id
        )

        raise

    finally:
        conn.close()



def transfer_account(
    user_id: int,
    source_account_id: int,
    destination_account_id: int,
    amount: float
):
    amount = Decimal(str(amount))

    if amount <= 0:
        raise ValueError("Le montant du virement doit être positif.")

    if source_account_id == destination_account_id:
        raise ValueError("Le virement vers le même compte est interdit.")

    conn = get_db_connection()

    try:
        cursor = conn.cursor()

        cursor.execute(
            """
            SELECT * FROM accounts
            WHERE account_id = ? AND user_id = ?
            """,
            (source_account_id, user_id)
        )
        source = cursor.fetchone()

        cursor.execute(
            """
            SELECT * FROM accounts
            WHERE account_id = ? AND user_id = ?
            """,
            (destination_account_id, user_id)
        )
        destination = cursor.fetchone()

        if source is None or destination is None:
            raise ValueError("Compte source ou destinataire introuvable.")

        source_balance = Decimal(str(source["balance"]))

        if source["account_type"] == AccountType.CHECKING.value:
            minimum_balance = -Decimal(str(OVERDRAFT_LIMIT))
        else:
            minimum_balance = Decimal("0")

        if source_balance - amount < minimum_balance:
            raise ValueError("Solde insuffisant ou découvert autorisé dépassé.")

        source_currency = source["currency"]
        destination_currency = destination["currency"]

        if source_currency == destination_currency:
            exchange_rate = Decimal("1")
            amount_received = amount
        else:
            rates_data = call_exchange_api(source_currency)

            if rates_data.get("base_code") != source_currency:
                raise ValueError("Devise de référence incorrecte.")

            rate = rates_data.get("rates", {}).get(destination_currency)

            if rate is None:
                raise ValueError("Taux de change introuvable.")

            exchange_rate = Decimal(str(rate))
            amount_received = (amount * exchange_rate).quantize(
                Decimal("0.01"),
                rounding=ROUND_HALF_UP
            )

        new_source_balance = source_balance - amount
        new_destination_balance = (
            Decimal(str(destination["balance"])) + amount_received
        )

        now = datetime.now().isoformat()

        cursor.execute(
            """
            UPDATE accounts
            SET balance = ?, updated_at = ?
            WHERE account_id = ? AND user_id = ?
            """,
            (
                float(new_source_balance),
                now,
                source_account_id,
                user_id
            )
        )

        cursor.execute(
            """
            UPDATE accounts
            SET balance = ?, updated_at = ?
            WHERE account_id = ? AND user_id = ?
            """,
            (
                float(new_destination_balance),
                now,
                destination_account_id,
                user_id
            )
        )

        cursor.execute(
            """
            INSERT INTO transactions
            (user_id, account_id, related_account_id,
             transaction_type, amount, currency,
             amount_received, destination_currency,
             exchange_rate, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                user_id,
                source_account_id,
                destination_account_id,
                "transfer",
                float(amount),
                source_currency,
                float(amount_received),
                destination_currency,
                float(exchange_rate),
                now
            )
        )

        conn.commit()

        transaction_logger.info(
            "VIREMENT | Utilisateur: %s | Compte source: %s | Compte destinataire: %s | Montant envoyé: %s %s | Montant reçu: %s %s | Taux: %s | Nouveau solde source: %s | Nouveau solde destinataire: %s",
            user_id,
            source_account_id,
            destination_account_id,
            amount,
            source_currency,
            amount_received,
            destination_currency,
            exchange_rate,
            new_source_balance,
            new_destination_balance
        )

        return {
            "message": "Virement effectué avec succès.",
            "source_account_id": source_account_id,
            "destination_account_id": destination_account_id,
            "amount_sent": float(amount),
            "source_currency": source_currency,
            "amount_received": float(amount_received),
            "destination_currency": destination_currency,
            "exchange_rate": float(exchange_rate),
            "source_balance": float(new_source_balance),
            "destination_balance": float(new_destination_balance)
        }

    except Exception:
        conn.rollback()

        error_logger.exception(
            "Erreur lors du virement | Utilisateur: %s | Compte source: %s | Compte destinataire: %s",
            user_id,
            source_account_id,
            destination_account_id
        )

        raise

    finally:
        conn.close()



def get_account_transactions(user_id: int, account_id: int):
    #Récupère l'historique des transactions d'un compte.

    conn = get_db_connection()

    try:
        cursor = conn.cursor()

        # Vérifier que le compte appartient à l'utilisateur
        cursor.execute(
            """
            SELECT account_id
            FROM accounts
            WHERE account_id = ? AND user_id = ?
            """,
            (account_id, user_id)
        )

        account = cursor.fetchone()

        if account is None:
            raise ValueError("Compte introuvable ou accès non autorisé.")

        # Récupérer les opérations du compte
        cursor.execute(
            """
            SELECT
                transaction_id,
                account_id,
                related_account_id,
                transaction_type,
                amount,
                currency,
                amount_received,
                destination_currency,
                exchange_rate,
                created_at
            FROM transactions
            WHERE account_id = ? AND user_id = ?
            ORDER BY created_at DESC
            """,
            (account_id, user_id)
        )

        transactions = cursor.fetchall()

        return transactions

    finally:
        conn.close()

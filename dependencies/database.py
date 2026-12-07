
from sqlite3 import connect, Connection


def get_db_connection() -> Connection:
    conn = connect("wallet.db")
    conn.row_factory = lambda cursor, row: {
        col[0]: row[idx] for idx, col in enumerate(cursor.description)
    }
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def initialize_database():
    conn = get_db_connection()
    cursor = conn.cursor()

    # Table des utilisateurs
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL,
            email TEXT NOT NULL UNIQUE,
            hashed_password TEXT NOT NULL,
            created_at TEXT NOT NULL,
            updated_at TEXT
        )
    """)

    # Table des comptes
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS accounts (
            account_id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            account_type TEXT NOT NULL,
            balance REAL NOT NULL DEFAULT 0.0,
            currency TEXT NOT NULL DEFAULT 'EUR',
            created_at TEXT NOT NULL,
            updated_at TEXT,
            FOREIGN KEY (user_id) REFERENCES users (user_id)
        )
    """)

    # Ajouter la devise aux anciennes bases qui ne possèdent pas encore cette colonne
    cursor.execute("PRAGMA table_info(accounts)")
    account_columns = [column["name"] for column in cursor.fetchall()]

    if "currency" not in account_columns:
        cursor.execute("""
            ALTER TABLE accounts
            ADD COLUMN currency TEXT NOT NULL DEFAULT 'EUR'
        """)

    # Historique des transactions
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS transactions (
            transaction_id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            account_id INTEGER NOT NULL,
            related_account_id INTEGER,
            transaction_type TEXT NOT NULL,
            amount REAL NOT NULL,
            currency TEXT NOT NULL,
            amount_received REAL,
            destination_currency TEXT,
            exchange_rate REAL,
            created_at TEXT NOT NULL,

            FOREIGN KEY (user_id) REFERENCES users (user_id),
            FOREIGN KEY (account_id) REFERENCES accounts (account_id),
            FOREIGN KEY (related_account_id) REFERENCES accounts (account_id)
        )
    """)

    # Index pour accélérer la consultation de l'historique
    cursor.execute("""
        CREATE INDEX IF NOT EXISTS idx_transactions_account
        ON transactions (account_id, created_at)
    """)

    cursor.execute("""
        CREATE INDEX IF NOT EXISTS idx_transactions_user
        ON transactions (user_id, created_at)
    """)

    conn.commit()
    conn.close()

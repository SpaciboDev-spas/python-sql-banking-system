"""
database.py
Handles the SQLite connection and table creation for the banking app.

Tables:
    users        - stores account holder info, credentials, and balance
    transactions - stores every deposit/withdrawal/transfer, linked to users
                   via account_number (foreign key)
"""

import sqlite3

DB_NAME = "bank.db"


def get_connection():
    """
    Returns a connection to the SQLite database.
    foreign_keys is turned ON explicitly because SQLite disables
    foreign key enforcement by default.
    """
    conn = sqlite3.connect(DB_NAME)
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def create_tables():
    """
    Creates the users and transactions tables if they don't already exist.
    Safe to call every time the app starts.
    """
    conn = get_connection()
    cursor = conn.cursor()

    # --- users table ---
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            full_name       TEXT NOT NULL,
            username        TEXT NOT NULL UNIQUE,
            password_hash   TEXT NOT NULL,
            account_number  TEXT NOT NULL UNIQUE,
            balance         REAL NOT NULL DEFAULT 0
        )
    """)

    # --- transactions table ---
    # related_account is used for transfers (who money went to / came from);
    # it's NULL for plain deposits/withdrawals.
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS transactions (
            id               INTEGER PRIMARY KEY AUTOINCREMENT,
            account_number   TEXT NOT NULL,
            type             TEXT NOT NULL,
            amount           REAL NOT NULL,
            related_account  TEXT,
            timestamp        TEXT NOT NULL DEFAULT (datetime('now', 'localtime')),
            FOREIGN KEY (account_number) REFERENCES users (account_number)
        )
    """)

    conn.commit()
    conn.close()


if __name__ == "__main__":
    # Running this file directly just sets up the database.
    create_tables()
    print(f"Database '{DB_NAME}' is ready with 'users' and 'transactions' tables.")

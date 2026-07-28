"""
transactions.py
Core banking operations for a logged-in user: deposit, withdrawal,
balance inquiry, and account details.

(Transfer and transaction history are handled separately, since transfer
touches two accounts at once and history needs its own formatting logic.)

Every operation that changes money follows the same pattern:
    1. validate the input
    2. update the user's balance in `users`
    3. log the movement in `transactions`
    4. commit both writes together (or roll back if anything fails)
"""

import time
import validators


def deposit(conn, user):
    """
    Prompts for a deposit amount, validates it, updates the balance,
    and logs the transaction. `user` is the dict returned by login_user().
    Returns the new balance, or None if the user cancels.
    """
    print("\n--- Deposit ---")
    amount_str = input("Enter amount to deposit (or 'cancel'): ")

    if amount_str.strip().lower() == "cancel":
        return None

    ok, result = validators.validate_amount(amount_str)
    if not ok:
        print(f"Error: {result}")
        return None

    amount = result
    new_balance = user["balance"] + amount

    try:
        cursor = conn.cursor()
        cursor.execute(
            "UPDATE users SET balance = ? WHERE account_number = ?",
            (new_balance, user["account_number"]),
        )
        cursor.execute(
            "INSERT INTO transactions (account_number, type, amount) VALUES (?, ?, ?)",
            (user["account_number"], "deposit", amount),
        )
        conn.commit()
    except Exception as e:
        conn.rollback()
        print(f"Error: Deposit failed and was rolled back ({e}).")
        return None

    user["balance"] = new_balance
    print(f"Deposit successful. New balance: {new_balance:,.2f} naira")
    time.sleep(1)
    return new_balance


def withdraw(conn, user):
    """
    Prompts for a withdrawal amount, validates against the current balance,
    updates the balance, and logs the transaction.
    Returns the new balance, or None if the user cancels or input is invalid.
    """
    print("\n--- Withdrawal ---")
    amount_str = input("Enter amount to withdraw (or 'cancel'): ")

    if amount_str.strip().lower() == "cancel":
        return None

    ok, result = validators.validate_withdrawal(amount_str, user["balance"])
    if not ok:
        print(f"Error: {result}")
        return None

    amount = result
    new_balance = user["balance"] - amount

    try:
        cursor = conn.cursor()
        cursor.execute(
            "UPDATE users SET balance = ? WHERE account_number = ?",
            (new_balance, user["account_number"]),
        )
        cursor.execute(
            "INSERT INTO transactions (account_number, type, amount) VALUES (?, ?, ?)",
            (user["account_number"], "withdrawal", amount),
        )
        conn.commit()
    except Exception as e:
        conn.rollback()
        print(f"Error: Withdrawal failed and was rolled back ({e}).")
        return None

    user["balance"] = new_balance
    print(f"Withdrawal successful. New balance: {new_balance:,.2f} naira")
    time.sleep(1)
    return new_balance


def check_balance(conn, user):
    """Displays the logged-in user's current balance (freshly read from the DB)."""
    cursor = conn.cursor()
    cursor.execute("SELECT balance FROM users WHERE account_number = ?", (user["account_number"],))
    row = cursor.fetchone()

    if row is None:
        print("Error: Could not find your account.")
        return None

    balance = row[0]
    user["balance"] = balance  # keep the in-memory session in sync

    print(f"\nYour current balance is: {balance:,.2f} naira")
    time.sleep(1)
    return balance


def show_account_details(conn, user):
    """Displays the logged-in user's full name, username, and account number."""
    cursor = conn.cursor()
    cursor.execute(
        "SELECT full_name, username, account_number, balance FROM users WHERE account_number = ?",
        (user["account_number"],),
    )
    row = cursor.fetchone()

    if row is None:
        print("Error: Could not find your account.")
        return None

    full_name, username, account_number, balance = row
    print("\n--- Account Details ---")
    print(f"Full Name:      {full_name}")
    print(f"Username:       {username}")
    print(f"Account Number: {account_number}")
    print(f"Balance:        {balance:,.2f} naira")
    time.sleep(1)


def transfer(conn, user):
    """
    Prompts for a recipient account number and amount, validates both,
    then moves the money atomically: sender is debited, recipient is
    credited, and one transaction row is logged for each side. If any
    step fails, both balance changes are rolled back together.
    Returns the sender's new balance, or None if cancelled/invalid.
    """
    print("\n--- Transfer ---")
    recipient_input = input("Enter recipient's account number (or 'cancel'): ")

    if recipient_input.strip().lower() == "cancel":
        return None

    ok, result = validators.validate_transfer_recipient(
        conn, recipient_input, user["account_number"]
    )
    if not ok:
        print(f"Error: {result}")
        return None

    recipient_account = result

    amount_str = input("Enter amount to transfer (or 'cancel'): ")
    if amount_str.strip().lower() == "cancel":
        return None

    ok, result = validators.validate_transfer_amount(amount_str, user["balance"])
    if not ok:
        print(f"Error: {result}")
        return None

    amount = result
    sender_new_balance = user["balance"] - amount

    try:
        cursor = conn.cursor()

        # Debit sender
        cursor.execute(
            "UPDATE users SET balance = ? WHERE account_number = ?",
            (sender_new_balance, user["account_number"]),
        )

        # Credit recipient (read-then-write, inside the same transaction)
        cursor.execute(
            "SELECT balance FROM users WHERE account_number = ?", (recipient_account,)
        )
        recipient_balance = cursor.fetchone()[0]
        recipient_new_balance = recipient_balance + amount
        cursor.execute(
            "UPDATE users SET balance = ? WHERE account_number = ?",
            (recipient_new_balance, recipient_account),
        )

        # Log both sides of the transfer
        cursor.execute(
            "INSERT INTO transactions (account_number, type, amount, related_account) "
            "VALUES (?, ?, ?, ?)",
            (user["account_number"], "transfer_out", amount, recipient_account),
        )
        cursor.execute(
            "INSERT INTO transactions (account_number, type, amount, related_account) "
            "VALUES (?, ?, ?, ?)",
            (recipient_account, "transfer_in", amount, user["account_number"]),
        )

        conn.commit()
    except Exception as e:
        conn.rollback()
        print(f"Error: Transfer failed and was rolled back ({e}).")
        return None

    user["balance"] = sender_new_balance
    print(f"Transfer successful. {amount:,.2f} naira sent to account {recipient_account}.")
    print(f"New balance: {sender_new_balance:,.2f} naira")
    time.sleep(1)
    return sender_new_balance


def show_transaction_history(conn, user):
    """Displays every transaction for the logged-in user, most recent first."""
    cursor = conn.cursor()
    cursor.execute(
        "SELECT type, amount, related_account, timestamp FROM transactions "
        "WHERE account_number = ? ORDER BY timestamp DESC, id DESC",
        (user["account_number"],),
    )
    rows = cursor.fetchall()

    print("\n--- Transaction History ---")

    if not rows:
        print("You have no transactions yet.")
        time.sleep(1)
        return

    labels = {
        "deposit": "Deposit",
        "withdrawal": "Withdrawal",
        "transfer_out": "Transfer sent to",
        "transfer_in": "Transfer received from",
    }

    for tx_type, amount, related_account, timestamp in rows:
        label = labels.get(tx_type, tx_type)
        if tx_type in ("transfer_out", "transfer_in"):
            print(f"[{timestamp}] {label} {related_account}: {amount:,.2f} naira")
        else:
            print(f"[{timestamp}] {label}: {amount:,.2f} naira")

    time.sleep(1)
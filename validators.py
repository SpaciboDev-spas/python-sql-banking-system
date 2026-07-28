"""
validators.py
All input validation for the banking app lives here.

Convention used throughout:
    Every function returns a tuple: (ok, result)
        - if ok is True  -> result is the cleaned/parsed value (str, float, etc.)
        - if ok is False -> result is a human-readable error message

This keeps calling code simple:
    ok, result = validate_amount(user_input)
    if not ok:
        print(result)
        continue
    amount = result
"""

import re
import random
import string

MIN_INITIAL_DEPOSIT = 2000
SPECIAL_CHARACTERS = string.punctuation  # !"#$%&'()*+,-./:;<=>?@[\]^_`{|}~


# ---------------------------------------------------------------------------
# FORMAT VALIDATORS (no database access needed)
# ---------------------------------------------------------------------------

def validate_full_name(name):
    """Full name: alphabetic characters and spaces only, 4-255 chars, not empty."""
    if name is None or name.strip() == "":
        return False, "Full name cannot be empty."

    name = name.strip()

    if not re.fullmatch(r"[A-Za-z ]+", name):
        return False, "Full name can only contain letters and spaces."

    if len(name) < 4:
        return False, "Full name must be at least 4 characters long."

    if len(name) > 255:
        return False, "Full name cannot exceed 255 characters."

    return True, name


def validate_username_format(username):
    """Username: 3-20 chars, alphanumeric + underscores only, not empty."""
    if username is None or username.strip() == "":
        return False, "Username cannot be empty."

    username = username.strip()

    if not re.fullmatch(r"[A-Za-z0-9_]+", username):
        return False, "Username can only contain letters, numbers, and underscores."

    if len(username) < 3 or len(username) > 20:
        return False, "Username must be between 3 and 20 characters long."

    return True, username


def validate_password_format(password):
    """
    Password: 8-30 chars, at least one uppercase, one lowercase,
    one digit, and one special character.
    """
    if password is None or password.strip() == "":
        return False, "Password cannot be empty."

    if len(password) < 8:
        return False, "Password must be at least 8 characters long."

    if len(password) > 30:
        return False, "Password cannot exceed 30 characters."

    if not re.search(r"[A-Z]", password):
        return False, "Password must contain at least one uppercase letter."

    if not re.search(r"[a-z]", password):
        return False, "Password must contain at least one lowercase letter."

    if not re.search(r"[0-9]", password):
        return False, "Password must contain at least one number."

    if not any(char in SPECIAL_CHARACTERS for char in password):
        return False, "Password must contain at least one special character."

    return True, password


def validate_initial_deposit(deposit_str):
    """Initial deposit: numeric, positive, and at least MIN_INITIAL_DEPOSIT."""
    if deposit_str is None or deposit_str.strip() == "":
        return False, "Initial deposit cannot be empty."

    try:
        amount = float(deposit_str.strip())
    except ValueError:
        return False, "Initial deposit must be a numeric value."

    if amount < 0:
        return False, "Initial deposit cannot be negative."

    if amount < MIN_INITIAL_DEPOSIT:
        return False, f"Initial deposit must be at least {MIN_INITIAL_DEPOSIT} naira."

    return True, amount


def validate_amount(amount_str):
    """
    Generic positive-amount validator, used for deposits, withdrawals,
    and transfers. Balance-sufficiency checks happen separately, since
    that requires knowing the user's current balance.
    """
    if amount_str is None or amount_str.strip() == "":
        return False, "Amount cannot be empty."

    try:
        amount = float(amount_str.strip())
    except ValueError:
        return False, "Amount must be a numeric value."

    if amount <= 0:
        return False, "Amount must be a positive number."

    return True, amount


def validate_account_number_format(account_number_str):
    """Account number must be an 8-digit numeric string."""
    if account_number_str is None or account_number_str.strip() == "":
        return False, "Account number cannot be empty."

    account_number_str = account_number_str.strip()

    if not account_number_str.isdigit():
        return False, "Account number must be numeric."

    if len(account_number_str) != 8:
        return False, "Account number must be exactly 8 digits."

    return True, account_number_str


# ---------------------------------------------------------------------------
# DATABASE-DEPENDENT VALIDATORS
# ---------------------------------------------------------------------------

def is_username_taken(conn, username):
    """Returns True if the username already exists in the users table."""
    cursor = conn.cursor()
    cursor.execute("SELECT 1 FROM users WHERE username = ?", (username,))
    return cursor.fetchone() is not None


def username_exists(conn, username):
    """Used at login time to confirm the username is registered."""
    return is_username_taken(conn, username)


def account_number_exists(conn, account_number):
    """Returns True if the account number exists in the users table."""
    cursor = conn.cursor()
    cursor.execute("SELECT 1 FROM users WHERE account_number = ?", (account_number,))
    return cursor.fetchone() is not None


def generate_account_number(conn):
    """
    Generates a random 8-digit account number that does not already
    belong to an existing user. Retries until a unique one is found.
    """
    while True:
        candidate = "".join(random.choices(string.digits, k=8))
        if not account_number_exists(conn, candidate):
            return candidate


def validate_transfer_recipient(conn, recipient_account_number, sender_account_number):
    """
    Validates a transfer recipient:
        - must be a valid 8-digit account number
        - must exist in the database
        - must not be the sender's own account
    """
    ok, result = validate_account_number_format(recipient_account_number)
    if not ok:
        return False, result

    recipient_account_number = result

    if recipient_account_number == sender_account_number:
        return False, "You cannot transfer money to your own account."

    if not account_number_exists(conn, recipient_account_number):
        return False, "Recipient account number does not exist."

    return True, recipient_account_number


def validate_withdrawal(amount_str, current_balance):
    """Validates a withdrawal amount against the user's current balance."""
    ok, result = validate_amount(amount_str)
    if not ok:
        return False, result

    amount = result
    if amount > current_balance:
        return False, "Insufficient balance for this withdrawal."

    return True, amount


def validate_transfer_amount(amount_str, current_balance):
    """Validates a transfer amount against the sender's current balance."""
    ok, result = validate_amount(amount_str)
    if not ok:
        return False, result

    amount = result
    if amount > current_balance:
        return False, "Insufficient balance for this transfer."

    return True, amount
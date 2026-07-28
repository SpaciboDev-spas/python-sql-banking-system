"""
auth.py
Handles password security, user registration, and login.

Password storage approach:
    We use hashlib's pbkdf2_hmac (SHA-256, 100,000 iterations) with a
    random salt per user. This is a standard-library-only approach, so
    no external packages need to be installed. The stored value is
    "salt_hex$hash_hex" so the salt travels with the hash in one field.
"""

import hashlib
import os
import time
from getpass import getpass

import validators


# ---------------------------------------------------------------------------
# PASSWORD HASHING
# ---------------------------------------------------------------------------

def hash_password(password):
    """Hashes a password with a fresh random salt. Returns 'salt$hash' (hex)."""
    salt = os.urandom(16)
    hashed = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 100_000)
    return f"{salt.hex()}${hashed.hex()}"


def verify_password(password, stored_value):
    """Checks a plaintext password against a stored 'salt$hash' value."""
    try:
        salt_hex, hash_hex = stored_value.split("$")
    except ValueError:
        return False  # stored value is malformed / corrupted

    salt = bytes.fromhex(salt_hex)
    new_hash = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 100_000)
    return new_hash.hex() == hash_hex


# ---------------------------------------------------------------------------
# REGISTRATION
# ---------------------------------------------------------------------------

def register_user(conn):
    """
    Walks the user through registration, re-prompting on invalid input.
    Returns True if a new account was created, False if the user aborts.
    """
    print("\n--- Create a New Account ---")

    # Full name
    while True:
        full_name = input("Enter your full name: ")
        ok, result = validators.validate_full_name(full_name)
        if ok:
            full_name = result
            break
        print(f"Error: {result}")

    # Username (format + uniqueness)
    while True:
        username = input("Choose a username: ")
        ok, result = validators.validate_username_format(username)
        if not ok:
            print(f"Error: {result}")
            continue
        username = result
        if validators.is_username_taken(conn, username):
            print("Error: That username is already taken. Please choose another.")
            continue
        break

    # Password (blind typing via getpass, format-checked)
    while True:
        password = getpass("Choose a password: ")
        ok, result = validators.validate_password_format(password)
        if not ok:
            print(f"Error: {result}")
            continue
        confirm = getpass("Confirm password: ")
        if password != confirm:
            print("Error: Passwords do not match. Please try again.")
            continue
        break

    # Initial deposit
    while True:
        deposit_str = input("Enter initial deposit amount (min 2000 naira): ")
        ok, result = validators.validate_initial_deposit(deposit_str)
        if ok:
            initial_deposit = result
            break
        print(f"Error: {result}")

    # Generate a unique account number and save everything
    account_number = validators.generate_account_number(conn)
    password_hash = hash_password(password)

    cursor = conn.cursor()
    cursor.execute(
        """
        INSERT INTO users (full_name, username, password_hash, account_number, balance)
        VALUES (?, ?, ?, ?, ?)
        """,
        (full_name, username, password_hash, account_number, initial_deposit),
    )
    conn.commit()

    print("\nAccount created successfully!")
    print(f"Your account number is: {account_number}")
    print("Please remember this — you'll need it for transfers and account lookups.")
    time.sleep(1.5)

    return True


# ---------------------------------------------------------------------------
# LOGIN
# ---------------------------------------------------------------------------

def login_user(conn):
    """
    Walks the user through login.
    Returns a dict with the user's info on success, or None if they abort.
    Type 'exit' at the username prompt to cancel and go back.
    """
    print("\n--- Log In ---")

    while True:
        username = input("Username (or 'exit' to cancel): ").strip()
        if username.lower() == "exit":
            return None

        ok, result = validators.validate_username_format(username)
        if not ok:
            print(f"Error: {result}")
            continue
        username = result

        if not validators.username_exists(conn, username):
            print("Error: No account found with that username.")
            continue

        password = getpass("Password: ")
        if password.strip() == "":
            print("Error: Password cannot be blank.")
            continue

        cursor = conn.cursor()
        cursor.execute(
            "SELECT id, full_name, username, password_hash, account_number, balance "
            "FROM users WHERE username = ?",
            (username,),
        )
        row = cursor.fetchone()

        if row is None or not verify_password(password, row[3]):
            print("Error: Incorrect username or password.")
            continue

        print(f"\nWelcome back, {row[1]}!")
        time.sleep(1)

        return {
            "id": row[0],
            "full_name": row[1],
            "username": row[2],
            "account_number": row[4],
            "balance": row[5],
        }

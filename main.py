"""
main.py
Entry point for the banking application.

Flow:
    Main menu (not logged in): Register / Login / Exit
    Session menu (logged in):  Deposit / Withdraw / Balance / History /
                                Transfer / Account Details / Logout

A user can only reach the session menu functions after a successful
login, which enforces "must be logged in" for all banking operations.
"""

import time
import database
import auth
import transactions


def main_menu(conn):
    """The entry menu: register, log in, or exit the program."""
    while True:
        print("\n===== Welcome to the Bank =====")
        print("1. Register")
        print("2. Login")
        print("3. Exit")

        choice = input("Choose an option: ").strip()

        if choice == "1":
            if auth.register_user(conn):
                print("Please log in with your new account.")
                time.sleep(1)
                user = auth.login_user(conn)
                if user:
                    session_menu(conn, user)

        elif choice == "2":
            user = auth.login_user(conn)
            if user:
                session_menu(conn, user)

        elif choice == "3":
            print("Thank you for banking with us. Goodbye!")
            break

        else:
            print("Invalid option. Please choose 1, 2, or 3.")


def session_menu(conn, user):
    """
    The logged-in menu. `user` is only reachable here, so every operation
    below is guaranteed to be performed by an authenticated session.
    """
    while True:
        print(f"\n===== Main Menu ({user['username']}) =====")
        print("1. Deposit")
        print("2. Withdraw")
        print("3. Check Balance")
        print("4. Transaction History")
        print("5. Transfer")
        print("6. Account Details")
        print("7. Logout")

        choice = input("Choose an option: ").strip()

        if choice == "1":
            transactions.deposit(conn, user)
        elif choice == "2":
            transactions.withdraw(conn, user)
        elif choice == "3":
            transactions.check_balance(conn, user)
        elif choice == "4":
            transactions.show_transaction_history(conn, user)
        elif choice == "5":
            transactions.transfer(conn, user)
        elif choice == "6":
            transactions.show_account_details(conn, user)
        elif choice == "7":
            print(f"Goodbye, {user['full_name']}. You have been logged out.")
            time.sleep(1)
            break
        else:
            print("Invalid option. Please choose a number between 1 and 7.")


if __name__ == "__main__":
    database.create_tables()
    connection = database.get_connection()
    try:
        main_menu(connection)
    finally:
        connection.close()

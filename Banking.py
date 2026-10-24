import json
import time
import getpass
import hashlib
import random
from datetime import datetime

# Store admin credentials
ADMIN_NAME = "James Mwanri"
# Admin password stored securely as SHA-256 hash (Original: "Password")
ADMIN_PASSWORD_HASH = hashlib.sha256("Password".encode('utf-8')).hexdigest()

# File to store customer data
DATA_FILE = "customers_data.json"


def hash_password(password: str) -> str:
    """Hashes a password using SHA-256."""
    return hashlib.sha256(password.encode('utf-8')).hexdigest()


def get_valid_float(prompt: str, min_value: float = 0.01) -> float:
    """Prompt user until a valid positive float is entered."""
    while True:
        try:
            val = float(input(prompt).strip())
            if val < min_value:
                print(f"Amount must be at least {min_value:.2f}.")
                continue
            return val
        except ValueError:
            print("Invalid input. Please enter a numeric amount.")


def get_non_empty_string(prompt: str) -> str:
    """Prompt user until a non-empty string is entered."""
    while True:
        val = input(prompt).strip()
        if val:
            return val
        print("Input cannot be empty. Please try again.")


def secure_input(prompt: str = "Enter password: ") -> str:
    """Cross-platform secure password input."""
    return getpass.getpass(prompt)


class Transaction:
    """Represents an individual banking transaction."""
    def __init__(self, tx_type: str, amount: float, balance_after: float, details: str = ""):
        self.timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        self.tx_type = tx_type
        self.amount = amount
        self.balance_after = balance_after
        self.details = details

    def to_dict(self) -> dict:
        return {
            "timestamp": self.timestamp,
            "type": self.tx_type,
            "amount": self.amount,
            "balance_after": self.balance_after,
            "details": self.details
        }

    @classmethod
    def from_dict(cls, data: dict):
        tx = cls(
            tx_type=data.get("type", "Unknown"),
            amount=data.get("amount", 0.0),
            balance_after=data.get("balance_after", 0.0),
            details=data.get("details", "")
        )
        tx.timestamp = data.get("timestamp", tx.timestamp)
        return tx


class Customer:
    """Represents a bank customer account."""
    def __init__(self, name: str, account_number: str, account_type: str, balance: float, password_hash: str, transactions: list = None):
        self.name = name
        self.account_number = account_number
        self.account_type = account_type
        self.balance = balance
        self.password_hash = password_hash
        self.transactions = transactions if transactions is not None else []

    def verify_password(self, password: str) -> bool:
        return self.password_hash == hash_password(password)

    def add_transaction(self, tx_type: str, amount: float, details: str = ""):
        tx = Transaction(tx_type, amount, self.balance, details)
        self.transactions.append(tx.to_dict())

    def deposit(self, amount: float) -> bool:
        if amount <= 0:
            print("Deposit amount must be greater than zero.")
            return False
        self.balance += amount
        self.add_transaction("Deposit", amount, "Cash Deposit")
        print(f"Successfully deposited ${amount:,.2f}. New Balance: ${self.balance:,.2f}")
        return True

    def withdraw(self, amount: float) -> bool:
        if amount <= 0:
            print("Withdrawal amount must be greater than zero.")
            return False
        if amount > self.balance:
            print(f"Insufficient funds. Current Balance: ${self.balance:,.2f}")
            return False
        self.balance -= amount
        self.add_transaction("Withdrawal", amount, "Cash Withdrawal")
        print(f"Successfully withdrew ${amount:,.2f}. Remaining Balance: ${self.balance:,.2f}")
        return True

    def transfer(self, target_customer: 'Customer', amount: float) -> bool:
        if amount <= 0:
            print("Transfer amount must be greater than zero.")
            return False
        if amount > self.balance:
            print(f"Insufficient balance. Current Balance: ${self.balance:,.2f}")
            return False

        self.balance -= amount
        self.add_transaction("Transfer Out", amount, f"Transferred to Acc #{target_customer.account_number} ({target_customer.name})")

        target_customer.balance += amount
        target_customer.add_transaction("Transfer In", amount, f"Received from Acc #{self.account_number} ({self.name})")

        print(f"Successfully transferred ${amount:,.2f} to {target_customer.name} (Acc #{target_customer.account_number}).")
        print(f"Your Remaining Balance: ${self.balance:,.2f}")
        return True

    def display_history(self):
        print(f"\n--- Transaction History for {self.name} (Acc #{self.account_number}) ---")
        if not self.transactions:
            print("No transactions recorded yet.")
            return
        print(f"{'Timestamp':<20} | {'Type':<15} | {'Amount':<12} | {'Balance After':<14} | {'Details'}")
        print("-" * 80)
        for tx in self.transactions:
            amt = f"${tx['amount']:,.2f}"
            bal = f"${tx['balance_after']:,.2f}"
            print(f"{tx['timestamp']:<20} | {tx['type']:<15} | {amt:<12} | {bal:<14} | {tx.get('details', '')}")

    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "type": self.account_type,
            "balance": self.balance,
            "password_hash": self.password_hash,
            "transactions": self.transactions
        }

    @classmethod
    def from_dict(cls, acc_num: str, data: dict):
        # Backward compatibility for plain-text password and missing transactions
        pwd_hash = data.get("password_hash")
        if not pwd_hash and "password" in data:
            pwd_hash = hash_password(data["password"])

        return cls(
            name=data.get("name", "Unknown"),
            account_number=acc_num,
            account_type=data.get("type", "Savings"),
            balance=float(data.get("balance", 0.0)),
            password_hash=pwd_hash or "",
            transactions=data.get("transactions", [])
        )


class Bank:
    """Manages bank operations, data persistence, and customer accounts."""
    def __init__(self, data_file: str = DATA_FILE):
        self.data_file = data_file
        self.customers: dict[str, Customer] = {}
        self.load_customers()

    def save_customers(self):
        """Saves customers data to JSON file."""
        data = {acc_num: customer.to_dict() for acc_num, customer in self.customers.items()}
        try:
            with open(self.data_file, 'w') as file:
                json.dump(data, file, indent=4)
            print("Customer data saved successfully.")
        except Exception as e:
            print(f"Error saving customer data: {e}")

    def load_customers(self):
        """Loads customers data from JSON file with migration support."""
        self.customers = {}
        try:
            with open(self.data_file, 'r') as file:
                raw_data = json.load(file)
                for acc_num, details in raw_data.items():
                    self.customers[acc_num] = Customer.from_dict(acc_num, details)
            print("Customer data loaded successfully.")
        except FileNotFoundError:
            print("No existing customer data file found. Starting fresh.")
        except json.JSONDecodeError:
            print("Data file is corrupted. Starting fresh.")

    def generate_account_number(self) -> str:
        """Generates a unique 6-digit account number."""
        while True:
            acc_num = str(random.randint(100000, 999999))
            if acc_num not in self.customers:
                return acc_num

    def register_customer(self):
        print("\n--- Registering New Customer ---")
        name = get_non_empty_string("Enter your full name: ")
        acc_type = get_non_empty_string("Enter account type (e.g., Savings, Checking): ")
        initial_amount = get_valid_float("Enter initial deposit amount ($): ", min_value=0.0)

        while True:
            password = secure_input("Create a password for your account: ")
            if len(password) < 4:
                print("Password must be at least 4 characters long.")
                continue
            confirm_pwd = secure_input("Confirm your password: ")
            if password != confirm_pwd:
                print("Passwords do not match. Please try again.")
                continue
            break

        acc_num = self.generate_account_number()
        pwd_hash = hash_password(password)
        customer = Customer(name, acc_num, acc_type, initial_amount, pwd_hash)
        
        if initial_amount > 0:
            customer.add_transaction("Initial Deposit", initial_amount, "Account Opening")

        self.customers[acc_num] = customer
        self.save_customers()

        print(f"\nSuccess! Customer '{name}' registered successfully.")
        print(f"Your assigned Account Number is: {acc_num}")
        print("Please save your account number to login.")

    def customer_login(self) -> Customer | None:
        print("\n--- Customer Login ---")
        acc_num = input("Enter your account number: ").strip()
        if acc_num in self.customers:
            customer = self.customers[acc_num]
            password = secure_input("Enter your password: ")
            if customer.verify_password(password):
                print(f"\nWelcome back, {customer.name}!")
                return customer
            else:
                print("Incorrect password. Access denied.")
        else:
            print("Account number not found.")
        return None

    def admin_login(self) -> bool:
        print("\n--- Admin Login ---")
        name = input("Enter admin name: ").strip()
        password = secure_input("Enter admin password: ")
        if name == ADMIN_NAME and hash_password(password) == ADMIN_PASSWORD_HASH:
            print("\nAdmin logged in successfully!")
            return True
        else:
            print("Invalid admin credentials. Access denied.")
            return False

    def view_all_customers(self):
        print("\n--- Registered Customers ---")
        if self.customers:
            print(f"{'Acc Number':<12} | {'Name':<20} | {'Type':<10} | {'Balance'}")
            print("-" * 55)
            for acc_num, cust in self.customers.items():
                print(f"{acc_num:<12} | {cust.name:<20} | {cust.account_type:<10} | ${cust.balance:,.2f}")
        else:
            print("No customer accounts registered yet.")

    def delete_customer(self):
        print("\n--- Delete Customer Account ---")
        acc_num = input("Enter account number to delete: ").strip()
        if acc_num in self.customers:
            cust = self.customers[acc_num]
            confirm = input(f"Are you sure you want to delete account #{acc_num} ({cust.name})? (yes/no): ").strip().lower()
            if confirm in ('yes', 'y'):
                del self.customers[acc_num]
                self.save_customers()
                print(f"Customer account #{acc_num} deleted successfully.")
            else:
                print("Deletion cancelled.")
        else:
            print("Customer account not found.")

    def view_bank_summary(self):
        print("\n--- Bank Summary ---")
        total_customers = len(self.customers)
        total_funds = sum(cust.balance for cust in self.customers.values())
        print(f"Total Active Accounts: {total_customers}")
        print(f"Total Bank Deposits:   ${total_funds:,.2f}")


def customer_menu(bank: Bank, customer: Customer):
    while True:
        print(f"\n=== Customer Menu ({customer.name} - Acc #{customer.account_number}) ===")
        print("1. Check Balance")
        print("2. Deposit Funds")
        print("3. Withdraw Funds")
        print("4. Transfer Funds")
        print("5. View Transaction History")
        print("6. Logout")
        choice = input("Choose an option (1-6): ").strip()

        if choice == "1":
            print(f"\nYour current balance is: ${customer.balance:,.2f}")

        elif choice == "2":
            amount = get_valid_float("Enter deposit amount ($): ")
            if customer.deposit(amount):
                bank.save_customers()

        elif choice == "3":
            amount = get_valid_float("Enter withdrawal amount ($): ")
            if customer.withdraw(amount):
                bank.save_customers()

        elif choice == "4":
            print("\n--- Fund Transfer ---")
            target_acc = input("Enter recipient's account number: ").strip()
            if target_acc == customer.account_number:
                print("You cannot transfer funds to your own account.")
            elif target_acc in bank.customers:
                target_customer = bank.customers[target_acc]
                amount = get_valid_float(f"Enter amount to transfer to {target_customer.name} ($): ")
                if customer.transfer(target_customer, amount):
                    bank.save_customers()
            else:
                print("Recipient account number not found.")

        elif choice == "5":
            customer.display_history()

        elif choice == "6":
            print(f"Logged out of account #{customer.account_number}.")
            break

        else:
            print("Invalid option. Please choose between 1 and 6.")


def admin_menu(bank: Bank):
    while True:
        print("\n=== Admin Menu ===")
        print("1. View All Customers")
        print("2. View Bank Summary")
        print("3. Delete Customer Account")
        print("4. Logout")
        choice = input("Choose an option (1-4): ").strip()

        if choice == "1":
            bank.view_all_customers()
        elif choice == "2":
            bank.view_bank_summary()
        elif choice == "3":
            bank.delete_customer()
        elif choice == "4":
            print("Admin logged out.")
            break
        else:
            print("Invalid option. Please choose between 1 and 4.")


def main():
    bank = Bank()
    while True:
        print("\n==================================")
        print("   Welcome to the Banking System  ")
        print("==================================")
        print("1. Admin Login")
        print("2. Register New Customer")
        print("3. Customer Login")
        print("4. Exit")
        choice = input("Choose an option (1-4): ").strip()

        if choice == "1":
            if bank.admin_login():
                admin_menu(bank)

        elif choice == "2":
            bank.register_customer()

        elif choice == "3":
            customer = bank.customer_login()
            if customer:
                customer_menu(bank, customer)

        elif choice == "4":
            print("\nThank you for using the Banking System. Goodbye!")
            bank.save_customers()
            break

        else:
            print("Invalid choice. Please select 1, 2, 3, or 4.")


if __name__ == "__main__":
    main()


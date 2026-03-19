import faker
import random
import json

fake = faker.Faker()

NUM_USERS = 500
MAX_ACCOUNTS_PER_USER = 3
MIN_ACCOUNTS_PER_USER = 1
MAX_TRANSACTIONS = 10000
SUSPICIOUS_RATIO = 0.02  # 2% suspicious transactions

# Generate users
def generate_users(num_users):
    users = []
    for i in range(num_users):
        user = {
            "user_id": fake.uuid4(),
            "first_name": fake.first_name(),
            "last_name": fake.last_name(),
            "income": random.randint(30000, 200000),
            "ssn": fake.ssn()
        }
        users.append(user)
    return users

# Generate accounts
def generate_accounts(users):
    accounts = []
    for user in users:
        num_accounts = random.choices([1,2,3], weights=[0.7,0.2,0.1])[0]
        for _ in range(num_accounts):
            account = {
                "account_id": fake.uuid4(),
                "user_id": user["user_id"],
                "account_number": fake.bban(),
                "balance": random.randint(1000, 100000)
            }
            accounts.append(account)
    return accounts

# Generate transactions
def generate_transactions(accounts, users, max_transactions, suspicious_ratio):
    transactions = []
    suspicious_count = int(max_transactions * suspicious_ratio)
    normal_count = max_transactions - suspicious_count
    # Normal transactions
    for _ in range(normal_count):
        account = random.choice(accounts)
        user = next(u for u in users if u["user_id"] == account["user_id"])
        amount = random.randint(10, int(user["income"] * 0.5))
        transaction = {
            "transaction_id": fake.uuid4(),
            "account_id": account["account_id"],
            "amount": amount,
            "timestamp": fake.date_time_this_year().isoformat(),
            "type": random.choice(["credit", "debit"]),
        }
        transactions.append(transaction)
    # Suspicious transactions
    for _ in range(suspicious_count):
        account = random.choice(accounts)
        user = next(u for u in users if u["user_id"] == account["user_id"])
        amount = random.randint(int(user["income"] * 3), int(user["income"] * 5))
        transaction = {
            "transaction_id": fake.uuid4(),
            "account_id": account["account_id"],
            "amount": amount,
            "timestamp": fake.date_time_this_year().isoformat(),
            "type": random.choice(["credit", "debit"]),
        }
        transactions.append(transaction)
    random.shuffle(transactions)
    return transactions

if __name__ == "__main__":
    users = generate_users(NUM_USERS)
    accounts = generate_accounts(users)
    transactions = generate_transactions(accounts, users, MAX_TRANSACTIONS, SUSPICIOUS_RATIO)

    with open("../data_generation/users.json", "w") as f:
        json.dump(users, f, indent=2)
    with open("../data_generation/accounts.json", "w") as f:
        json.dump(accounts, f, indent=2)
    with open("../data_generation/transactions.json", "w") as f:
        json.dump(transactions, f, indent=2)

    print("Data generation complete.")
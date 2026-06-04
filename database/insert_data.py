import json
import os

from db_connection import get_db_connection

DATA_DIR = os.path.join(os.path.dirname(__file__), '../data_generation')


def load_json(filename):
    with open(os.path.join(DATA_DIR, filename), 'r') as f:
        return json.load(f)

def insert_data():
    conn = get_db_connection()
    cur = conn.cursor()

    users = load_json('users.json')
    accounts = load_json('accounts.json')
    transactions = load_json('transactions.json')

    for user in users:
        cur.execute("""
            INSERT INTO users (user_id, first_name, last_name, income, ssn)
            VALUES (%s, %s, %s, %s, %s)
            ON CONFLICT (user_id) DO NOTHING;
        """, (user['user_id'], user['first_name'], user['last_name'], user['income'], user['ssn']))

    for account in accounts:
        cur.execute("""
            INSERT INTO accounts (account_id, user_id, account_number, balance)
            VALUES (%s, %s, %s, %s)
            ON CONFLICT (account_id) DO NOTHING;
        """, (account['account_id'], account['user_id'], account['account_number'], account['balance']))

    for txn in transactions:
        cur.execute("""
            INSERT INTO transactions (transaction_id, account_id, amount, timestamp, type)
            VALUES (%s, %s, %s, %s, %s)
            ON CONFLICT (transaction_id) DO NOTHING;
        """, (txn['transaction_id'], txn['account_id'], txn['amount'], txn['timestamp'], txn['type']))

    conn.commit()
    cur.close()
    conn.close()
    print("Data inserted into database.")

if __name__ == "__main__":
    insert_data()
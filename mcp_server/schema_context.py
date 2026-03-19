# mcp_server/schema_context.py
#
# This is your data dictionary — a human-written description of your database.
# The LLM reads this instead of (or alongside) raw schema.
# Update this file whenever your schema changes.
# When you scale to many tables, see the "scaling" comment at the bottom.

DATA_DICTIONARY = {
    "users": {
        "description": "Contains one record per customer. This is the main identity table.",
        "columns": {
            "user_id":    "Unique identifier for the customer (UUID string). Primary key. Foreign key in all other tables.",
            "first_name": "Customer's first name.",
            "last_name":  "Customer's last name.",
            "income":     "Customer's ANNUAL income in dollars (not monthly). Divide by 12 for monthly comparison.",
            "ssn":        "Social security number. Sensitive — only include in output when explicitly required.",
        },
        "relationships": {
            "accounts":     "users.user_id = accounts.user_id (one user can have many accounts)",
            "transactions":  "users.user_id is not directly on transactions. Join via accounts: users → accounts → transactions",
        },
    },
    "accounts": {
        "description": "Each user can have one or more accounts (e.g. checking, savings).",
        "columns": {
            "account_id":     "Unique identifier for the account. Primary key.",
            "user_id":        "Foreign key to users.user_id.",
            "account_number": "Human-readable account number (string).",
            "balance":        "Current account balance in dollars (integer).",
        },
        "relationships": {
            "users":        "accounts.user_id = users.user_id",
            "transactions": "accounts.account_id = transactions.account_id (one account has many transactions)",
        },
    },
    "transactions": {
        "description": "Every financial transaction made on an account.",
        "columns": {
            "transaction_id": "Unique identifier for the transaction. Primary key.",
            "account_id":     "Foreign key to accounts.account_id.",
            "amount":         "Transaction amount in dollars (integer). Always positive — use 'type' to determine direction.",
            "timestamp":      "When the transaction occurred (timestamp without timezone).",
            "type":           "Transaction direction: 'credit' means money coming in, 'debit' means money going out.",
            "suspicious":     "Boolean flag. True if this transaction was previously flagged by another system.",
        },
        "relationships": {
            "accounts": "transactions.account_id = accounts.account_id",
            "users":    "No direct link. To get user info: JOIN accounts ON transactions.account_id = accounts.account_id, then JOIN users ON accounts.user_id = users.user_id",
        },
    },
}


def build_schema_context(table_names: list = None) -> str:
    """
    Builds a compact schema context string for the LLM prompt.
    Intentionally terse to stay within token limits.
    """
    tables = table_names or list(DATA_DICTIONARY.keys())
    lines = ["SCHEMA:"]

    for table in tables:
        if table not in DATA_DICTIONARY:
            continue
        info = DATA_DICTIONARY[table]
        cols = ", ".join(f"{col}" for col in info["columns"].keys())
        lines.append(f"  {table}({cols})")

    lines += [
        "",
        "RULES:",
        "- income is ANNUAL, use (income/12) for monthly.",
        "- transactions has no user_id, join: users->accounts->transactions.",
        "- amount is always positive, use type column (credit/debit) for direction.",
        "- JOIN key: users.user_id=accounts.user_id, accounts.account_id=transactions.account_id",
    ]

    # Add brief column notes only for commonly confused columns
    lines += [
        "",
        "COLUMN NOTES:",
    ]
    for table in tables:
        if table not in DATA_DICTIONARY:
            continue
        for col, desc in DATA_DICTIONARY[table]["columns"].items():
            lines.append(f"  {table}.{col}: {desc}")

    return "\n".join(lines)


# ── SCALING STRATEGY (for 100s of tables) ────────────────────────────────────
#
# When you have too many tables to fit in one prompt, you need semantic search
# to find only the relevant tables for a given scenario.
#
# Step 1: Store each table's description as an embedding in a vector DB (pgvector,
#         Pinecone, ChromaDB etc.)
#
# Step 2: When a user submits a scenario, embed the scenario text and search
#         for the most similar table descriptions.
#
# Step 3: Only pass those top-N tables to the LLM.
#
# Example with ChromaDB (free, runs locally):
#
#   from chromadb import Client
#   from sentence_transformers import SentenceTransformer
#
#   model = SentenceTransformer("all-MiniLM-L6-v2")
#   client = Client()
#   collection = client.get_or_create_collection("schema")
#
#   # Index once at startup:
#   for table, info in DATA_DICTIONARY.items():
#       embedding = model.encode(info["description"]).tolist()
#       collection.add(ids=[table], embeddings=[embedding], documents=[info["description"]])
#
#   # At query time:
#   def get_relevant_tables(scenario: str, top_k: int = 5) -> list:
#       query_embedding = model.encode(scenario).tolist()
#       results = collection.query(query_embeddings=[query_embedding], n_results=top_k)
#       return results["ids"][0]  # list of table names
#
#   # Then: build_schema_context(get_relevant_tables(scenario))
#
# For now with 3 tables, just call build_schema_context() with no arguments.

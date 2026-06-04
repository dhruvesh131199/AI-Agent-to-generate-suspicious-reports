import os

import psycopg2


def pg_connect_kwargs():
    kwargs = {
        "dbname": os.getenv("PGDATABASE", "accounts"),
        "user": os.getenv("PGUSER", "postgres"),
        "password": os.getenv("PGPASSWORD", "password"),
        "host": os.getenv("PGHOST", "localhost"),
        "port": os.getenv("PGPORT", "5432"),
    }
    sslmode = os.getenv("PGSSLMODE")
    if sslmode:
        kwargs["sslmode"] = sslmode
    return kwargs


def get_db_connection():
    return psycopg2.connect(**pg_connect_kwargs())

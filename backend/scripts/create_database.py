import sys

import psycopg

port = sys.argv[1] if len(sys.argv) > 1 else "5433"
with psycopg.connect(f"postgresql://postgres@127.0.0.1:{port}/postgres", autocommit=True) as conn:
    exists = conn.execute("SELECT 1 FROM pg_database WHERE datname = 'guardian'").fetchone()
    if not exists:
        conn.execute("CREATE DATABASE guardian")
        print("Created the guardian database")
    else:
        print("The guardian database already exists")

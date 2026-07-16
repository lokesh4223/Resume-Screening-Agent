"""Create the application database if it does not exist."""

import psycopg2
from psycopg2.extensions import ISOLATION_LEVEL_AUTOCOMMIT

PASSWORD = "loki@143"
DB_NAME = "resume_screening"

conn = psycopg2.connect(
    host="localhost",
    user="postgres",
    password=PASSWORD,
    dbname="postgres",
)
conn.set_isolation_level(ISOLATION_LEVEL_AUTOCOMMIT)
cur = conn.cursor()
cur.execute("SELECT 1 FROM pg_database WHERE datname = %s", (DB_NAME,))
if not cur.fetchone():
    cur.execute(f'CREATE DATABASE "{DB_NAME}"')
    print(f"Created database {DB_NAME}")
else:
    print(f"Database {DB_NAME} already exists")
cur.close()
conn.close()
print("DB connection OK")

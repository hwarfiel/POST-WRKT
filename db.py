import sqlite3

DB_NAME = "social_app.db"

def get_db():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row  # allows dict-like access
    return conn

def init_db():
    conn = get_db()
    cursor = conn.cursor()

    with open("schema.sql", "r") as f:
        schema = f.read()

    cursor.executescript(schema)
    conn.commit()
    conn.close()
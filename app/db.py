import os 
import sqlite3
from contextlib import contextmanager

#defining the database schema 
SCHEMA = """
CREATE TABLE IF NOT EXISTS urls (
    code TEXT PRIMARY KEY, 
    original_url TEXT NOT NULL UNIQUE, 
    clicks INTEGER NOT NULL DEFAULT 0, 
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
)
"""

#creating the database connection 
@contextmanager
def connect():
    conn = sqlite3.connect(
        os.environ.get("DATABASE_PATH", "urls.db")
    )
    conn.row_factory = sqlite3.Row

    try:
        with conn:
            yield conn
    finally:
        conn.close()

#initialize the database - creates table using the predefined schema
def init_db():
    with connect() as conn:
        conn.execute(SCHEMA)

#inserting a url - stores the short code and original url 
def insert_url(code, original_url):
    with connect() as conn:
        conn.execute(
            "INSERT INTO urls (code, original_url) VALUES (?, ?)", 
            (code, original_url)
        )

#retrieve a url by its short code - used when someone wants the shortened url
def get_by_code(code):
    with connect() as conn:
        return conn.execute(
            "SELECT * FROM urls WHERE code = ?", 
            (code,)
        ).fetchone()

#retrieve a record by its original url - used to check if a url has been shortened already or not
def get_by_url(original_url):
    with connect() as conn:
        return conn.execute(
            "SELECT * from urls WHERE original_url = ?", 
            (original_url,)
        ).fetchone()

#increment the click count
def increment_clicks(code):
    with connect() as conn:
        return conn.execute(
            "UPDATE urls SET clicks = clicks + 1 WHERE code = ?", 
            (code,)
        )
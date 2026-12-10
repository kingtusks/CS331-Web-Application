"""Database helpers. All SQL in this project is written by hand (no ORM) and always
uses %s placeholders, so user input is never pasted into a query string."""

import os
from contextlib import contextmanager
import pymysql
import pymysql.cursors
from pathlib import Path
from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent / ".env")

def _config():
    return dict(
        host=os.getenv("DB_HOST", "127.0.0.1"),
        port=int(os.getenv("DB_PORT", "3306")),
        user=os.getenv("DB_USER", "root"),
        password=os.getenv("DB_PASSWORD", ""),
        database=os.getenv("DB_NAME", "online_bookstore"),
        charset="utf8mb4",
        cursorclass=pymysql.cursors.DictCursor,
        autocommit=False,
    )


@contextmanager
def connection():
    """One connection = one transaction. Commits when the block ends normally and
    rolls back if anything inside it raises."""
    conn = pymysql.connect(**_config())
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def query_all(sql, params=()):
    with connection() as conn, conn.cursor() as cur:
        cur.execute(sql, params)
        return cur.fetchall()


def query_one(sql, params=()):
    with connection() as conn, conn.cursor() as cur:
        cur.execute(sql, params)
        return cur.fetchone()


def execute(sql, params=()):
    """Run a single write statement in its own transaction. Returns the new row id."""
    with connection() as conn, conn.cursor() as cur:
        cur.execute(sql, params)
        return cur.lastrowid

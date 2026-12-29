"""Чтение таблицы users через psycopg2."""

import os
import sys

import psycopg2
from dotenv import load_dotenv

load_dotenv()


def main() -> int:
    conn = None
    try:
        conn = psycopg2.connect(
            host=os.getenv("PGHOST"),
            port=os.getenv("PGPORT"),
            dbname=os.getenv("PGDATABASE"),
            user=os.getenv("PGUSER"),
            password=os.getenv("PGPASSWORD"),
        )
        with conn.cursor() as cur:
            cur.execute("SELECT * FROM users")
            for row in cur.fetchall():
                print(row)
    except psycopg2.Error as exc:
        print(f"Ошибка базы данных: {exc}", file=sys.stderr)
        return 1
    finally:
        if conn is not None:
            conn.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

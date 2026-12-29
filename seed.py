"""Добавление 5 пользователей и 4 заказов в PostgreSQL через psycopg2.

Все запросы параметризованные (%s). Вставка пользователей и заказов
выполняется одной транзакцией через `with conn:`: при ошибке на любом шаге
происходит откат, и в БД не остаётся частично добавленных данных.
"""

import os
import sys
from decimal import Decimal

import psycopg2
from dotenv import load_dotenv

load_dotenv()

# (имя, возраст)
NEW_USERS = [
    ("Дмитрий", 28),
    ("Ольга", 34),
    ("Сергей", 41),
    ("Мария", 23),
    ("Алексей", 30),
]

# (индекс пользователя в NEW_USERS, сумма заказа) — заказы у 4 разных пользователей
NEW_ORDERS = [
    (0, Decimal("1499.90")),
    (1, Decimal("2500.00")),
    (2, Decimal("780.50")),
    (3, Decimal("4100.00")),
]


def main() -> int:
    conn = None
    user_ids: list[int] = []
    order_ids: list[int] = []
    try:
        conn = psycopg2.connect(
            host=os.getenv("PGHOST"),
            port=os.getenv("PGPORT"),
            dbname=os.getenv("PGDATABASE"),
            user=os.getenv("PGUSER"),
            password=os.getenv("PGPASSWORD"),
        )
        with conn:
            with conn.cursor() as cur:
                for name, age in NEW_USERS:
                    cur.execute(
                        "INSERT INTO users (name, age) VALUES (%s, %s) RETURNING id",
                        (name, age),
                    )
                    user_ids.append(cur.fetchone()[0])

                for user_index, amount in NEW_ORDERS:
                    cur.execute(
                        "INSERT INTO orders (user_id, amount) VALUES (%s, %s) RETURNING id",
                        (user_ids[user_index], amount),
                    )
                    order_ids.append(cur.fetchone()[0])
    except psycopg2.Error as exc:
        print(f"Ошибка базы данных: {exc}", file=sys.stderr)
        return 1
    finally:
        if conn is not None:
            conn.close()

    print(f"Добавлено пользователей: {len(user_ids)}")
    for user_id, (name, age) in zip(user_ids, NEW_USERS):
        print(f"  id={user_id}: {name}, {age}")
    print(f"Добавлено заказов: {len(order_ids)}")
    for order_id, (user_index, amount) in zip(order_ids, NEW_ORDERS):
        print(f"  id={order_id}: user_id={user_ids[user_index]}, сумма={amount}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

"""Добавление заказов существующим пользователям.

Каждому клиенту из таблицы users добавляется случайное количество заказов
от 1 до MAX_ORDERS (по умолчанию 3). Суммы заказов тоже случайные.

Примеры:
    python add_orders.py        # до 3 заказов каждому клиенту
    python add_orders.py 5      # до 5 заказов каждому клиенту
"""

import argparse
import os
import random
import sys
from decimal import Decimal

import psycopg2
from dotenv import load_dotenv

load_dotenv()

DEFAULT_MAX_ORDERS = 3


def positive_int(value: str) -> int:
    """Проверяет, что аргумент — целое число >= 1."""
    try:
        number = int(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError(f"ожидается целое число, получено: {value!r}") from exc
    if number < 1:
        raise argparse.ArgumentTypeError("максимальное количество заказов должно быть >= 1")
    return number


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Добавляет заказы существующим пользователям из таблицы users."
    )
    parser.add_argument(
        "max_orders",
        nargs="?",
        type=positive_int,
        default=DEFAULT_MAX_ORDERS,
        metavar="MAX_ORDERS",
        help="максимальное количество заказов для каждого клиента (по умолчанию: 3)",
    )
    return parser.parse_args(argv)


def random_amount() -> Decimal:
    """Случайная сумма заказа от 100.00 до 50000.00 с двумя знаками после запятой."""
    return Decimal(random.randint(10_000, 5_000_000)) / Decimal(100)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    conn = None
    added: list[tuple[str, int]] = []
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
                cur.execute("SELECT id, name FROM users ORDER BY id")
                users = cur.fetchall()
                if not users:
                    print("В таблице users нет пользователей — добавлять заказы некому.", file=sys.stderr)
                    return 1

                for user_id, name in users:
                    orders_count = random.randint(1, args.max_orders)
                    for _ in range(orders_count):
                        cur.execute(
                            "INSERT INTO orders (user_id, amount) VALUES (%s, %s)",
                            (user_id, random_amount()),
                        )
                    added.append((name, orders_count))
    except psycopg2.Error as exc:
        print(f"Ошибка базы данных: {exc}", file=sys.stderr)
        return 1
    finally:
        if conn is not None:
            conn.close()

    print(f"Максимум заказов на клиента: {args.max_orders}")
    for name, orders_count in added:
        print(f"  {name}: +{orders_count}")
    print(f"Всего добавлено заказов: {sum(count for _, count in added)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

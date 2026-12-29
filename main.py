"""Чтение таблицы users и заказов по клиентам через psycopg2."""

import os
import sys

import psycopg2
from dotenv import load_dotenv
from psycopg2 import sql

load_dotenv()

TABLES = ("users", "orders")

MENU = """
Меню:
  1 - Полная информация о клиентах и заказах
  2 - Сводная информация (сумма заказов по каждому клиенту)
  0 - Выход
"""


def get_existing_tables(cur: psycopg2.extensions.cursor) -> set[str]:
    """Возвращает множество таблиц из TABLES, существующих в схеме public."""
    cur.execute(
        "SELECT table_name FROM information_schema.tables "
        "WHERE table_schema = 'public' AND table_name IN %s",
        (TABLES,),
    )
    return {row[0] for row in cur.fetchall()}


def print_table(cur: psycopg2.extensions.cursor, table: str) -> None:
    """Печатает все строки таблицы с названиями колонок."""
    cur.execute(sql.SQL("SELECT * FROM {}").format(sql.Identifier(table)))
    rows = cur.fetchall()
    columns = ", ".join(desc[0] for desc in cur.description)
    print(f"\nТаблица {table} ({columns}):")
    if not rows:
        print("  (нет строк)")
    for row in rows:
        print(row)


def print_orders_by_client(cur: psycopg2.extensions.cursor) -> None:
    """Печатает заказы по каждому клиенту: сортировка по клиенту, затем по номеру заказа."""
    cur.execute(
        """
        SELECT u.id, u.name, o.id, o.amount, o.created_at
        FROM users AS u
        LEFT JOIN orders AS o ON o.user_id = u.id
        ORDER BY u.id, o.id
        """
    )
    rows = cur.fetchall()
    print("\nЗаказы по клиентам (сортировка: клиент, номер заказа):")
    if not rows:
        print("  (нет клиентов)")
        return

    current_user_id = None
    for user_id, name, order_id, amount, created_at in rows:
        if user_id != current_user_id:
            current_user_id = user_id
            print(f"\nКлиент {user_id} — {name}:")
            if order_id is None:
                print("  заказов нет")
                continue
        created = created_at.strftime("%d.%m.%Y %H:%M:%S") if created_at is not None else "—"
        print(f"  Заказ №{order_id}: сумма {amount}, создан {created}")


def print_report(cur: psycopg2.extensions.cursor) -> None:
    """Выводит users и заказы по клиентам, если нужные таблицы есть в БД."""
    existing = get_existing_tables(cur)

    if "users" in existing:
        print_table(cur, "users")
    else:
        print("Таблица users не найдена.")

    if "orders" not in existing:
        print("Таблица orders не найдена.")
    elif "users" not in existing:
        print("Таблица orders не выводится: нет таблицы users.")
    else:
        print_orders_by_client(cur)


def print_summary(cur: psycopg2.extensions.cursor) -> None:
    """Печатает сумму заказов по каждому клиенту (включая клиентов без заказов)."""
    existing = get_existing_tables(cur)

    if "users" not in existing:
        print("Таблица users не найдена.")
        return
    if "orders" not in existing:
        print("Таблица orders не найдена.")
        return

    cur.execute(
        """
        SELECT u.name, COALESCE(SUM(o.amount), 0) AS total
        FROM users AS u
        LEFT JOIN orders AS o ON o.user_id = u.id
        GROUP BY u.id, u.name
        ORDER BY total DESC, u.id
        """
    )
    rows = cur.fetchall()
    print("\nСводная информация: сумма заказов по клиентам (по убыванию):")
    if not rows:
        print("  (нет клиентов)")
        return
    for name, total in rows:
        print(f"{name} — {total:.2f}")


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
        while True:
            print(MENU)
            try:
                choice = input("Выберите пункт меню: ").strip()
            except EOFError:
                print()
                break

            if choice in ("0", "q", "exit", "выход"):
                break

            with conn.cursor() as cur:
                if choice == "1":
                    print_report(cur)
                elif choice == "2":
                    print_summary(cur)
                else:
                    print("Неверный пункт меню. Введите 0, 1 или 2.")
    except psycopg2.Error as exc:
        print(f"Ошибка базы данных: {exc}", file=sys.stderr)
        return 1
    finally:
        if conn is not None:
            conn.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

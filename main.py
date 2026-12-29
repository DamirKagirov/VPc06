"""Пример использования драйвера PostgreSQL из postgres_driver.py."""

import sys

import psycopg
from postgres_driver import PostgresDriver

MENU = """
Меню:
  1 - Полная информация о клиентах и заказах
  2 - Сводная информация (сумма заказов по каждому клиенту)
  3 - Удалить пользователя вместе с заказами
  0 - Выход
"""


def print_full_report(db: PostgresDriver) -> None:
    """Печатает пользователей и заказы по каждому клиенту."""
    users = db.get_users()
    print("\nТаблица users (id, name, age):")
    if not users:
        print("  (нет строк)")
    for user in users:
        print(user)

    print("\nЗаказы по клиентам (сортировка: клиент, номер заказа):")
    rows = db.get_orders_by_client()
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


def print_summary(db: PostgresDriver) -> None:
    """Печатает сумму заказов по каждому клиенту в формате «Имя — 1250.00»."""
    totals = db.get_user_totals()
    print("\nСводная информация: сумма заказов по клиентам (по убыванию):")
    if not totals:
        print("  (нет клиентов)")
        return
    for name, total in totals:
        print(f"{name} — {total:.2f}")


def delete_user_interactive(db: PostgresDriver) -> None:
    """Спрашивает id пользователя и удаляет его вместе с заказами."""
    users = db.get_users()
    print("\nАктивные пользователи:")
    if not users:
        print("  (нет пользователей)")
        return
    for user_id, name, age in users:
        print(f"  {user_id}: {name}, возраст {age if age is not None else '—'}")

    try:
        raw = input("Введите id пользователя для удаления (Enter — отмена): ").strip()
    except EOFError:
        print()
        return
    if not raw:
        print("Удаление отменено.")
        return
    try:
        user_id = int(raw)
    except ValueError:
        print(f"Некорректный id: {raw!r}. Ожидается целое число.")
        return

    if db.delete_user(user_id):
        print(f"Пользователь {user_id} удалён вместе с заказами.")
    else:
        print(f"Пользователь {user_id} не найден.")


def main() -> int:
    try:
        with PostgresDriver(".env") as db:
            db.create_tables()
            while True:
                print(MENU)
                try:
                    choice = input("Выберите пункт меню: ").strip()
                except EOFError:
                    print()
                    break

                if choice in ("0", "q", "exit", "выход"):
                    break
                if choice == "1":
                    print_full_report(db)
                elif choice == "2":
                    print_summary(db)
                elif choice == "3":
                    delete_user_interactive(db)
                else:
                    print("Неверный пункт меню. Введите 0, 1, 2 или 3.")
    except KeyboardInterrupt:
        print("\nВыход из программы.")
        return 130
    except (psycopg.Error, OSError, RuntimeError) as exc:
        print(f"Ошибка: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

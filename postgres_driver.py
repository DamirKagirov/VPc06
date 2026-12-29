"""Драйвер PostgreSQL: подключение и CRUD для таблиц users и orders.

Подключение читает переменные PGHOST, PGPORT, PGDATABASE, PGUSER, PGPASSWORD
из файла .env (по умолчанию — рядом с этим модулем).

Схема:
    users  (id SERIAL PRIMARY KEY, name TEXT NOT NULL, age INT CHECK (age >= 0))
    orders (id SERIAL PRIMARY KEY, user_id INT NOT NULL REFERENCES users(id)
            ON DELETE CASCADE, amount NUMERIC(10,2) NOT NULL,
            created_at TIMESTAMP DEFAULT NOW())
"""

from __future__ import annotations

import os
from datetime import datetime
from decimal import Decimal
from pathlib import Path
from types import TracebackType

import psycopg
from dotenv import load_dotenv

_ENV_KEYS = ("PGHOST", "PGPORT", "PGDATABASE", "PGUSER", "PGPASSWORD")

Amount = Decimal | int | float | str
UserTotal = tuple[str, Decimal]
User = tuple[int, str, int | None]
OrderByClient = tuple[int, str, int | None, Decimal | None, datetime | None]


def _to_decimal(amount: Amount) -> Decimal:
    """Приводит сумму к Decimal, чтобы не терять точность при передаче в NUMERIC."""
    return amount if isinstance(amount, Decimal) else Decimal(str(amount))


class PostgresDriver:
    """Контекстный менеджер подключения и CRUD для таблиц users и orders."""

    def __init__(self, env_file: str | Path | None = None) -> None:
        path = Path(env_file) if env_file is not None else Path(__file__).resolve().parent / ".env"
        if not path.is_file():
            raise FileNotFoundError(f"Файл с реквизитами подключения не найден: {path}")
        load_dotenv(path, override=True)
        missing = [key for key in _ENV_KEYS if not os.getenv(key)]
        if missing:
            raise RuntimeError(f"В {path.name} не заданы: {', '.join(missing)}")
        self._conninfo = {
            "host": os.environ["PGHOST"],
            "port": os.environ["PGPORT"],
            "dbname": os.environ["PGDATABASE"],
            "user": os.environ["PGUSER"],
            "password": os.environ["PGPASSWORD"],
        }
        self._conn: psycopg.Connection | None = None

    def __enter__(self) -> PostgresDriver:
        self._conn = psycopg.connect(**self._conninfo)
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        if self._conn is None:
            return
        try:
            if exc_type is None:
                self._conn.commit()
            else:
                self._conn.rollback()
        finally:
            self._conn.close()
            self._conn = None

    @property
    def connection(self) -> psycopg.Connection:
        if self._conn is None:
            raise RuntimeError(
                "Нет открытого подключения. Используйте PostgresDriver как контекстный менеджер."
            )
        return self._conn

    def create_tables(self) -> None:
        """Создаёт таблицы users и orders, если их ещё нет."""
        with self.connection.cursor() as cur:
            cur.execute(
                """
                CREATE TABLE IF NOT EXISTS users (
                    id   SERIAL PRIMARY KEY,
                    name TEXT NOT NULL,
                    age  INT  CHECK (age >= 0)
                )
                """
            )
            cur.execute(
                """
                CREATE TABLE IF NOT EXISTS orders (
                    id         SERIAL PRIMARY KEY,
                    user_id    INT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                    amount     NUMERIC(10,2) NOT NULL,
                    created_at TIMESTAMP DEFAULT NOW()
                )
                """
            )

    def add_user(self, name: str, age: int | None = None) -> int:
        """Добавляет пользователя и возвращает его id."""
        with self.connection.cursor() as cur:
            cur.execute(
                "INSERT INTO users (name, age) VALUES (%s, %s) RETURNING id",
                (name, age),
            )
            row = cur.fetchone()
        if row is None:
            raise RuntimeError("INSERT пользователя не вернул id.")
        return int(row[0])

    def add_order(self, user_id: int, amount: Amount) -> int:
        """Добавляет заказ пользователю и возвращает id заказа."""
        with self.connection.cursor() as cur:
            cur.execute(
                "INSERT INTO orders (user_id, amount) VALUES (%s, %s) RETURNING id",
                (user_id, _to_decimal(amount)),
            )
            row = cur.fetchone()
        if row is None:
            raise RuntimeError("INSERT заказа не вернул id.")
        return int(row[0])

    def get_user_totals(self) -> list[UserTotal]:
        """Возвращает сумму заказов по каждому пользователю (включая пользователей без заказов).

        Результат: список пар (имя, сумма), отсортированный по сумме по убыванию.
        """
        with self.connection.cursor() as cur:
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
        return [(name, Decimal(total)) for name, total in rows]

    def get_users(self) -> list[User]:
        """Возвращает всех пользователей: (id, name, age), по возрастанию id."""
        with self.connection.cursor() as cur:
            cur.execute("SELECT id, name, age FROM users ORDER BY id")
            return list(cur.fetchall())

    def get_orders_by_client(self) -> list[OrderByClient]:
        """Возвращает заказы по клиентам: (user_id, name, order_id, amount, created_at).

        Сортировка: по id клиента, затем по номеру заказа. Для клиента без заказов
        order_id, amount и created_at равны None.
        """
        with self.connection.cursor() as cur:
            cur.execute(
                """
                SELECT u.id, u.name, o.id, o.amount, o.created_at
                FROM users AS u
                LEFT JOIN orders AS o ON o.user_id = u.id
                ORDER BY u.id, o.id
                """
            )
            return list(cur.fetchall())

    def delete_user(self, user_id: int) -> bool:
        """Удаляет пользователя вместе с его заказами одной транзакцией.

        Возвращает True, если пользователь был найден и удалён, иначе False.
        """
        with self.connection.transaction():
            with self.connection.cursor() as cur:
                cur.execute("DELETE FROM orders WHERE user_id = %s", (user_id,))
                cur.execute("DELETE FROM users WHERE id = %s", (user_id,))
                return cur.rowcount > 0

"""Драйвер PostgreSQL для внешних проектов.

Подключение читает те же переменные, что и main.py:
PGHOST, PGPORT, PGDATABASE, PGUSER, PGPASSWORD.

Таблица public.users: id integer (PK), name text, age real.
"""

from __future__ import annotations

import os
from pathlib import Path
from types import TracebackType

import psycopg
from dotenv import load_dotenv
from psycopg.rows import dict_row

UserRow = dict[str, object]
_ENV_KEYS = ("PGHOST", "PGPORT", "PGDATABASE", "PGUSER", "PGPASSWORD")


class Database:
    """Контекстный менеджер подключения и CRUD для таблицы users."""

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
        self._conn: psycopg.Connection[UserRow] | None = None

    def __enter__(self) -> Database:
        self._conn = psycopg.connect(**self._conninfo, row_factory=dict_row)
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
    def connection(self) -> psycopg.Connection[UserRow]:
        if self._conn is None:
            raise RuntimeError("Нет открытого подключения. Используйте Database как контекстный менеджер.")
        return self._conn

    def create(self, user_id: int, name: str, age: float) -> UserRow:
        """INSERT одной строки users. id задаётся явно: у колонки нет DEFAULT."""
        with self.connection.cursor() as cur:
            cur.execute(
                """
                INSERT INTO users (id, name, age)
                VALUES (%s, %s, %s)
                RETURNING id, name, age
                """,
                (user_id, name, age),
            )
            row = cur.fetchone()
        if row is None:
            raise RuntimeError("INSERT не вернул строку.")
        return row

    def read(self, user_id: int) -> UserRow | None:
        """SELECT одной строки по первичному ключу."""
        with self.connection.cursor() as cur:
            cur.execute(
                "SELECT id, name, age FROM users WHERE id = %s",
                (user_id,),
            )
            return cur.fetchone()

    def read_all(self) -> list[UserRow]:
        """SELECT всех строк users."""
        with self.connection.cursor() as cur:
            cur.execute("SELECT id, name, age FROM users ORDER BY id")
            return cur.fetchall()

    def update(
        self,
        user_id: int,
        *,
        name: str | None = None,
        age: float | None = None,
    ) -> UserRow | None:
        """UPDATE указанных полей. Возвращает None, если строки с таким id нет."""
        fields: list[str] = []
        values: list[object] = []
        if name is not None:
            fields.append("name = %s")
            values.append(name)
        if age is not None:
            fields.append("age = %s")
            values.append(age)
        if not fields:
            raise ValueError("Нужно передать name и/или age.")

        values.append(user_id)
        query = f"UPDATE users SET {', '.join(fields)} WHERE id = %s RETURNING id, name, age"
        with self.connection.cursor() as cur:
            cur.execute(query, values)
            return cur.fetchone()

    def delete(self, user_id: int) -> bool:
        """DELETE по id. True, если строка была удалена."""
        with self.connection.cursor() as cur:
            cur.execute("DELETE FROM users WHERE id = %s RETURNING id", (user_id,))
            return cur.fetchone() is not None

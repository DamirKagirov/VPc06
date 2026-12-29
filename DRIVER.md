# Драйвер PostgreSQL (`postgres_driver.py`)

`PostgresDriver` — контекстный менеджер подключения к PostgreSQL и CRUD для таблиц `users` и `orders` (на `psycopg` v3).

## Схема

`users`:

| Колонка | Тип | Примечание |
| --- | --- | --- |
| `id` | `SERIAL` | первичный ключ |
| `name` | `TEXT NOT NULL` | имя |
| `age` | `INT` | `CHECK (age >= 0)`, может быть `NULL` |

`orders`:

| Колонка | Тип | Примечание |
| --- | --- | --- |
| `id` | `SERIAL` | первичный ключ |
| `user_id` | `INT NOT NULL` | `REFERENCES users(id) ON DELETE CASCADE` |
| `amount` | `NUMERIC(10,2) NOT NULL` | сумма заказа |
| `created_at` | `TIMESTAMP` | по умолчанию `NOW()` |

## Зависимости

- `psycopg[binary]`
- `python-dotenv`

```powershell
.\.venv\Scripts\python.exe -m pip install -r .\.venv\requirements.txt
```

## Подключение

По умолчанию драйвер читает `.env` рядом с `postgres_driver.py`, значения из файла перекрывают переменные окружения. Другой файл можно передать явно: `PostgresDriver(env_file="path/to/.env")`. Если файла нет или переменная пустая, выбрасываются `FileNotFoundError` / `RuntimeError`.

```env
PGHOST=localhost
PGPORT=5432
PGDATABASE=postgres
PGUSER=postgres
PGPASSWORD=your_password
```

## Как пользоваться

Методы вызываются внутри `with`: вход открывает соединение, нормальный выход делает `commit` и закрывает соединение, исключение — `rollback` и закрытие. Вызов метода вне `with` поднимает `RuntimeError`.

```python
from decimal import Decimal
from postgres_driver import PostgresDriver

with PostgresDriver(".env") as db:
    db.create_tables()

    user_id = db.add_user("Иван", 30)
    db.add_order(user_id, Decimal("1250.00"))
    db.add_order(user_id, "450.50")

    for name, total in db.get_user_totals():
        print(f"{name} — {total:.2f}")

    db.delete_user(user_id)
```

## Методы

| Метод | Что делает | Результат |
| --- | --- | --- |
| `create_tables()` | создаёт таблицы `users` и `orders`, если их нет | `None` |
| `add_user(name, age=None)` | добавляет пользователя | `id` нового пользователя |
| `add_order(user_id, amount)` | добавляет заказ пользователю | `id` нового заказа |
| `get_user_totals()` | сумма заказов по каждому пользователю (`LEFT JOIN`, все пользователи, сортировка по сумме по убыванию) | список пар `(имя, сумма)` |
| `get_users()` | все пользователи по возрастанию `id` | список кортежей `(id, name, age)` |
| `get_orders_by_client()` | заказы по клиентам (`LEFT JOIN`, сортировка: клиент, номер заказа) | список кортежей `(user_id, name, order_id, amount, created_at)` |
| `delete_user(user_id)` | удаляет заказы пользователя, затем самого пользователя в одной транзакции | `True`, если пользователь был удалён, иначе `False` |

Все значения передаются параметрами запроса (`%s`). `amount` в `add_order` принимает `Decimal`, `int`, `float` или строку и приводится к `Decimal`; для денежных сумм лучше передавать `Decimal` или строку.

## Ошибки

Ошибки сервера приходят как `psycopg.Error` (нет прав, нет соединения, нарушение внешнего ключа и т. п.). Их обрабатывает вызывающий код — пример есть в `main.py`.

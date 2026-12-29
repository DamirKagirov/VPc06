# VPc06 — работа с PostgreSQL из Python

Небольшой проект-пример работы с PostgreSQL:

- `postgres_driver.py` — драйвер `PostgresDriver` (контекстный менеджер) с методами `create_tables`, `add_user`, `add_order`, `get_user_totals`, `delete_user`. Подробности — в [DRIVER.md](DRIVER.md).
- `main.py` — пример использования драйвера: меню с полной информацией о клиентах и заказах, сводкой по суммам и удалением пользователя вместе с заказами.
- `seed.py` — заполнение БД: 5 пользователей и 4 заказа (на `psycopg2`).
- `add_orders.py` — добавление случайного количества заказов существующим пользователям (на `psycopg2`).
- `SQL_scripts/sql-script.01.sql` — SQL-схема таблиц `users` и `orders`.

## Требования

- Python 3.10+ (проверено на 3.15);
- PostgreSQL с таблицами `public.users` и `public.orders` (создаются методом `create_tables()` или скриптом из `SQL_scripts/`);
- зависимости: `psycopg[binary]`, `psycopg2-binary`, `python-dotenv`.

## Настройка окружения

Windows (PowerShell), из корня проекта:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r .\.venv\requirements.txt
```

Если файла `.venv\requirements.txt` нет, установите зависимости напрямую:

```powershell
.\.venv\Scripts\python.exe -m pip install "psycopg[binary]>=3.2.0,<4" "psycopg2-binary>=2.9.10,<3" "python-dotenv>=1.0.0,<2"
```

Linux/macOS:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r .venv/requirements.txt
```

## Файл `.env`

Скопируйте шаблон и заполните реквизиты подключения:

```powershell
Copy-Item .env.example .env
```

```env
PGHOST=localhost
PGPORT=5432
PGDATABASE=postgres
PGUSER=postgres
PGPASSWORD=your_password
```

`.env` добавлен в `.gitignore` и в репозиторий не попадает.

## Запуск примера с драйвером

```powershell
.\.venv\Scripts\python.exe main.py
```

Linux/macOS:

```bash
.venv/bin/python main.py
```

`main.py` подключается через `PostgresDriver`, создаёт таблицы (если их нет) и открывает меню:

```
Меню:
  1 - Полная информация о клиентах и заказах
  2 - Сводная информация (сумма заказов по каждому клиенту)
  3 - Удалить пользователя вместе с заказами
  0 - Выход
```

- Пункт 1 выводит таблицу `users` и заказы по каждому клиенту (сортировка: клиент, номер заказа).
- Пункт 2 выводит сумму заказов по каждому клиенту в формате `Имя — 1250.00` (по убыванию).
- Пункт 3 показывает список пользователей, запрашивает `id` и удаляет пользователя вместе с его заказами.
- Пункт 0 (также `q`, `exit`, `выход`) завершает работу.

При ошибке подключения или БД скрипт печатает сообщение в `stderr` и завершается с кодом `1`.

## Дополнительные скрипты

```powershell
.\.venv\Scripts\python.exe seed.py           # 5 пользователей и 4 заказа
.\.venv\Scripts\python.exe add_orders.py     # до 3 случайных заказов каждому клиенту
.\.venv\Scripts\python.exe add_orders.py 5   # до 5 случайных заказов каждому клиенту
```

Перед запуском убедитесь, что у роли в `PGUSER` есть права на таблицы:

```sql
GRANT SELECT, INSERT, UPDATE, DELETE ON TABLE public.users, public.orders TO user;
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO user;
```

Полное описание API драйвера — в [DRIVER.md](DRIVER.md).

# VPc06 — работа с PostgreSQL из Python

Небольшой проект с двумя способами чтения таблицы `users`:

- `db.py` — драйвер `Database` (контекстный менеджер) с CRUD-методами на `psycopg` v3. Подробности — в [DRIVER.md](DRIVER.md).
- `main.py` — пример на `psycopg2`: подключается к БД, выполняет `SELECT * FROM users` и печатает строки.

## Требования

- Python 3.10+ (проверено на 3.15);
- PostgreSQL с таблицей `public.users (id integer PRIMARY KEY, name text, age real)`;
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

## Запуск

Чтение таблицы `users` через `psycopg2` (Windows PowerShell):

```powershell
.\.venv\Scripts\python.exe main.py
```

Linux/macOS:

```bash
.venv/bin/python main.py
```

Ожидаемый вывод — строки таблицы, по одной на строку:

```
(6, 'Виктор', 20)
(7, 'Анна', 25)
(8, 'Борис', 30)
(9, 'Елена', 35)
```

При ошибке БД скрипт печатает сообщение в `stderr` и завершается с кодом `1`.

## Использование драйвера `db.py`

```python
from db import Database

with Database(".env") as db:
    for row in db.read_all():
        print(row)
```

Запуск примера выше из файла `example.py`:

```powershell
.\.venv\Scripts\python.exe example.py
```

Перед запуском убедитесь, что у роли в `PGUSER` есть права на таблицу:

```sql
GRANT SELECT, INSERT, UPDATE, DELETE ON TABLE public.users TO user;
```

Полное описание API драйвера — в [DRIVER.md](DRIVER.md).

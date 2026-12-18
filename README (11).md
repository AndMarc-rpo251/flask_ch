# Flask Blog

Небольшое учебное веб-приложение на Flask. В проекте есть главная страница,
регистрация и вход по электронной почте и паролю. Данные пользователей хранятся в MySQL.

## Подготовка базы данных

1. Установите MySQL.
2. Выполните SQL-команды из файла `db.sql` (например, через MySQL Workbench).
3. Создайте виртуальное окружение и установите зависимости.

## Запуск

```bash
python -m venv .venv
```

Windows:

```powershell
.\.venv\Scripts\activate
```

Linux / macOS:

```bash
source .venv/bin/activate
```

Установите пакеты и задайте параметры подключения к базе данных:

```bash
pip install -r requirements.txt
```

Переменные окружения:

- `DB_HOST` — адрес MySQL (по умолчанию `localhost`);
- `DB_USER` — пользователь MySQL (по умолчанию `root`);
- `DB_PASSWORD` — пароль пользователя MySQL;
- `DB_NAME` — имя базы (по умолчанию `academy`).

Запуск:

```bash
python main.py
```

Сайт будет доступен по адресу http://127.0.0.1:8080.

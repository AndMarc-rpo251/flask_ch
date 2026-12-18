# FastAPI CRUD — домашнее задание

## Установка

Открой терминал в папке `fastapi_crud` и выполни:

```bash
python -m venv .venv
```

Windows:

```bash
.venv\Scripts\activate
```

Linux / macOS:

```bash
source .venv/bin/activate
```

Установка зависимостей:

```bash
pip install -r requirements.txt
```

## Запуск

```bash
uvicorn app:app --reload
```

Открой в браузере:

- Главная страница: http://127.0.0.1:8000/
- Документация API: http://127.0.0.1:8000/docs

## Что реализовано

- CRUD для items: создание, просмотр, изменение и удаление.
- Pydantic-модели `User`, `Item`, `ItemCreate`.
- У пользователя есть список `items`.
- Передача пользователя и предметов в HTML-шаблон.
- Цикл Jinja2 `for` для вывода отдельных карточек.
- Подключение CSS из папки `static`.
- Загрузка изображений PNG/JPG в папку `uploads`.

Данные предметов хранятся в памяти и сбрасываются после перезапуска сервера.

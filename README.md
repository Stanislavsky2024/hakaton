# Система учета аттестации студентов (`hack_tm1-team1`)

Веб-приложение для просмотра графика аттестации, расписания семестров и управления данными студентов/преподавателей.

## Стек технологий

* **Frontend:** HTML5, CSS3, Vanilla JS, Nginx
* **Backend:** Python 3.14, Flask, Flask-Pydantic, Gunicorn, Redis, менеджер пакетов `uv`
* **База данных:** PostgreSQL 18 (`psycopg` 3)
* **Инфраструктура:** Docker, Docker Compose

---

## Быстрый старт (Docker)

### 1. Требования
* Установленный **Docker** и **Docker Compose**.
* Свободный порт `80` на хосте.

### 2. Настройка переменных окружения
Создайте файл `.env` в корне проекта (`hack_tm1-team1/.env`):

```env
SECRET_KEY=secret
DB_HOST=db
DB_PORT=5433
DB_USER=postgres
DB_PASSWORD=postgres
DB_NAME=hakaton
REDIS_PASSWORD=redis
EMAIL=sender@nsucontrolweeks.ru
SMTP_KEY=NOTHING
```

### 3. Сборка и запуск
Выполните в корневой директории проекта:

```bash
docker compose -f docker-compose.dev.yaml up -d --build
```

При первом запуске PostgreSQL автоматически выполнит скрипты `create_database.sql` и `insert_data.sql`.

После запуска приложение будет доступно в браузере по адресу:
* **Веб-интерфейс:** `http://localhost:3000`
* **API:** `http://localhost:8000/api/...`

---

## Локальный запуск (без Docker)

1. Поднимите базу данных из `backend/database_maintenance/`:
   ```bash
   cd backend/database_maintenance
   docker compose up -d
   ```
2. Установите зависимости бэкенда и запустите сервер разработки:
   ```bash
   cd backend
   uv sync
   uv run flask run --debug --port 8000
   ```
3. Откройте `frontend/index.html` через Live Server или локальный HTTP-сервер.


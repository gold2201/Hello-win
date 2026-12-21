# Hello Win

Подарок в формате «казино»: слот, мини-игра, задания и магазин подарков.

## Структура
```
backend/    Django (config/, apps/{core,users,authentication,slot,gifts,tasks}, tests/)
frontend/   React (src/{pages,components,hooks,utils,assets})
media/      Загружаемые файлы (картинки подарков)
```

## Настройка
```bash
cp .env.example .env            # заполните SECRET_KEY, ALLOWED_HOSTS и т.д.
cp .env.example frontend/.env   # нужны только VITE_* (VITE_API_URL, VITE_ALLOWED_HOSTS)
```
Медиа-файлы заменены заглушками в `frontend/src/assets/**` — положите реальные файлы с теми же именами.

## Запуск (локально)
```bash
# backend (SQLite, если DB_HOST пуст)
cd backend
pip install -r requirements-dev.txt
python manage.py migrate
python manage.py createsuperuser
daphne -b 0.0.0.0 -p 8000 config.asgi:application

# frontend (в другом терминале)
cd frontend
npm install
npm run dev
```

## Запуск (Docker)
```bash
docker compose up --build
```

## Деплой через ngrok (бэк и фронт отдельно)
1. `ngrok http 8000` → впишите хост в `ALLOWED_HOSTS` и `CSRF_TRUSTED_ORIGINS` (https://…).
2. `ngrok http 5173` → хост в `VITE_ALLOWED_HOSTS`, адрес бэка в `VITE_API_URL=https://<backend>/api/`.
3. Перезапустите оба сервера.

## Тесты
```bash
cd backend && pytest
cd backend && pytest --cov
cd frontend && npm test
```

## Линтинг
```bash
cd backend && ruff check . && ruff format . && mypy --config-file=pyproject.toml .
cd frontend && npm run lint
```

## pre-commit
Конфиг `.pre-commit-config.yaml` лежит в корне репозитория (рядом с `.git`), хуки работают с `backend/`.
```bash
pip install pre-commit && pre-commit install
pre-commit run --all-files
```

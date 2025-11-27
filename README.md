# Lead CRM - Система распределения лидов

Мини-CRM для автоматического распределения обращений лидов между операторами с учетом весового распределения и лимитов нагрузки.

## Установка и запуск

### Установите Poetry (если не установлен):
```
curl -sSL https://install.python-poetry.org | python3 -
```

### Клонируйте репозиторий:
```
git clone https://github.com/VeronikaSidorova/LeadCrm.git
cd lead-crm
```

### Установите зависимости:
```
poetry install
```

### Запустите сервер
```
poetry run uvicorn app.main:app --reload
```
Документация API: http://localhost:8000/docs

## Основные эндпоинты

### Управление операторами

POST /operators/ - создать оператора \
GET /operators/ - список операторов \
PATCH /operators/{id} - обновить оператора \

### Управление источниками

POST /sources/ - создать источник \
GET /sources/ - список источников \

### Настройка распределения

POST /assignments/ - назначить оператора на источник с весом

### Работа с обращениями

POST /contacts/ - создать обращение (запускает распределение) \
GET /contacts/ - список обращений \
GET /contacts/detailed/ - обращения с детальной информацией

### Данные

GET /leads/ - список лидов \
GET /stats/distribution/ - статистика распределения

## Технологии

FastAPI + SQLAlchemy 2.0 \
SQLite + aiosqlite \
Pydantic + Poetry \
Асинхронная архитектура
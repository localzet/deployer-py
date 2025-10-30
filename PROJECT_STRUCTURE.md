# Структура проекта

```
deployer/
├── app/                          # Основное приложение
│   ├── __init__.py
│   ├── main.py                   # Точка входа FastAPI приложения
│   │
│   ├── api/                      # API слои
│   │   ├── schemas.py            # Pydantic схемы для валидации
│   │   └── routes/               # API маршруты
│   │       ├── admin.py          # Админ панель
│   │       ├── auth.py           # Аутентификация (JWT)
│   │       ├── bindings.py       # Управление Portainer привязками
│   │       ├── builds.py         # Логи и история билдов
│   │       ├── health.py         # Health check endpoint
│   │       ├── notifications.py # Настройки уведомлений
│   │       ├── projects.py       # Управление проектами
│   │       ├── teams.py          # Управление командами
│   │       ├── users.py          # Управление пользователями
│   │       └── webhooks.py       # GitHub webhook receiver
│   │
│   ├── core/                     # Ядро приложения
│   │   ├── config.py             # Конфигурация (pydantic-settings)
│   │   ├── deps.py               # FastAPI зависимости
│   │   ├── logging.py            # Настройка логирования (Loguru)
│   │   └── security.py           # JWT и пароли (bcrypt)
│   │
│   ├── db/                       # Работа с БД
│   │   ├── models.py            # SQLAlchemy модели
│   │   └── session.py            # Сессия БД и инициализация
│   │
│   ├── services/                 # Бизнес-логика
│   │   ├── build.py              # Обработка билдов и деплоев
│   │   ├── portainer.py          # Клиент Portainer API
│   │   └── telegram.py           # Telegram бот и уведомления
│   │
│   └── utils/                    # Утилиты
│       └── github.py             # Проверка GitHub webhook подписей
│
├── migrations/                   # Alembic миграции
│   ├── env.py                    # Конфигурация Alembic
│   ├── script.py.mako            # Шаблон миграций
│   └── versions/                 # Файлы миграций
│
├── .dockerignore                 # Исключения для Docker
├── .env.example                  # Пример конфигурации
├── .gitignore                    # Исключения для Git
├── alembic.ini                   # Конфигурация Alembic
├── docker-compose.yml            # Docker Compose конфигурация
├── Dockerfile                    # Образ Docker
├── LICENSE                       # MIT лицензия
├── PROJECT_STRUCTURE.md          # Этот файл
├── QUICKSTART.md                 # Быстрый старт
├── README.md                     # Основная документация
└── requirements.txt              # Python зависимости

```

## Основные компоненты

### API Routes (`app/api/routes/`)
- **auth.py**: JWT авторизация, логин, получение текущего пользователя
- **projects.py**: CRUD для проектов с проверкой доступа по командам
- **bindings.py**: Управление привязками веток Git к Portainer стекам
- **builds.py**: История билдов и просмотр логов
- **webhooks.py**: Обработка GitHub webhook событий
- **teams.py**: Управление командами (только для суперпользователей)
- **users.py**: Управление пользователями (только для суперпользователей)
- **notifications.py**: Настройка Telegram уведомлений

### Services (`app/services/`)
- **build.py**: Основной сервис обработки деплоев
  - Создание логов билдов
  - Интеграция с Portainer для редеплоя
  - Отправка уведомлений в Telegram
  - Поддержка интерактивного режима с кнопками
  
- **portainer.py**: Полноценный клиент Portainer API
  - Проверка подключения (ping)
  - Получение информации о стеках
  - Редеплой стеков
  - Обновление переменных окружения
  
- **telegram.py**: Telegram бот с командами
  - `/start`, `/help`, `/status`
  - Интерактивные кнопки для управления деплоями
  - Отправка уведомлений

### Database Models (`app/db/models.py`)
- **User**: Пользователи с JWT аутентификацией
- **Team**: Команды для организации доступа
- **Project**: Проекты (репозитории)
- **PortainerBinding**: Привязка веток к Portainer стекам
- **WebhookKey**: Ключи для проверки webhook подписей
- **BuildLog**: История билдов с логами
- **NotificationConfig**: Настройки уведомлений

### Security (`app/core/security.py`)
- Bcrypt для хеширования паролей
- JWT для токенов доступа
- Проверка доступа по командам
- Защита эндпоинтов через зависимости FastAPI

## Поток работы

1. **GitHub Push** → Webhook → `/api/webhooks/github`
2. **Верификация** подписи HMAC
3. **Поиск проекта** по `repo_full_name`
4. **Поиск привязки** по ветке и `auto_deploy=True`
5. **Создание BuildLog** со статусом "pending"
6. **Уведомление** в Telegram (с кнопками если interactive_mode)
7. **Редиплой стека** через Portainer API
8. **Обновление статуса** BuildLog (success/failed)
9. **Финальное уведомление** о результате

## База данных

SQLite по умолчанию (для разработки), PostgreSQL для продакшена.
Миграции через Alembic - автоматически создаются таблицы при первом запуске.

## Логирование

- Основные логи: `logs/deployer.log` (ротация 20MB, хранение 14 дней)
- Логи билдов: `logs/builds/build_{id}.log`
- Структурированное логирование через Loguru



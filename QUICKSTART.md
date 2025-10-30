# Quick Start Guide

## 🚀 Запуск за 5 минут

### 1. Клонирование и подготовка

```bash
git clone https://github.com/localzet/deployer.git
cd deployer
```

### 2. Настройка переменных окружения

```bash
cp .env.example .env
# Отредактируйте .env файл с вашими настройками
```

Минимальные настройки для старта:
- `JWT_SECRET` - любой случайный секрет
- `GITHUB_WEBHOOK_SECRET` - секрет из настроек GitHub вебхука
- `PORTAINER_URL` и `PORTAINER_API_KEY` - если используете Portainer

### 3. Запуск через Docker Compose

```bash
docker-compose up -d
```

Или через обычный Docker:

```bash
docker build -t localzet/deployer .
docker run -d --name deployer --env-file .env -p 8000:8000 \
  -v $(pwd)/data:/app/data \
  -v $(pwd)/logs:/app/logs \
  localzet/deployer
```

### 4. Создание первого пользователя

Используйте Python скрипт или API:

```python
from app.db.session import session_factory
from app.db.models import User
from app.core.security import get_password_hash

async def create_admin():
    async with session_factory() as session:
        admin = User(
            username="admin",
            email="admin@example.com",
            hashed_password=get_password_hash("admin123"),
            is_superuser=True,
            is_active=True
        )
        session.add(admin)
        await session.commit()
        print("Admin user created!")

# Запустите в Python консоли
import asyncio
asyncio.run(create_admin())
```

### 5. Настройка GitHub Webhook

1. Откройте настройки вашего репозитория
2. Перейдите в Webhooks → Add webhook
3. URL: `https://your-domain.com/api/webhooks/github`
4. Content type: `application/json`
5. Secret: ваш `GITHUB_WEBHOOK_SECRET`
6. Events: выберите `push`

### 6. Создание проекта и привязки

```bash
# Авторизуйтесь
TOKEN=$(curl -X POST http://localhost:8000/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username":"admin","password":"admin123"}' \
  | jq -r '.access_token')

# Создайте проект
curl -X POST http://localhost:8000/api/projects \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "my-app",
    "repo_full_name": "owner/repo",
    "default_branch": "main"
  }'

# Создайте привязку к Portainer стеку
curl -X POST http://localhost:8000/api/bindings \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "project_id": 1,
    "stack_id": 123,
    "branch": "main",
    "image": "my-image:latest",
    "auto_deploy": true
  }'
```

### 7. Готово! 🎉

Теперь при каждом push в ветку `main` репозитория будет автоматически запускаться деплой через Portainer.

## 📚 Дополнительные ресурсы

- API документация: http://localhost:8000/docs
- Логи билдов: http://localhost:8000/api/builds
- Админ панель: http://localhost:8000

## 🔧 Настройка Telegram бота (опционально)

1. Создайте бота через [@BotFather](https://t.me/BotFather)
2. Получите токен
3. Добавьте в `.env`:
   ```
   TELEGRAM_BOT_TOKEN=your-token
   TELEGRAM_DEFAULT_CHAT_ID=your-chat-id
   ```
4. Перезапустите контейнер



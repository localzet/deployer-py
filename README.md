# Localzet Deployer

🚀 A production-ready deployment orchestrator positioned between Watchtower (by purpose) and Beszel (by UX).

## Features

- ✅ **GitHub Webhooks**: Full HMAC signature verification and automatic deployments
- ✅ **Portainer Integration**: Complete API client for stack redeployment and management
- ✅ **Role-Based Access Control**: Multi-team support with granular permissions
- ✅ **Telegram Bot**: Interactive notifications with approve/cancel/skip buttons
- ✅ **Build Logging**: Rotating logs with file-based storage and history
- ✅ **RESTful API**: Complete CRUD API for projects, teams, users, bindings
- ✅ **Admin Web Panel**: Intuitive interface with OpenAPI documentation
- ✅ **Production Ready**: Dockerized, health checks, proper error handling

## Quick Start

### Docker

```bash
# Clone the repository
git clone https://github.com/localzet/deployer.git
cd deployer

# Create .env file (see Configuration below)
cp .env.example .env
# Edit .env with your settings

# Build and run
docker build -t localzet/deployer .
docker run -d --name deployer \
  --env-file .env \
  -p 8000:8000 \
  -v deployer-data:/app/data \
  -v deployer-logs:/app/logs \
  localzet/deployer
```

Access the admin panel at `http://localhost:8000`

### Development

```bash
# Create virtual environment
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Run migrations (optional, auto-created on first run)
alembic upgrade head

# Run development server
uvicorn app.main:app --reload
```

### Admin UI (React + Mantine)

Фронтенд админки находится в каталоге `frontend/`.

Запуск в разработке:

1. Установите зависимости:

   - Node.js 18+
   - pnpm (рекомендуется) или npm/yarn

2. (Опционально) Создайте `.env` в `frontend/` с переменной

   - `VITE_API_BASE_URL=http://localhost:8000`

3. Запустите dev-сервер:

```bash
cd frontend
pnpm install # или npm install / yarn
pnpm dev     # или npm run dev
```

Откройте `http://localhost:5173`. Прокси `/api` направляется на `VITE_API_BASE_URL`.

Сборка продакшн-версии:

```bash
cd frontend
pnpm build
```

## Configuration

Copy `.env.example` to `.env` and configure:

```bash
# Core Settings
APP_NAME=Localzet Deployer
APP_ENV=production
APP_SECRET=your-secret-key-here

# Server
HOST=0.0.0.0
PORT=8000

# Database
DATABASE_URL=sqlite+aiosqlite:///./data/app.sqlite3

# GitHub Webhooks
GITHUB_WEBHOOK_SECRET=your-github-webhook-secret

# Portainer
PORTAINER_URL=https://portainer.example.com/api
PORTAINER_API_KEY=your-portainer-api-key
PORTAINER_ENDPOINT_ID=1

# Telegram Bot (optional)
TELEGRAM_BOT_TOKEN=your-telegram-bot-token
TELEGRAM_DEFAULT_CHAT_ID=your-chat-id

# JWT Authentication
JWT_SECRET=your-jwt-secret
JWT_EXPIRE_MINUTES=1440
```

## API Documentation

Once running, visit:
- **Interactive Docs**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

### Key Endpoints

- `POST /api/auth/login` - Authenticate and get JWT token
- `GET /api/projects` - List all accessible projects
- `POST /api/webhooks/github` - GitHub webhook receiver
- `GET /api/builds` - View build history
- `GET /api/builds/{id}/log` - Get build log content

## Usage

### 1. Create a Project

```bash
curl -X POST http://localhost:8000/api/projects \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "my-app",
    "repo_full_name": "owner/repo",
    "default_branch": "main"
  }'
```

### 2. Create Portainer Binding

```bash
curl -X POST http://localhost:8000/api/bindings \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "project_id": 1,
    "stack_id": 123,
    "branch": "main",
    "image": "my-image:latest",
    "auto_deploy": true
  }'
```

### 3. Configure GitHub Webhook

In your GitHub repository settings:
- URL: `https://your-deployer.com/api/webhooks/github`
- Content type: `application/json`
- Secret: Your `GITHUB_WEBHOOK_SECRET`
- Events: `push` (and others as needed)

### 4. Set Up Teams and Permissions

```bash
# Create team
curl -X POST http://localhost:8000/api/teams \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -d '{"name": "backend-team", "description": "Backend developers"}'

# Assign users to teams via admin panel or direct DB access
```

## Architecture

- **FastAPI**: Modern async Python web framework
- **SQLAlchemy**: Async ORM with SQLite (configurable)
- **Portainer API**: Full integration for Docker stack management
- **Telegram Bot**: python-telegram-bot for notifications
- **Loguru**: Structured logging with rotation
- **JWT**: Secure authentication
- **Alembic**: Database migrations

## Production Deployment

1. **Use PostgreSQL** instead of SQLite for production:
   ```bash
   DATABASE_URL=postgresql+asyncpg://user:pass@host:5432/dbname
   ```

2. **Set secure secrets** in `.env`

3. **Enable HTTPS** with reverse proxy (nginx/traefik)

4. **Configure volume mounts** for persistent data:
   ```bash
   -v /path/to/data:/app/data
   -v /path/to/logs:/app/logs
   ```

5. **Use Docker Compose** for easier management:
   ```yaml
   version: '3.8'
   services:
     deployer:
       image: localzet/deployer:latest
       env_file: .env
       volumes:
         - ./data:/app/data
         - ./logs:/app/logs
       ports:
         - "8000:8000"
   ```

## License

MIT License - see LICENSE file for details.

## Contributing

Contributions welcome! Please open an issue or pull request.

## CI/CD (GitHub Actions + GHCR)

Добавлен workflow `CI/CD`, который выполняет тесты, собирает multi-arch Docker-образ и пушит его в GitHub Container Registry (GHCR).

- Файл workflow: [.github/workflows/ci-cd.yml](.github/workflows/ci-cd.yml)

Требования и секреты (Repository > Settings > Secrets & variables > Actions):

- `GITHUB_TOKEN` — используется автоматически, в репозитории должно быть разрешение на `packages: write` (может потребоваться включить в настройках репозитория).
- `SSH_HOST`, `SSH_USER`, `SSH_PRIVATE_KEY`, `SSH_PORT` — опционально, для автоматического деплоя на сервер по SSH (стадия `deploy` выполняется только если `SSH_HOST` задан).

Как это работает:

- На `push` в ветку `main` происходит: тесты → сборка и пуш образа `ghcr.io/<owner>/<repo>:latest` и `ghcr.io/<owner>/<repo>:<sha>` → опциональный деплой на сервер.
- На `push` тэга `v*` дополнительно пушится тегированный образ по версии.

Ручной деплой (пример):

```bash
# Скачиваем образ с GHCR (пример):
docker pull ghcr.io/<OWNER>/<REPO>:latest

# Запускаем контейнер локально:
docker run -d --name deployer -p 8000:8000 ghcr.io/<OWNER>/<REPO>:latest
```

Если вы используете `docker-compose` на сервере, замените команды в шаге `deploy` на `docker-compose pull && docker-compose up -d`.


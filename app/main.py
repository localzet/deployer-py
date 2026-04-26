from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager

from app.core.config import settings
from app.core.logging import configure_logging
from app.api.routes.health import router as health_router
from app.api.routes.webhooks import router as webhooks_router
from app.api.routes.auth import router as auth_router
from app.api.routes.projects import router as projects_router
from app.api.routes.bindings import router as bindings_router
from app.api.routes.builds import router as builds_router
from app.api.routes.teams import router as teams_router
from app.api.routes.users import router as users_router
from app.api.routes.notifications import router as notifications_router
from app.api.routes.settings import router as settings_router
from app.api.routes.containers import router as containers_router
from app.api.routes.pipelines import router as pipelines_router
from app.db.session import init_db, session_factory
from sqlalchemy import select, func
from app.db.models import User
from loguru import logger
from app.services.telegram import get_telegram_service

configure_logging()


@asynccontextmanager
async def lifespan(app: FastAPI):
	"""Lifespan context manager for startup/shutdown."""
	# Startup
	await init_db()
	# Check if any users exist; if none, log instruction to bootstrap
	async with session_factory() as session:
		users_count = (await session.execute(select(func.count()).select_from(User))).scalar_one()
		if users_count == 0:
			logger.warning("No users found in database. Create the first superuser via POST /api/auth/bootstrap")
	telegram = get_telegram_service()
	if telegram.application:
		await telegram.start_bot()
	yield
	# Shutdown
	telegram = get_telegram_service()
	if telegram.application:
		await telegram.stop_bot()


app = FastAPI(
	title=settings.app_name,
	description="Deployment orchestrator between Watchtower and Beszel",
	version="1.0.0",
	lifespan=lifespan,
)

# CORS configuration
app.add_middleware(
	CORSMiddleware,
	allow_origins=["*"] if settings.app_env == "development" else [],
	allow_credentials=True,
	allow_methods=["*"],
	allow_headers=["*"],
)

# API routes
app.include_router(health_router, prefix="/api/health", tags=["health"])
app.include_router(auth_router, prefix="/api/auth", tags=["authentication"])
app.include_router(webhooks_router, prefix="/api/webhooks", tags=["webhooks"])
app.include_router(projects_router, prefix="/api/projects", tags=["projects"])
app.include_router(containers_router, prefix="/api/containers", tags=["containers"])
app.include_router(pipelines_router, prefix="/api/pipelines", tags=["pipelines"])
app.include_router(bindings_router, prefix="/api/bindings", tags=["bindings"])
app.include_router(builds_router, prefix="/api/builds", tags=["builds"])
app.include_router(teams_router, prefix="/api/teams", tags=["teams"])
app.include_router(users_router, prefix="/api/users", tags=["users"])
app.include_router(notifications_router, prefix="/api/notifications", tags=["notifications"])
app.include_router(settings_router, prefix="/api/settings", tags=["settings"])
## Removed legacy HTML-based admin router

## Removed legacy root HTML endpoint


@app.get("/health")
async def health_check():
	"""Simple health check endpoint."""
	return {"status": "ok", "name": settings.app_name}

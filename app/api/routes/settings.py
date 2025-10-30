"""Application settings management routes."""
from fastapi import APIRouter, Depends
from pydantic import BaseModel

from app.core.security import get_current_active_superuser
from app.db.models import User
from app.core.config import settings
from app.services.telegram import get_telegram_service


router = APIRouter()


class SettingsResponse(BaseModel):
    app_name: str
    telegram_bot_token_set: bool
    telegram_default_chat_id: str | None
    github_webhook_secret_set: bool
    portainer_url: str
    portainer_endpoint_id: int


class SettingsUpdate(BaseModel):
    app_name: str | None = None
    telegram_bot_token: str | None = None
    telegram_default_chat_id: str | None = None
    github_webhook_secret: str | None = None
    portainer_url: str | None = None
    portainer_api_key: str | None = None
    portainer_endpoint_id: int | None = None


@router.get("/", response_model=SettingsResponse)
async def get_settings(_: User = Depends(get_current_active_superuser)) -> SettingsResponse:
    return SettingsResponse(
        app_name=settings.app_name,
        telegram_bot_token_set=bool(settings.telegram_bot_token),
        telegram_default_chat_id=settings.telegram_default_chat_id,
        github_webhook_secret_set=bool(settings.github_webhook_secret and settings.github_webhook_secret != 'change_me'),
        portainer_url=settings.portainer_url,
        portainer_endpoint_id=settings.portainer_endpoint_id,
    )


@router.put("/", response_model=SettingsResponse)
async def update_settings(
    data: SettingsUpdate,
    _: User = Depends(get_current_active_superuser),
) -> SettingsResponse:
    token_changed = False
    if data.app_name is not None:
        settings.app_name = data.app_name
    if data.telegram_bot_token is not None:
        settings.telegram_bot_token = data.telegram_bot_token
        token_changed = True
    if data.telegram_default_chat_id is not None:
        settings.telegram_default_chat_id = data.telegram_default_chat_id or None
    if data.github_webhook_secret is not None:
        settings.github_webhook_secret = data.github_webhook_secret
    if data.portainer_url is not None:
        settings.portainer_url = data.portainer_url
    if data.portainer_api_key is not None:
        settings.portainer_api_key = data.portainer_api_key
    if data.portainer_endpoint_id is not None:
        settings.portainer_endpoint_id = data.portainer_endpoint_id

    if token_changed:
        # restart telegram service
        tg = get_telegram_service()
        await tg.stop_bot()
        from app.services.telegram import TelegramService
        # replace global instance
        from app.services.telegram import _telegram_service  # type: ignore
        _telegram_service = TelegramService(settings.telegram_bot_token)  # type: ignore

    return await get_settings()  # type: ignore



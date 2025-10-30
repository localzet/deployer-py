from pydantic import Field
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
	app_name: str = Field(default="Localzet Deployer", alias="APP_NAME")
	app_env: str = Field(default="development", alias="APP_ENV")
	app_secret: str = Field(default="change_me", alias="APP_SECRET")

	host: str = Field(default="0.0.0.0", alias="HOST")
	port: int = Field(default=8000, alias="PORT")

	database_url: str = Field(default="sqlite+aiosqlite:///./data/app.sqlite3", alias="DATABASE_URL")

	github_webhook_secret: str = Field(default="change_me", alias="GITHUB_WEBHOOK_SECRET")

	portainer_url: str = Field(default="", alias="PORTAINER_URL")
	portainer_api_key: str = Field(default="", alias="PORTAINER_API_KEY")
	portainer_endpoint_id: int = Field(default=1, alias="PORTAINER_ENDPOINT_ID")

	telegram_bot_token: str = Field(default="", alias="TELEGRAM_BOT_TOKEN")
	telegram_default_chat_id: str | None = Field(default=None, alias="TELEGRAM_DEFAULT_CHAT_ID")

	jwt_secret: str = Field(default="change_me", alias="JWT_SECRET")
	jwt_expire_minutes: int = Field(default=1440, alias="JWT_EXPIRE_MINUTES")

	class Config:
		case_sensitive = False
		env_file = ".env"
		env_file_encoding = "utf-8"


settings = Settings()

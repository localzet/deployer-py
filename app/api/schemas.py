"""Pydantic schemas for API."""
from datetime import datetime
from typing import Any
from pydantic import BaseModel, EmailStr, Field


# User schemas
class UserBase(BaseModel):
	username: str
	email: EmailStr


class UserCreate(UserBase):
    password: str = Field(..., min_length=8, max_length=128)


class UserUpdate(BaseModel):
	username: str | None = None
	email: EmailStr | None = None
	is_active: bool | None = None
	is_superuser: bool | None = None
	telegram_chat_id: str | None = None
	password: str | None = Field(default=None, min_length=8, max_length=128)


class UserResponse(UserBase):
	id: int
	is_active: bool
	is_superuser: bool
	telegram_chat_id: str | None
	created_at: datetime
	updated_at: datetime

	class Config:
		from_attributes = True


# Auth schemas
class Token(BaseModel):
	access_token: str
	token_type: str = "bearer"


class LoginRequest(BaseModel):
	username: str
	password: str


# Project schemas
class ProjectBase(BaseModel):
	name: str
	repo_full_name: str
	default_branch: str = "main"
	description: str | None = None


class ProjectCreate(ProjectBase):
	pass


class ProjectUpdate(BaseModel):
	name: str | None = None
	repo_full_name: str | None = None
	default_branch: str | None = None
	description: str | None = None


class ProjectResponse(ProjectBase):
	id: int
	created_at: datetime
	updated_at: datetime

	class Config:
		from_attributes = True


# Team schemas
class TeamBase(BaseModel):
	name: str
	description: str | None = None


class TeamCreate(TeamBase):
	pass


class TeamUpdate(BaseModel):
	name: str | None = None
	description: str | None = None


class TeamResponse(TeamBase):
	id: int
	created_at: datetime

	class Config:
		from_attributes = True


# PortainerBinding schemas
class PortainerBindingBase(BaseModel):
	stack_id: int
	branch: str
	image: str
	portainer_endpoint_id: int | None = None
	auto_deploy: bool = True


class PortainerBindingCreate(PortainerBindingBase):
	project_id: int


class PortainerBindingUpdate(BaseModel):
	stack_id: int | None = None
	branch: str | None = None
	image: str | None = None
	portainer_endpoint_id: int | None = None
	auto_deploy: bool | None = None


class PortainerBindingResponse(PortainerBindingBase):
	id: int
	project_id: int
	created_at: datetime

	class Config:
		from_attributes = True


# WebhookKey schemas
class WebhookKeyCreate(BaseModel):
	project_id: int
	secret: str


class WebhookKeyResponse(BaseModel):
	id: int
	project_id: int
	created_at: datetime

	class Config:
		from_attributes = True


# BuildLog schemas
class BuildLogResponse(BaseModel):
	id: int
	project_id: int | None
	status: str
	log_path: str
	message: str
	branch: str | None
	commit_sha: str | None
	triggered_by: str | None
	created_at: datetime
	completed_at: datetime | None

	class Config:
		from_attributes = True


# NotificationConfig schemas
class NotificationConfigBase(BaseModel):
	telegram_chat_id: str
	notify_on_success: bool = True
	notify_on_failure: bool = True
	interactive_mode: bool = False


class NotificationConfigCreate(NotificationConfigBase):
	project_id: int | None = None


class NotificationConfigUpdate(BaseModel):
	telegram_chat_id: str | None = None
	notify_on_success: bool | None = None
	notify_on_failure: bool | None = None
	interactive_mode: bool | None = None


class NotificationConfigResponse(NotificationConfigBase):
	id: int
	project_id: int | None
	created_at: datetime

	class Config:
		from_attributes = True


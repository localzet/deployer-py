from datetime import datetime
import enum
from sqlalchemy import Integer, String, Text, ForeignKey, Boolean, DateTime, Table, Column
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func

from app.db.session import Base


# Many-to-many relationships
team_user_association = Table(
	"team_users",
	Base.metadata,
	Column("team_id", Integer, ForeignKey("teams.id", ondelete="CASCADE")),
	Column("user_id", Integer, ForeignKey("users.id", ondelete="CASCADE")),
)

team_project_association = Table(
	"team_projects",
	Base.metadata,
	Column("team_id", Integer, ForeignKey("teams.id", ondelete="CASCADE")),
	Column("project_id", Integer, ForeignKey("projects.id", ondelete="CASCADE")),
)

team_container_association = Table(
	"team_containers",
	Base.metadata,
	Column("team_id", Integer, ForeignKey("teams.id", ondelete="CASCADE")),
	Column("container_id", Integer, ForeignKey("containers.id", ondelete="CASCADE")),
)

user_project_association = Table(
	"user_projects",
	Base.metadata,
	Column("user_id", Integer, ForeignKey("users.id", ondelete="CASCADE")),
	Column("project_id", Integer, ForeignKey("projects.id", ondelete="CASCADE")),
)

user_container_association = Table(
	"user_containers",
	Base.metadata,
	Column("user_id", Integer, ForeignKey("users.id", ondelete="CASCADE")),
	Column("container_id", Integer, ForeignKey("containers.id", ondelete="CASCADE")),
)


class PipelineStatus(str, enum.Enum):
	"""Pipeline stage status."""
	PENDING = "pending"
	RUNNING = "running"
	SUCCESS = "success"
	FAILED = "failed"
	CANCELLED = "cancelled"


class User(Base):
	__tablename__ = "users"
	id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
	username: Mapped[str] = mapped_column(String(80), unique=True, index=True)
	email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
	hashed_password: Mapped[str] = mapped_column(String(255))
	is_active: Mapped[bool] = mapped_column(Boolean, default=True)
	is_superuser: Mapped[bool] = mapped_column(Boolean, default=False)
	telegram_chat_id: Mapped[str | None] = mapped_column(String(50), nullable=True)
	created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
	updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
	
	teams: Mapped[list["Team"]] = relationship(secondary=team_user_association, back_populates="users")
	projects: Mapped[list["Project"]] = relationship(secondary=user_project_association, back_populates="users")
	containers: Mapped[list["Container"]] = relationship(secondary=user_container_association, back_populates="users")


class Team(Base):
	__tablename__ = "teams"
	id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
	name: Mapped[str] = mapped_column(String(200), unique=True, index=True)
	description: Mapped[str | None] = mapped_column(Text, nullable=True)
	created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
	
	users: Mapped[list["User"]] = relationship(secondary=team_user_association, back_populates="teams")
	projects: Mapped[list["Project"]] = relationship(secondary=team_project_association, back_populates="teams")
	containers: Mapped[list["Container"]] = relationship(secondary=team_container_association, back_populates="teams")


class Project(Base):
	__tablename__ = "projects"
	id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
	name: Mapped[str] = mapped_column(String(200), unique=True, index=True)
	description: Mapped[str | None] = mapped_column(Text, nullable=True)
	github_token: Mapped[str | None] = mapped_column(String(500), nullable=True)  # GitHub token for private repos
	created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
	updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
	
	teams: Mapped[list["Team"]] = relationship(secondary=team_project_association, back_populates="projects")
	users: Mapped[list["User"]] = relationship(secondary=user_project_association, back_populates="projects")
	containers: Mapped[list["Container"]] = relationship(back_populates="project", cascade="all, delete-orphan")
	# Legacy fields - kept for backward compatibility
	webhook_keys: Mapped[list["WebhookKey"]] = relationship(back_populates="project", cascade="all, delete-orphan")
	bindings: Mapped[list["PortainerBinding"]] = relationship(back_populates="project", cascade="all, delete-orphan")
	build_logs: Mapped[list["BuildLog"]] = relationship(back_populates="project", cascade="all, delete-orphan")


class WebhookKey(Base):
	__tablename__ = "webhook_keys"
	id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
	project_id: Mapped[int] = mapped_column(ForeignKey("projects.id", ondelete="CASCADE"), index=True)
	secret: Mapped[str] = mapped_column(String(255))
	created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
	
	project: Mapped["Project"] = relationship(back_populates="webhook_keys")


class PortainerBinding(Base):
	__tablename__ = "portainer_bindings"
	id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
	project_id: Mapped[int] = mapped_column(ForeignKey("projects.id", ondelete="CASCADE"), index=True)
	stack_id: Mapped[int] = mapped_column(Integer)
	branch: Mapped[str] = mapped_column(String(120), index=True)
	image: Mapped[str] = mapped_column(String(300))
	portainer_endpoint_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
	auto_deploy: Mapped[bool] = mapped_column(Boolean, default=True)
	created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
	
	project: Mapped["Project"] = relationship(back_populates="bindings")


class BuildLog(Base):
	__tablename__ = "build_logs"
	id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
	project_id: Mapped[int | None] = mapped_column(ForeignKey("projects.id", ondelete="SET NULL"), index=True, nullable=True)
	status: Mapped[str] = mapped_column(String(50), index=True)  # pending, success, failed, cancelled
	log_path: Mapped[str] = mapped_column(String(500))
	message: Mapped[str] = mapped_column(Text())
	branch: Mapped[str | None] = mapped_column(String(120), nullable=True)
	commit_sha: Mapped[str | None] = mapped_column(String(40), nullable=True)
	triggered_by: Mapped[str | None] = mapped_column(String(100), nullable=True)  # webhook, manual, telegram
	created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
	completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
	
	project: Mapped["Project | None"] = relationship(back_populates="build_logs")


class Container(Base):
	__tablename__ = "containers"
	id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
	uuid: Mapped[str] = mapped_column(String(36), unique=True, index=True)  # UUID for webhook URL
	name: Mapped[str] = mapped_column(String(200), index=True)
	description: Mapped[str | None] = mapped_column(Text, nullable=True)
	project_id: Mapped[int | None] = mapped_column(ForeignKey("projects.id", ondelete="SET NULL"), index=True, nullable=True)
	
	# GitHub configuration
	github_repo: Mapped[str] = mapped_column(String(300), index=True)  # owner/repo
	github_branch: Mapped[str] = mapped_column(String(120), index=True)  # branch to listen
	github_token: Mapped[str | None] = mapped_column(String(500), nullable=True)  # GitHub token (overrides project token)
	
	# Docker configuration
	docker_image: Mapped[str] = mapped_column(String(300))  # Docker image name to build
	
	# Portainer configuration
	portainer_webhook_url: Mapped[str] = mapped_column(String(500))  # Portainer stack webhook URL
	
	# Webhook secret for GitHub
	webhook_secret: Mapped[str] = mapped_column(String(255))
	
	created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
	updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
	
	project: Mapped["Project | None"] = relationship(back_populates="containers")
	teams: Mapped[list["Team"]] = relationship(secondary=team_container_association, back_populates="containers")
	users: Mapped[list["User"]] = relationship(secondary=user_container_association, back_populates="containers")
	pipeline_runs: Mapped[list["PipelineRun"]] = relationship(back_populates="container", cascade="all, delete-orphan")


class PipelineRun(Base):
	__tablename__ = "pipeline_runs"
	id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
	container_id: Mapped[int] = mapped_column(ForeignKey("containers.id", ondelete="CASCADE"), index=True)
	status: Mapped[str] = mapped_column(String(50), index=True)  # pending, running, success, failed, cancelled
	branch: Mapped[str | None] = mapped_column(String(120), nullable=True)
	commit_sha: Mapped[str | None] = mapped_column(String(40), nullable=True)
	triggered_by: Mapped[str | None] = mapped_column(String(100), nullable=True)  # webhook, manual, telegram
	created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
	completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
	
	container: Mapped["Container"] = relationship(back_populates="pipeline_runs")
	stages: Mapped[list["PipelineStage"]] = relationship(back_populates="run", cascade="all, delete-orphan", order_by="PipelineStage.order")


class PipelineStage(Base):
	__tablename__ = "pipeline_stages"
	id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
	run_id: Mapped[int] = mapped_column(ForeignKey("pipeline_runs.id", ondelete="CASCADE"), index=True)
	name: Mapped[str] = mapped_column(String(200))  # e.g., "clone", "build", "deploy"
	order: Mapped[int] = mapped_column(Integer)  # Order of stage execution
	status: Mapped[str] = mapped_column(String(50), index=True)  # pending, running, success, failed
	error_message: Mapped[str | None] = mapped_column(Text, nullable=True)  # Error details if failed
	log_output: Mapped[str | None] = mapped_column(Text, nullable=True)  # Stage log output
	started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
	completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
	
	run: Mapped["PipelineRun"] = relationship(back_populates="stages")


class NotificationConfig(Base):
	__tablename__ = "notification_configs"
	id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
	project_id: Mapped[int | None] = mapped_column(ForeignKey("projects.id", ondelete="CASCADE"), index=True, nullable=True)
	telegram_chat_id: Mapped[str] = mapped_column(String(50), index=True)
	notify_on_success: Mapped[bool] = mapped_column(Boolean, default=True)
	notify_on_failure: Mapped[bool] = mapped_column(Boolean, default=True)
	interactive_mode: Mapped[bool] = mapped_column(Boolean, default=False)
	created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

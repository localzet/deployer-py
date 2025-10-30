from datetime import datetime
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


class Team(Base):
	__tablename__ = "teams"
	id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
	name: Mapped[str] = mapped_column(String(200), unique=True, index=True)
	description: Mapped[str | None] = mapped_column(Text, nullable=True)
	created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
	
	users: Mapped[list["User"]] = relationship(secondary=team_user_association, back_populates="teams")
	projects: Mapped[list["Project"]] = relationship(secondary=team_project_association, back_populates="teams")


class Project(Base):
	__tablename__ = "projects"
	id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
	name: Mapped[str] = mapped_column(String(200), unique=True, index=True)
	repo_full_name: Mapped[str] = mapped_column(String(300), index=True)
	default_branch: Mapped[str] = mapped_column(String(120), default="main")
	description: Mapped[str | None] = mapped_column(Text, nullable=True)
	created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
	updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
	
	teams: Mapped[list["Team"]] = relationship(secondary=team_project_association, back_populates="projects")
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


class NotificationConfig(Base):
	__tablename__ = "notification_configs"
	id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
	project_id: Mapped[int | None] = mapped_column(ForeignKey("projects.id", ondelete="CASCADE"), index=True, nullable=True)
	telegram_chat_id: Mapped[str] = mapped_column(String(50), index=True)
	notify_on_success: Mapped[bool] = mapped_column(Boolean, default=True)
	notify_on_failure: Mapped[bool] = mapped_column(Boolean, default=True)
	interactive_mode: Mapped[bool] = mapped_column(Boolean, default=False)
	created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

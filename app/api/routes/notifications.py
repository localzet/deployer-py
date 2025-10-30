"""Notification configuration routes."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.core.deps import get_db
from app.core.security import get_current_active_superuser, check_team_access, get_current_user
from app.db.models import NotificationConfig, Project, User
from app.api.schemas import NotificationConfigCreate, NotificationConfigUpdate, NotificationConfigResponse

router = APIRouter()


@router.get("/project/{project_id}", response_model=list[NotificationConfigResponse])
async def list_notifications(
	project_id: int,
	db: AsyncSession = Depends(get_db),
	current_user: User = Depends(get_current_user),
) -> list[NotificationConfig]:
	"""List notification configs for a project."""
	stmt = select(Project).where(Project.id == project_id)
	result = await db.execute(stmt)
	project = result.scalar_one_or_none()
	
	if not project:
		raise HTTPException(status_code=404, detail="Project not found")
	
	if not current_user.is_superuser:
		if not check_team_access(current_user, project.teams):
			raise HTTPException(status_code=403, detail="Access denied")
	
	stmt = select(NotificationConfig).where(NotificationConfig.project_id == project_id)
	result = await db.execute(stmt)
	return list(result.scalars().all())


@router.post("/", response_model=NotificationConfigResponse, status_code=201)
async def create_notification(
	notif_data: NotificationConfigCreate,
	db: AsyncSession = Depends(get_db),
	current_user: User = Depends(get_current_active_superuser),
) -> NotificationConfig:
	"""Create notification config (superuser only)."""
	notif = NotificationConfig(**notif_data.model_dump())
	db.add(notif)
	await db.commit()
	await db.refresh(notif)
	return notif


@router.put("/{notif_id}", response_model=NotificationConfigResponse)
async def update_notification(
	notif_id: int,
	notif_data: NotificationConfigUpdate,
	db: AsyncSession = Depends(get_db),
	current_user: User = Depends(get_current_active_superuser),
) -> NotificationConfig:
	"""Update notification config (superuser only)."""
	stmt = select(NotificationConfig).where(NotificationConfig.id == notif_id)
	result = await db.execute(stmt)
	notif = result.scalar_one_or_none()
	
	if not notif:
		raise HTTPException(status_code=404, detail="Notification config not found")
	
	update_data = notif_data.model_dump(exclude_unset=True)
	for field, value in update_data.items():
		setattr(notif, field, value)
	
	await db.commit()
	await db.refresh(notif)
	return notif


@router.delete("/{notif_id}", status_code=204)
async def delete_notification(
	notif_id: int,
	db: AsyncSession = Depends(get_db),
	current_user: User = Depends(get_current_active_superuser),
) -> None:
	"""Delete notification config (superuser only)."""
	stmt = select(NotificationConfig).where(NotificationConfig.id == notif_id)
	result = await db.execute(stmt)
	notif = result.scalar_one_or_none()
	
	if not notif:
		raise HTTPException(status_code=404, detail="Notification config not found")
	
	await db.delete(notif)
	await db.commit()


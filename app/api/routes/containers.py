"""Container management routes."""
import uuid
import secrets
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.core.deps import get_db
from app.core.security import get_current_user, check_container_access, get_current_active_superuser
from app.core.config import settings
from app.db.models import Container, Project, User, Team
from app.api.schemas import ContainerCreate, ContainerUpdate, ContainerResponse

router = APIRouter()


def _generate_webhook_url(container_uuid: str) -> str:
	"""Generate webhook URL for container."""
	base_url = getattr(settings, 'webhook_base_url', 'http://localhost:8000')
	return f"{base_url}/api/webhooks/container/{container_uuid}"


@router.get("/", response_model=list[ContainerResponse])
async def list_containers(
	db: AsyncSession = Depends(get_db),
	current_user: User = Depends(get_current_user),
) -> list[Container]:
	"""List all containers accessible to user."""
	stmt = select(Container)
	result = await db.execute(stmt)
	containers = list(result.scalars().all())
	
	# Filter by access check
	accessible = []
	for container in containers:
		if check_container_access(current_user, container):
			accessible.append(container)
	
	return accessible


@router.post("/", response_model=ContainerResponse, status_code=status.HTTP_201_CREATED)
async def create_container(
	container_data: ContainerCreate,
	db: AsyncSession = Depends(get_db),
	current_user: User = Depends(get_current_active_superuser),
) -> Container:
	"""Create new container (superuser only)."""
	# Generate UUID and webhook secret
	container_uuid = str(uuid.uuid4())
	webhook_secret = secrets.token_urlsafe(32)
	
	# Check project access if project_id is provided
	if container_data.project_id:
		stmt = select(Project).where(Project.id == container_data.project_id)
		result = await db.execute(stmt)
		project = result.scalar_one_or_none()
		if not project:
			raise HTTPException(status_code=404, detail="Project not found")
	
	container = Container(
		uuid=container_uuid,
		webhook_secret=webhook_secret,
		**container_data.model_dump(),
	)
	db.add(container)
	await db.commit()
	await db.refresh(container)
	return container


@router.get("/{container_id}", response_model=ContainerResponse)
async def get_container(
	container_id: int,
	db: AsyncSession = Depends(get_db),
	current_user: User = Depends(get_current_user),
) -> Container:
	"""Get container by ID."""
	stmt = select(Container).where(Container.id == container_id)
	result = await db.execute(stmt)
	container = result.scalar_one_or_none()
	
	if not container:
		raise HTTPException(status_code=404, detail="Container not found")
	
	if not check_container_access(current_user, container):
		raise HTTPException(status_code=403, detail="Access denied")
	
	return container


@router.get("/uuid/{container_uuid}", response_model=ContainerResponse)
async def get_container_by_uuid(
	container_uuid: str,
	db: AsyncSession = Depends(get_db),
	current_user: User = Depends(get_current_user),
) -> Container:
	"""Get container by UUID."""
	stmt = select(Container).where(Container.uuid == container_uuid)
	result = await db.execute(stmt)
	container = result.scalar_one_or_none()
	
	if not container:
		raise HTTPException(status_code=404, detail="Container not found")
	
	if not check_container_access(current_user, container):
		raise HTTPException(status_code=403, detail="Access denied")
	
	return container


@router.put("/{container_id}", response_model=ContainerResponse)
async def update_container(
	container_id: int,
	container_data: ContainerUpdate,
	db: AsyncSession = Depends(get_db),
	current_user: User = Depends(get_current_active_superuser),
) -> Container:
	"""Update container (superuser only)."""
	stmt = select(Container).where(Container.id == container_id)
	result = await db.execute(stmt)
	container = result.scalar_one_or_none()
	
	if not container:
		raise HTTPException(status_code=404, detail="Container not found")
	
	update_data = container_data.model_dump(exclude_unset=True, exclude={"user_ids", "team_ids"})
	
	# Update basic fields
	for field, value in update_data.items():
		setattr(container, field, value)
	
	# Update user assignments
	if container_data.user_ids is not None:
		stmt = select(User).where(User.id.in_(container_data.user_ids))
		result = await db.execute(stmt)
		container.users = list(result.scalars().all())
	
	# Update team assignments
	if container_data.team_ids is not None:
		stmt = select(Team).where(Team.id.in_(container_data.team_ids))
		result = await db.execute(stmt)
		container.teams = list(result.scalars().all())
	
	await db.commit()
	await db.refresh(container)
	return container


@router.delete("/{container_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_container(
	container_id: int,
	db: AsyncSession = Depends(get_db),
	current_user: User = Depends(get_current_active_superuser),
) -> None:
	"""Delete container (superuser only)."""
	stmt = select(Container).where(Container.id == container_id)
	result = await db.execute(stmt)
	container = result.scalar_one_or_none()
	
	if not container:
		raise HTTPException(status_code=404, detail="Container not found")
	
	await db.delete(container)
	await db.commit()


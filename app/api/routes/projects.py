"""Project management routes."""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.core.deps import get_db
from app.core.security import get_current_user, check_project_access, get_current_active_superuser
from app.db.models import Project, User, Team
from app.api.schemas import ProjectCreate, ProjectUpdate, ProjectResponse

router = APIRouter()


@router.get("/", response_model=list[ProjectResponse])
async def list_projects(
	db: AsyncSession = Depends(get_db),
	current_user: User = Depends(get_current_user),
) -> list[Project]:
	"""List all projects accessible to user."""
	stmt = select(Project)
	result = await db.execute(stmt)
	projects = list(result.scalars().all())
	
	# Filter by access check
	accessible = []
	for project in projects:
		if check_project_access(current_user, project):
			accessible.append(project)
	
	return accessible


@router.post("/", response_model=ProjectResponse, status_code=status.HTTP_201_CREATED)
async def create_project(
	project_data: ProjectCreate,
	db: AsyncSession = Depends(get_db),
	current_user: User = Depends(get_current_active_superuser),
) -> Project:
	"""Create new project (superuser only)."""
	project = Project(**project_data.model_dump())
	db.add(project)
	await db.commit()
	await db.refresh(project)
	return project


@router.get("/{project_id}", response_model=ProjectResponse)
async def get_project(
	project_id: int,
	db: AsyncSession = Depends(get_db),
	current_user: User = Depends(get_current_user),
) -> Project:
	"""Get project by ID."""
	stmt = select(Project).where(Project.id == project_id)
	result = await db.execute(stmt)
	project = result.scalar_one_or_none()
	
	if not project:
		raise HTTPException(status_code=404, detail="Project not found")
	
	if not check_project_access(current_user, project):
		raise HTTPException(status_code=403, detail="Access denied")
	
	return project


@router.put("/{project_id}", response_model=ProjectResponse)
async def update_project(
	project_id: int,
	project_data: ProjectUpdate,
	db: AsyncSession = Depends(get_db),
	current_user: User = Depends(get_current_active_superuser),
) -> Project:
	"""Update project (superuser only)."""
	stmt = select(Project).where(Project.id == project_id)
	result = await db.execute(stmt)
	project = result.scalar_one_or_none()
	
	if not project:
		raise HTTPException(status_code=404, detail="Project not found")
	
	update_data = project_data.model_dump(exclude_unset=True, exclude={"user_ids", "team_ids"})
	
	# Update basic fields
	for field, value in update_data.items():
		setattr(project, field, value)
	
	# Update user assignments
	if project_data.user_ids is not None:
		stmt = select(User).where(User.id.in_(project_data.user_ids))
		result = await db.execute(stmt)
		project.users = list(result.scalars().all())
	
	# Update team assignments
	if project_data.team_ids is not None:
		stmt = select(Team).where(Team.id.in_(project_data.team_ids))
		result = await db.execute(stmt)
		project.teams = list(result.scalars().all())
	
	await db.commit()
	await db.refresh(project)
	return project


@router.delete("/{project_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_project(
	project_id: int,
	db: AsyncSession = Depends(get_db),
	current_user: User = Depends(get_current_active_superuser),
) -> None:
	"""Delete project (superuser only)."""
	stmt = select(Project).where(Project.id == project_id)
	result = await db.execute(stmt)
	project = result.scalar_one_or_none()
	
	if not project:
		raise HTTPException(status_code=404, detail="Project not found")
	
	await db.delete(project)
	await db.commit()


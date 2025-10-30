"""Portainer binding routes."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.core.deps import get_db
from app.core.security import get_current_user, check_team_access, get_current_active_superuser
from app.db.models import PortainerBinding, Project, User
from app.api.schemas import PortainerBindingCreate, PortainerBindingUpdate, PortainerBindingResponse

router = APIRouter()


@router.get("/project/{project_id}", response_model=list[PortainerBindingResponse])
async def list_bindings(
	project_id: int,
	db: AsyncSession = Depends(get_db),
	current_user: User = Depends(get_current_user),
) -> list[PortainerBinding]:
	"""List bindings for a project."""
	stmt = select(Project).where(Project.id == project_id)
	result = await db.execute(stmt)
	project = result.scalar_one_or_none()
	
	if not project:
		raise HTTPException(status_code=404, detail="Project not found")
	
	if not current_user.is_superuser:
		if not check_team_access(current_user, project.teams):
			raise HTTPException(status_code=403, detail="Access denied")
	
	stmt = select(PortainerBinding).where(PortainerBinding.project_id == project_id)
	result = await db.execute(stmt)
	return list(result.scalars().all())


@router.post("/", response_model=PortainerBindingResponse, status_code=201)
async def create_binding(
	binding_data: PortainerBindingCreate,
	db: AsyncSession = Depends(get_db),
	current_user: User = Depends(get_current_active_superuser),
) -> PortainerBinding:
	"""Create new binding (superuser only)."""
	binding = PortainerBinding(**binding_data.model_dump())
	db.add(binding)
	await db.commit()
	await db.refresh(binding)
	return binding


@router.put("/{binding_id}", response_model=PortainerBindingResponse)
async def update_binding(
	binding_id: int,
	binding_data: PortainerBindingUpdate,
	db: AsyncSession = Depends(get_db),
	current_user: User = Depends(get_current_active_superuser),
) -> PortainerBinding:
	"""Update binding (superuser only)."""
	stmt = select(PortainerBinding).where(PortainerBinding.id == binding_id)
	result = await db.execute(stmt)
	binding = result.scalar_one_or_none()
	
	if not binding:
		raise HTTPException(status_code=404, detail="Binding not found")
	
	update_data = binding_data.model_dump(exclude_unset=True)
	for field, value in update_data.items():
		setattr(binding, field, value)
	
	await db.commit()
	await db.refresh(binding)
	return binding


@router.delete("/{binding_id}", status_code=204)
async def delete_binding(
	binding_id: int,
	db: AsyncSession = Depends(get_db),
	current_user: User = Depends(get_current_active_superuser),
) -> None:
	"""Delete binding (superuser only)."""
	stmt = select(PortainerBinding).where(PortainerBinding.id == binding_id)
	result = await db.execute(stmt)
	binding = result.scalar_one_or_none()
	
	if not binding:
		raise HTTPException(status_code=404, detail="Binding not found")
	
	await db.delete(binding)
	await db.commit()


"""Team management routes."""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.core.deps import get_db
from app.core.security import get_current_active_superuser
from app.db.models import Team, User
from app.api.schemas import TeamCreate, TeamUpdate, TeamResponse

router = APIRouter()


@router.get("/", response_model=list[TeamResponse])
async def list_teams(
	db: AsyncSession = Depends(get_db),
	current_user: User = Depends(get_current_active_superuser),
) -> list[Team]:
	"""List all teams (superuser only)."""
	stmt = select(Team)
	result = await db.execute(stmt)
	return list(result.scalars().all())


@router.post("/", response_model=TeamResponse, status_code=status.HTTP_201_CREATED)
async def create_team(
	team_data: TeamCreate,
	db: AsyncSession = Depends(get_db),
	current_user: User = Depends(get_current_active_superuser),
) -> Team:
	"""Create new team (superuser only)."""
	team = Team(**team_data.model_dump())
	db.add(team)
	await db.commit()
	await db.refresh(team)
	return team


@router.get("/{team_id}", response_model=TeamResponse)
async def get_team(
	team_id: int,
	db: AsyncSession = Depends(get_db),
	current_user: User = Depends(get_current_active_superuser),
) -> Team:
	"""Get team by ID (superuser only)."""
	stmt = select(Team).where(Team.id == team_id)
	result = await db.execute(stmt)
	team = result.scalar_one_or_none()
	
	if not team:
		raise HTTPException(status_code=404, detail="Team not found")
	
	return team


@router.put("/{team_id}", response_model=TeamResponse)
async def update_team(
	team_id: int,
	team_data: TeamUpdate,
	db: AsyncSession = Depends(get_db),
	current_user: User = Depends(get_current_active_superuser),
) -> Team:
	"""Update team (superuser only)."""
	stmt = select(Team).where(Team.id == team_id)
	result = await db.execute(stmt)
	team = result.scalar_one_or_none()
	
	if not team:
		raise HTTPException(status_code=404, detail="Team not found")
	
	update_data = team_data.model_dump(exclude_unset=True)
	for field, value in update_data.items():
		setattr(team, field, value)
	
	await db.commit()
	await db.refresh(team)
	return team


@router.delete("/{team_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_team(
	team_id: int,
	db: AsyncSession = Depends(get_db),
	current_user: User = Depends(get_current_active_superuser),
) -> None:
	"""Delete team (superuser only)."""
	stmt = select(Team).where(Team.id == team_id)
	result = await db.execute(stmt)
	team = result.scalar_one_or_none()
	
	if not team:
		raise HTTPException(status_code=404, detail="Team not found")
	
	await db.delete(team)
	await db.commit()


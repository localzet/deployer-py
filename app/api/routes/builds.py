"""Build log routes."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
import aiofiles

from app.core.deps import get_db
from app.core.security import get_current_user, check_team_access
from app.db.models import BuildLog, Project, User
from app.api.schemas import BuildLogResponse

router = APIRouter()


@router.get("/", response_model=list[BuildLogResponse])
async def list_builds(
	project_id: int | None = None,
	limit: int = 50,
	db: AsyncSession = Depends(get_db),
	current_user: User = Depends(get_current_user),
) -> list[BuildLog]:
	"""List build logs."""
	stmt = select(BuildLog).order_by(BuildLog.created_at.desc()).limit(limit)
	
	if project_id:
		stmt = stmt.where(BuildLog.project_id == project_id)
		# Check access
		proj_stmt = select(Project).where(Project.id == project_id)
		result = await db.execute(proj_stmt)
		project = result.scalar_one_or_none()
		if project and not current_user.is_superuser:
			if not check_team_access(current_user, project.teams):
				raise HTTPException(status_code=403, detail="Access denied")
	
	result = await db.execute(stmt)
	builds = list(result.scalars().all())
	
	# Filter by team access for non-superusers
	if not current_user.is_superuser:
		user_team_ids = {team.id for team in current_user.teams}
		filtered = []
		for build in builds:
			if build.project_id:
				proj_stmt = select(Project).where(Project.id == build.project_id)
				result = await db.execute(proj_stmt)
				project = result.scalar_one_or_none()
				if project and check_team_access(current_user, project.teams):
					filtered.append(build)
		builds = filtered
	
	return builds


@router.get("/{build_id}", response_model=BuildLogResponse)
async def get_build(
	build_id: int,
	db: AsyncSession = Depends(get_db),
	current_user: User = Depends(get_current_user),
) -> BuildLog:
	"""Get build log by ID."""
	stmt = select(BuildLog).where(BuildLog.id == build_id)
	result = await db.execute(stmt)
	build = result.scalar_one_or_none()
	
	if not build:
		raise HTTPException(status_code=404, detail="Build not found")
	
	# Check access
	if build.project_id:
		proj_stmt = select(Project).where(Project.id == build.project_id)
		result = await db.execute(proj_stmt)
		project = result.scalar_one_or_none()
		if project and not current_user.is_superuser:
			if not check_team_access(current_user, project.teams):
				raise HTTPException(status_code=403, detail="Access denied")
	
	return build


@router.get("/{build_id}/log")
async def get_build_log(
	build_id: int,
	db: AsyncSession = Depends(get_db),
	current_user: User = Depends(get_current_user),
) -> dict[str, str]:
	"""Get build log file content."""
	stmt = select(BuildLog).where(BuildLog.id == build_id)
	result = await db.execute(stmt)
	build = result.scalar_one_or_none()
	
	if not build:
		raise HTTPException(status_code=404, detail="Build not found")
	
	# Check access
	if build.project_id:
		proj_stmt = select(Project).where(Project.id == build.project_id)
		result = await db.execute(proj_stmt)
		project = result.scalar_one_or_none()
		if project and not current_user.is_superuser:
			if not check_team_access(current_user, project.teams):
				raise HTTPException(status_code=403, detail="Access denied")
	
	try:
		async with aiofiles.open(build.log_path, "r") as f:
			content = await f.read()
		return {"log": content, "build_id": build_id, "status": build.status}
	except FileNotFoundError:
		raise HTTPException(status_code=404, detail="Log file not found")
	except Exception as exc:
		raise HTTPException(status_code=500, detail=f"Failed to read log: {str(exc)}")


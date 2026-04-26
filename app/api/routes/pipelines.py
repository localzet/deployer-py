"""Pipeline management routes."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.core.deps import get_db
from app.core.security import get_current_user, check_container_access
from app.db.models import PipelineRun, Container, User
from app.api.schemas import PipelineRunResponse

router = APIRouter()


@router.get("/container/{container_id}", response_model=list[PipelineRunResponse])
async def list_pipeline_runs(
	container_id: int,
	db: AsyncSession = Depends(get_db),
	current_user: User = Depends(get_current_user),
	limit: int = 50,
) -> list[PipelineRun]:
	"""List pipeline runs for a container."""
	# Check container access
	stmt = select(Container).where(Container.id == container_id)
	result = await db.execute(stmt)
	container = result.scalar_one_or_none()
	
	if not container:
		raise HTTPException(status_code=404, detail="Container not found")
	
	if not check_container_access(current_user, container):
		raise HTTPException(status_code=403, detail="Access denied")
	
	# Get pipeline runs
	stmt = (
		select(PipelineRun)
		.where(PipelineRun.container_id == container_id)
		.order_by(PipelineRun.created_at.desc())
		.limit(limit)
	)
	result = await db.execute(stmt)
	runs = list(result.scalars().all())
	
	# Load stages for each run
	for run in runs:
		await db.refresh(run, ["stages"])
	
	return runs


@router.get("/{run_id}", response_model=PipelineRunResponse)
async def get_pipeline_run(
	run_id: int,
	db: AsyncSession = Depends(get_db),
	current_user: User = Depends(get_current_user),
) -> PipelineRun:
	"""Get pipeline run by ID."""
	stmt = select(PipelineRun).where(PipelineRun.id == run_id)
	result = await db.execute(stmt)
	run = result.scalar_one_or_none()
	
	if not run:
		raise HTTPException(status_code=404, detail="Pipeline run not found")
	
	# Check container access
	await db.refresh(run, ["container"])
	if not check_container_access(current_user, run.container):
		raise HTTPException(status_code=403, detail="Access denied")
	
	# Load stages
	await db.refresh(run, ["stages"])
	return run


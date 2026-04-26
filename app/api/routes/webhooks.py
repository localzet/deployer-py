from fastapi import APIRouter, Header, Request, HTTPException, Depends, Path
from loguru import logger
import json
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.core.config import settings
from app.core.deps import get_db
from app.utils.github import verify_github_webhook
from app.services.build import BuildService
from app.db.models import Container

router = APIRouter()


@router.post("/github")
async def github_webhook(
	request: Request,
	x_hub_signature_256: str | None = Header(default=None, alias="X-Hub-Signature-256"),
	x_github_event: str | None = Header(default=None, alias="X-GitHub-Event"),
	db: AsyncSession = Depends(get_db),
):
	"""Handle GitHub webhook events."""
	payload_bytes = await request.body()
	
	# Verify signature
	if settings.github_webhook_secret and settings.github_webhook_secret != "change_me":
		ok = verify_github_webhook(payload_bytes, settings.github_webhook_secret, x_hub_signature_256)
		if not ok:
			logger.warning("GitHub webhook signature verification failed")
			raise HTTPException(status_code=401, detail="Invalid signature")
	
	# Parse JSON
	try:
		payload_str = payload_bytes.decode("utf-8")
		json_payload = json.loads(payload_str)
	except Exception as exc:
		logger.error("Failed to parse webhook payload: {}", exc)
		raise HTTPException(status_code=400, detail="Invalid JSON")
	
	repo = json_payload.get("repository", {})
	repo_full_name = repo.get("full_name", "")
	
	logger.info(
		"Received GitHub webhook: event={}, repo={}",
		x_github_event,
		repo_full_name,
	)
	
	# Handle push events (deployments)
	if x_github_event == "push":
		ref = json_payload.get("ref", "")
		if ref.startswith("refs/heads/"):
			branch = ref.replace("refs/heads/", "")
			commit = json_payload.get("head_commit", {})
			commit_sha = commit.get("id") if commit else None
			
			build_service = BuildService()
			build_log = await build_service.process_webhook(
				session=db,
				repo_full_name=repo_full_name,
				branch=branch,
				commit_sha=commit_sha,
				triggered_by="webhook",
			)
			
			if build_log:
				logger.info("Build {} created for {}/{}", build_log.id, repo_full_name, branch)
				return {
					"status": "accepted",
					"build_id": build_log.id,
					"message": f"Deployment triggered for {branch}",
				}
	
	# Handle other events
	return {"status": "accepted", "message": f"Event {x_github_event} received"}


@router.post("/container/{container_uuid}")
async def container_webhook(
	request: Request,
	container_uuid: str = Path(..., description="Container UUID"),
	x_hub_signature_256: str | None = Header(default=None, alias="X-Hub-Signature-256"),
	x_github_event: str | None = Header(default=None, alias="X-GitHub-Event"),
	db: AsyncSession = Depends(get_db),
):
	"""Handle GitHub webhook events for specific container by UUID."""
	payload_bytes = await request.body()
	
	# Find container by UUID
	stmt = select(Container).where(Container.uuid == container_uuid)
	result = await db.execute(stmt)
	container = result.scalar_one_or_none()
	
	if not container:
		logger.warning("Container not found for UUID: {}", container_uuid)
		raise HTTPException(status_code=404, detail="Container not found")
	
	# Verify signature with container's webhook secret
	ok = verify_github_webhook(payload_bytes, container.webhook_secret, x_hub_signature_256)
	if not ok:
		logger.warning("GitHub webhook signature verification failed for container {}", container_uuid)
		raise HTTPException(status_code=401, detail="Invalid signature")
	
	# Parse JSON
	try:
		payload_str = payload_bytes.decode("utf-8")
		json_payload = json.loads(payload_str)
	except Exception as exc:
		logger.error("Failed to parse webhook payload: {}", exc)
		raise HTTPException(status_code=400, detail="Invalid JSON")
	
	repo = json_payload.get("repository", {})
	repo_full_name = repo.get("full_name", "")
	
	logger.info(
		"Received GitHub webhook for container {}: event={}, repo={}",
		container_uuid,
		x_github_event,
		repo_full_name,
	)
	
	# Verify repo matches container's repo
	if repo_full_name != container.github_repo:
		logger.warning(
			"Repository mismatch: webhook repo={}, container repo={}",
			repo_full_name,
			container.github_repo,
		)
		return {"status": "ignored", "message": "Repository mismatch"}
	
	# Handle push and pull_request events
	if x_github_event == "push":
		ref = json_payload.get("ref", "")
		if ref.startswith("refs/heads/"):
			branch = ref.replace("refs/heads/", "")
			
			# Check if this branch matches container's branch
			if branch != container.github_branch:
				logger.info("Branch {} does not match container branch {}", branch, container.github_branch)
				return {"status": "ignored", "message": f"Branch {branch} does not match container branch"}
			
			commit = json_payload.get("head_commit", {})
			commit_sha = commit.get("id") if commit else None
			
			# Trigger pipeline
			build_service = BuildService()
			pipeline_run = await build_service.process_container_webhook(
				session=db,
				container=container,
				branch=branch,
				commit_sha=commit_sha,
				triggered_by="webhook",
			)
			
			if pipeline_run:
				logger.info("Pipeline run {} created for container {}", pipeline_run.id, container_uuid)
				return {
					"status": "accepted",
					"pipeline_run_id": pipeline_run.id,
					"message": f"Pipeline triggered for {branch}",
				}
	
	elif x_github_event == "pull_request":
		# Handle pull request events
		pr = json_payload.get("pull_request", {})
		pr_action = json_payload.get("action", "")
		base_branch = pr.get("base", {}).get("ref", "")
		
		# Check if PR targets container's branch
		if base_branch == container.github_branch and pr_action in ["opened", "synchronize", "reopened"]:
			commit_sha = pr.get("head", {}).get("sha")
			
			build_service = BuildService()
			pipeline_run = await build_service.process_container_webhook(
				session=db,
				container=container,
				branch=base_branch,
				commit_sha=commit_sha,
				triggered_by="webhook",
			)
			
			if pipeline_run:
				logger.info("Pipeline run {} created for container {} (PR)", pipeline_run.id, container_uuid)
				return {
					"status": "accepted",
					"pipeline_run_id": pipeline_run.id,
					"message": f"Pipeline triggered for PR to {base_branch}",
				}
	
	# Handle other events
	return {"status": "accepted", "message": f"Event {x_github_event} received"}

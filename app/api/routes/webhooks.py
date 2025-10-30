from fastapi import APIRouter, Header, Request, HTTPException, Depends
from loguru import logger
import json

from app.core.config import settings
from app.core.deps import get_db
from app.utils.github import verify_github_webhook
from app.services.build import BuildService
from sqlalchemy.ext.asyncio import AsyncSession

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

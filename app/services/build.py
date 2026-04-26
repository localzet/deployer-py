"""Build processing service."""
import os
import asyncio
from datetime import datetime
from typing import Any
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from loguru import logger
import aiofiles
import httpx

from app.db.models import Project, PortainerBinding, BuildLog, NotificationConfig, Container, PipelineRun, PipelineStage
from app.db.session import session_factory
from app.services.portainer import PortainerClient, PortainerError
from app.services.telegram import get_telegram_service

LOG_DIR = os.path.join(os.getcwd(), "logs", "builds")
REPO_DIR = os.path.join(os.getcwd(), "repos")


class BuildService:
	"""Service for processing builds and deployments."""
	
	def __init__(self) -> None:
		self.portainer = PortainerClient()
		self.telegram = get_telegram_service()
		os.makedirs(LOG_DIR, exist_ok=True)
		os.makedirs(REPO_DIR, exist_ok=True)
	
	async def process_webhook(
		self,
		session: AsyncSession,
		repo_full_name: str,
		branch: str,
		commit_sha: str | None = None,
		triggered_by: str = "webhook",
	) -> BuildLog | None:
		"""
		Process GitHub webhook and trigger deployment if needed.
		
		Args:
			session: Database session
			repo_full_name: Repository full name (owner/repo)
			branch: Branch name
			commit_sha: Commit SHA
			triggered_by: Who triggered this (webhook, manual, telegram)
		
		Returns:
			BuildLog instance or None if no deployment needed
		"""
		# Find project
		stmt = select(Project).where(Project.repo_full_name == repo_full_name)
		result = await session.execute(stmt)
		project = result.scalar_one_or_none()
		
		if not project:
			logger.warning("Project not found for repo: {}", repo_full_name)
			return None
		
		# Find binding for this branch
		stmt = select(PortainerBinding).where(
			PortainerBinding.project_id == project.id,
			PortainerBinding.branch == branch,
			PortainerBinding.auto_deploy == True,
		)
		result = await session.execute(stmt)
		binding = result.scalar_one_or_none()
		
		if not binding:
			logger.info("No auto-deploy binding for {}:{}", repo_full_name, branch)
			return None
		
		# Create build log
		build_log = BuildLog(
			project_id=project.id,
			status="pending",
			log_path="",
			message=f"Deploy {branch} from {repo_full_name}",
			branch=branch,
			commit_sha=commit_sha,
			triggered_by=triggered_by,
		)
		session.add(build_log)
		await session.flush()
		await session.refresh(build_log)
		
		# Get notification configs
		stmt = select(NotificationConfig).where(NotificationConfig.project_id == project.id)
		result = await session.execute(stmt)
		notifications = result.scalars().all()
		
		# Start deployment
		try:
			log_path = os.path.join(LOG_DIR, f"build_{build_log.id}.log")
			build_log.log_path = log_path
			await session.commit()
			
			async with aiofiles.open(log_path, "w") as f:
				await f.write(f"Build {build_log.id} started at {datetime.utcnow()}\n")
				await f.write(f"Project: {project.name}\n")
				await f.write(f"Branch: {branch}\n")
				await f.write(f"Commit: {commit_sha or 'N/A'}\n")
				await f.write(f"Stack ID: {binding.stack_id}\n")
				await f.write("-" * 50 + "\n\n")
			
			# Send notifications
			interactive = any(n.interactive_mode for n in notifications)
			for notif in notifications:
				if notif.interactive_mode:
					interactive = True
			
			msg = (
				f"🚀 *New Deployment*\n\n"
				f"*Project:* {project.name}\n"
				f"*Branch:* `{branch}`\n"
				f"*Commit:* `{commit_sha[:7] if commit_sha else 'N/A'}`\n"
				f"*Stack:* {binding.stack_id}\n\n"
				f"Build ID: `{build_log.id}`"
			)
			
			for notif in notifications:
				await self.telegram.send_notification(
					msg,
					chat_id=notif.telegram_chat_id,
					interactive=interactive,
					build_id=str(build_log.id),
					on_approve=lambda bid=build_log.id: self._deploy_async(session, bid),
					on_cancel=lambda bid=build_log.id: self._cancel_async(session, bid),
				)
			
			# Deploy immediately if not interactive
			if not interactive:
				await self._deploy(session, build_log.id, binding)
			
			return build_log
		except Exception as exc:
			logger.error("Failed to process webhook: {}", exc)
			build_log.status = "failed"
			build_log.message = f"Error: {str(exc)}"
			await session.commit()
			return build_log
	
	async def _deploy_async(self, session: AsyncSession, build_id: int) -> None:
		"""Async wrapper for deploy."""
		async with session_factory() as new_session:
			stmt = select(BuildLog).where(BuildLog.id == build_id)
			result = await new_session.execute(stmt)
			build_log = result.scalar_one_or_none()
			if build_log:
				stmt = select(PortainerBinding).where(
					PortainerBinding.project_id == build_log.project_id,
					PortainerBinding.branch == build_log.branch,
				)
				result = await new_session.execute(stmt)
				binding = result.scalar_one_or_none()
				if binding:
					await self._deploy(new_session, build_id, binding)
	
	async def _cancel_async(self, session: AsyncSession, build_id: int) -> None:
		"""Async wrapper for cancel."""
		async with session_factory() as new_session:
			stmt = select(BuildLog).where(BuildLog.id == build_id)
			result = await new_session.execute(stmt)
			build_log = result.scalar_one_or_none()
			if build_log:
				build_log.status = "cancelled"
				build_log.completed_at = datetime.utcnow()
				await new_session.commit()
	
	async def _deploy(
		self,
		session: AsyncSession,
		build_id: int,
		binding: PortainerBinding,
	) -> None:
		"""Execute actual deployment."""
		stmt = select(BuildLog).where(BuildLog.id == build_id)
		result = await session.execute(stmt)
		build_log = result.scalar_one_or_none()
		if not build_log:
			return
		
		try:
			async with aiofiles.open(build_log.log_path, "a") as f:
				await f.write(f"Starting Portainer redeploy...\n")
			
			# Redeploy stack
			await self.portainer.redeploy_stack(
				binding.stack_id,
				endpoint_id=binding.portainer_endpoint_id,
			)
			
			build_log.status = "success"
			build_log.completed_at = datetime.utcnow()
			build_log.message = f"Successfully deployed stack {binding.stack_id}"
			
			async with aiofiles.open(build_log.log_path, "a") as f:
				await f.write(f"\nDeployment completed successfully at {datetime.utcnow()}\n")
			
			# Send success notifications
			stmt = select(NotificationConfig).where(
				NotificationConfig.project_id == binding.project_id,
				NotificationConfig.notify_on_success == True,
			)
			result = await session.execute(stmt)
			for notif in result.scalars():
				await self.telegram.send_simple(
					f"✅ *Deployment Success*\n\n"
					f"Project ID: {binding.project_id}\n"
					f"Build ID: {build_id}\n"
					f"Stack: {binding.stack_id}",
					chat_id=notif.telegram_chat_id,
				)
			
		except PortainerError as exc:
			build_log.status = "failed"
			build_log.completed_at = datetime.utcnow()
			build_log.message = f"Portainer error: {str(exc)}"
			
			async with aiofiles.open(build_log.log_path, "a") as f:
				await f.write(f"\nERROR: {str(exc)}\n")
			
			# Send failure notifications
			stmt = select(NotificationConfig).where(
				NotificationConfig.project_id == binding.project_id,
				NotificationConfig.notify_on_failure == True,
			)
			result = await session.execute(stmt)
			for notif in result.scalars():
				await self.telegram.send_simple(
					f"❌ *Deployment Failed*\n\n"
					f"Project ID: {binding.project_id}\n"
					f"Build ID: {build_id}\n"
					f"Error: {str(exc)}",
					chat_id=notif.telegram_chat_id,
				)
		except Exception as exc:
			build_log.status = "failed"
			build_log.completed_at = datetime.utcnow()
			build_log.message = f"Unexpected error: {str(exc)}"
			logger.exception("Unexpected deployment error")
		
		await session.commit()
	
	async def process_container_webhook(
		self,
		session: AsyncSession,
		container: Container,
		branch: str,
		commit_sha: str | None = None,
		triggered_by: str = "webhook",
	) -> PipelineRun | None:
		"""
		Process container webhook and trigger pipeline.
		
		Args:
			session: Database session
			container: Container instance
			branch: Branch name
			commit_sha: Commit SHA
			triggered_by: Who triggered this (webhook, manual, telegram)
		
		Returns:
			PipelineRun instance or None if failed
		"""
		# Create pipeline run
		pipeline_run = PipelineRun(
			container_id=container.id,
			status="pending",
			branch=branch,
			commit_sha=commit_sha,
			triggered_by=triggered_by,
		)
		session.add(pipeline_run)
		await session.flush()
		await session.refresh(pipeline_run)
		
		# Create pipeline stages
		stages = [
			PipelineStage(run_id=pipeline_run.id, name="clone", order=1, status="pending"),
			PipelineStage(run_id=pipeline_run.id, name="build", order=2, status="pending"),
			PipelineStage(run_id=pipeline_run.id, name="deploy", order=3, status="pending"),
		]
		for stage in stages:
			session.add(stage)
		await session.commit()
		await session.refresh(pipeline_run)
		
		# Start pipeline execution asynchronously
		asyncio.create_task(self._execute_pipeline(session, pipeline_run.id, container))
		
		return pipeline_run
	
	async def _execute_pipeline(
		self,
		session: AsyncSession,
		run_id: int,
		container: Container,
	) -> None:
		"""Execute pipeline stages."""
		async with session_factory() as new_session:
			stmt = select(PipelineRun).where(PipelineRun.id == run_id)
			result = await new_session.execute(stmt)
			run = result.scalar_one_or_none()
			
			if not run:
				logger.error("Pipeline run {} not found", run_id)
				return
			
			run.status = "running"
			await new_session.commit()
			
			# Get GitHub token (container token has priority over project token)
			github_token = container.github_token
			if not github_token and container.project:
				github_token = container.project.github_token
			
			# Stage 1: Clone
			clone_stage = await self._get_stage(new_session, run_id, "clone")
			if clone_stage:
				success = await self._stage_clone(new_session, clone_stage, container, github_token)
				if not success:
					run.status = "failed"
					run.completed_at = datetime.utcnow()
					await new_session.commit()
					return
			
			# Stage 2: Build
			build_stage = await self._get_stage(new_session, run_id, "build")
			if build_stage:
				success = await self._stage_build(new_session, build_stage, container)
				if not success:
					run.status = "failed"
					run.completed_at = datetime.utcnow()
					await new_session.commit()
					return
			
			# Stage 3: Deploy
			deploy_stage = await self._get_stage(new_session, run_id, "deploy")
			if deploy_stage:
				success = await self._stage_deploy(new_session, deploy_stage, container)
				if not success:
					run.status = "failed"
					run.completed_at = datetime.utcnow()
					await new_session.commit()
					return
			
			# All stages completed successfully
			run.status = "success"
			run.completed_at = datetime.utcnow()
			await new_session.commit()
			logger.info("Pipeline run {} completed successfully", run_id)
	
	async def _get_stage(self, session: AsyncSession, run_id: int, name: str) -> PipelineStage | None:
		"""Get pipeline stage by name."""
		stmt = select(PipelineStage).where(
			PipelineStage.run_id == run_id,
			PipelineStage.name == name,
		)
		result = await session.execute(stmt)
		return result.scalar_one_or_none()
	
	async def _stage_clone(
		self,
		session: AsyncSession,
		stage: PipelineStage,
		container: Container,
		github_token: str | None,
	) -> bool:
		"""Execute clone stage."""
		stage.status = "running"
		stage.started_at = datetime.utcnow()
		await session.commit()
		
		try:
			repo_path = os.path.join(REPO_DIR, f"{container.id}_{container.github_repo.replace('/', '_')}")
			
			# Build git URL with token if needed
			if github_token:
				git_url = f"https://{github_token}@github.com/{container.github_repo}.git"
			else:
				git_url = f"https://github.com/{container.github_repo}.git"
			
			# Clone or update repository
			if os.path.exists(repo_path):
				# Update existing repo
				cmd = ["git", "-C", repo_path, "fetch", "origin"]
				result = await asyncio.create_subprocess_exec(
					*cmd,
					stdout=asyncio.subprocess.PIPE,
					stderr=asyncio.subprocess.PIPE,
				)
				stdout, stderr = await result.communicate()
				
				if result.returncode != 0:
					error_msg = stderr.decode() if stderr else "Git fetch failed"
					stage.status = "failed"
					stage.error_message = error_msg
					stage.log_output = f"STDOUT:\n{stdout.decode() if stdout else ''}\nSTDERR:\n{error_msg}"
					stage.completed_at = datetime.utcnow()
					await session.commit()
					return False
				
				# Checkout branch
				cmd = ["git", "-C", repo_path, "checkout", container.github_branch]
				result = await asyncio.create_subprocess_exec(
					*cmd,
					stdout=asyncio.subprocess.PIPE,
					stderr=asyncio.subprocess.PIPE,
				)
				stdout, stderr = await result.communicate()
				
				if result.returncode != 0:
					error_msg = stderr.decode() if stderr else "Git checkout failed"
					stage.status = "failed"
					stage.error_message = error_msg
					stage.log_output = f"STDOUT:\n{stdout.decode() if stdout else ''}\nSTDERR:\n{error_msg}"
					stage.completed_at = datetime.utcnow()
					await session.commit()
					return False
				
				cmd = ["git", "-C", repo_path, "pull", "origin", container.github_branch]
			else:
				# Clone new repo
				os.makedirs(repo_path, exist_ok=True)
				cmd = ["git", "clone", "-b", container.github_branch, git_url, repo_path]
			
			result = await asyncio.create_subprocess_exec(
				*cmd,
				stdout=asyncio.subprocess.PIPE,
				stderr=asyncio.subprocess.PIPE,
			)
			stdout, stderr = await result.communicate()
			
			if result.returncode != 0:
				error_msg = stderr.decode() if stderr else "Git clone/pull failed"
				stage.status = "failed"
				stage.error_message = error_msg
				stage.log_output = f"STDOUT:\n{stdout.decode() if stdout else ''}\nSTDERR:\n{error_msg}"
				stage.completed_at = datetime.utcnow()
				await session.commit()
				return False
			
			stage.status = "success"
			stage.log_output = stdout.decode() if stdout else "Repository cloned/updated successfully"
			stage.completed_at = datetime.utcnow()
			await session.commit()
			return True
			
		except Exception as exc:
			logger.exception("Clone stage failed")
			stage.status = "failed"
			stage.error_message = str(exc)
			stage.completed_at = datetime.utcnow()
			await session.commit()
			return False
	
	async def _stage_build(
		self,
		session: AsyncSession,
		stage: PipelineStage,
		container: Container,
	) -> bool:
		"""Execute build stage (Docker build)."""
		stage.status = "running"
		stage.started_at = datetime.utcnow()
		await session.commit()
		
		try:
			repo_path = os.path.join(REPO_DIR, f"{container.id}_{container.github_repo.replace('/', '_')}")
			
			if not os.path.exists(repo_path):
				stage.status = "failed"
				stage.error_message = "Repository path not found"
				stage.completed_at = datetime.utcnow()
				await session.commit()
				return False
			
			# Build Docker image
			cmd = ["docker", "build", "-t", container.docker_image, repo_path]
			result = await asyncio.create_subprocess_exec(
				*cmd,
				stdout=asyncio.subprocess.PIPE,
				stderr=asyncio.subprocess.PIPE,
			)
			stdout, stderr = await result.communicate()
			
			if result.returncode != 0:
				error_msg = stderr.decode() if stderr else "Docker build failed"
				stage.status = "failed"
				stage.error_message = error_msg
				stage.log_output = f"STDOUT:\n{stdout.decode() if stdout else ''}\nSTDERR:\n{error_msg}"
				stage.completed_at = datetime.utcnow()
				await session.commit()
				return False
			
			stage.status = "success"
			stage.log_output = stdout.decode() if stdout else "Docker image built successfully"
			stage.completed_at = datetime.utcnow()
			await session.commit()
			return True
			
		except Exception as exc:
			logger.exception("Build stage failed")
			stage.status = "failed"
			stage.error_message = str(exc)
			stage.completed_at = datetime.utcnow()
			await session.commit()
			return False
	
	async def _stage_deploy(
		self,
		session: AsyncSession,
		stage: PipelineStage,
		container: Container,
	) -> bool:
		"""Execute deploy stage (Portainer webhook)."""
		stage.status = "running"
		stage.started_at = datetime.utcnow()
		await session.commit()
		
		try:
			# Call Portainer webhook with ?pullimage=false
			webhook_url = container.portainer_webhook_url
			if "?" in webhook_url:
				webhook_url += "&pullimage=false"
			else:
				webhook_url += "?pullimage=false"
			
			async with httpx.AsyncClient(timeout=60) as client:
				resp = await client.post(webhook_url)
				
				if resp.status_code not in (200, 201, 202, 204):
					error_msg = f"Portainer webhook failed: {resp.status_code} - {resp.text}"
					stage.status = "failed"
					stage.error_message = error_msg
					stage.log_output = f"Response: {resp.text}"
					stage.completed_at = datetime.utcnow()
					await session.commit()
					return False
			
			stage.status = "success"
			stage.log_output = f"Portainer webhook called successfully: {webhook_url}"
			stage.completed_at = datetime.utcnow()
			await session.commit()
			return True
			
		except Exception as exc:
			logger.exception("Deploy stage failed")
			stage.status = "failed"
			stage.error_message = str(exc)
			stage.completed_at = datetime.utcnow()
			await session.commit()
			return False


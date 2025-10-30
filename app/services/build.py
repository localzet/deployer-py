"""Build processing service."""
import os
from datetime import datetime
from typing import Any
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from loguru import logger
import aiofiles

from app.db.models import Project, PortainerBinding, BuildLog, NotificationConfig
from app.db.session import session_factory
from app.services.portainer import PortainerClient, PortainerError
from app.services.telegram import get_telegram_service

LOG_DIR = os.path.join(os.getcwd(), "logs", "builds")


class BuildService:
	"""Service for processing builds and deployments."""
	
	def __init__(self) -> None:
		self.portainer = PortainerClient()
		self.telegram = get_telegram_service()
		os.makedirs(LOG_DIR, exist_ok=True)
	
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


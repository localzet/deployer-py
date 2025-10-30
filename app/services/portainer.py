from typing import Any
import httpx
from loguru import logger

from app.core.config import settings


class PortainerError(Exception):
	"""Portainer API error."""
	pass


class PortainerClient:
	def __init__(self, base_url: str | None = None, api_key: str | None = None, endpoint_id: int | None = None) -> None:
		self.base_url = (base_url or settings.portainer_url).rstrip("/")
		self.api_key = api_key or settings.portainer_api_key
		self.endpoint_id = endpoint_id or settings.portainer_endpoint_id
		self._headers = {"X-API-Key": self.api_key} if self.api_key else {}

	def _get_headers(self) -> dict[str, str]:
		"""Get HTTP headers for API requests."""
		return self._headers

	async def ping(self) -> bool:
		"""Check Portainer API connectivity."""
		if not self.base_url or not self.api_key:
			return False
		try:
			async with httpx.AsyncClient(base_url=self.base_url, headers=self._get_headers(), timeout=10) as client:
				resp = await client.get("/status")
				return resp.status_code == 200
		except Exception as exc:
			logger.error("Portainer ping failed: {}", exc)
			return False

	async def get_stack(self, stack_id: int, endpoint_id: int | None = None) -> dict[str, Any] | None:
		"""Get stack information."""
		if not self.base_url or not self.api_key:
			raise PortainerError("Portainer not configured")
		
		endpoint = endpoint_id or self.endpoint_id
		try:
			async with httpx.AsyncClient(base_url=self.base_url, headers=self._get_headers(), timeout=30) as client:
				resp = await client.get(f"/endpoints/{endpoint}/stacks/{stack_id}")
				if resp.status_code == 200:
					return resp.json()
				elif resp.status_code == 404:
					return None
				else:
					raise PortainerError(f"Failed to get stack: {resp.status_code} - {resp.text}")
		except httpx.RequestError as exc:
			logger.error("Portainer request error: {}", exc)
			raise PortainerError(f"Request failed: {exc}")

	async def redeploy_stack(
		self,
		stack_id: int,
		endpoint_id: int | None = None,
		pull_image: bool = True,
	) -> bool:
		"""
		Redeploy a Portainer stack.
		
		Args:
			stack_id: Stack ID to redeploy
			endpoint_id: Optional endpoint ID (uses default if not provided)
			pull_image: Whether to pull latest image before redeploy
		
		Returns:
			True if redeploy was successful
		"""
		if not self.base_url or not self.api_key:
			raise PortainerError("Portainer not configured")
		
		endpoint = endpoint_id or self.endpoint_id
		
		# First, get stack details to retrieve current configuration
		stack = await self.get_stack(stack_id, endpoint)
		if not stack:
			raise PortainerError(f"Stack {stack_id} not found")
		
		# Prepare redeploy payload
		payload = {
			"pullImage": pull_image,
		}
		
		try:
			async with httpx.AsyncClient(base_url=self.base_url, headers=self._get_headers(), timeout=60) as client:
				# Portainer uses PUT to redeploy stack
				resp = await client.put(
					f"/endpoints/{endpoint}/stacks/{stack_id}/redeploy",
					json=payload,
				)
				
				if resp.status_code in (200, 204):
					logger.info("Successfully redeployed stack {} on endpoint {}", stack_id, endpoint)
					return True
				else:
					error_msg = f"Failed to redeploy stack: {resp.status_code} - {resp.text}"
					logger.error(error_msg)
					raise PortainerError(error_msg)
		except httpx.RequestError as exc:
			logger.error("Portainer redeploy request error: {}", exc)
			raise PortainerError(f"Redeploy request failed: {exc}")

	async def get_stacks(self, endpoint_id: int | None = None) -> list[dict[str, Any]]:
		"""Get all stacks for an endpoint."""
		if not self.base_url or not self.api_key:
			raise PortainerError("Portainer not configured")
		
		endpoint = endpoint_id or self.endpoint_id
		try:
			async with httpx.AsyncClient(base_url=self.base_url, headers=self._get_headers(), timeout=30) as client:
				resp = await client.get(f"/endpoints/{endpoint}/stacks")
				if resp.status_code == 200:
					return resp.json()
				else:
					raise PortainerError(f"Failed to get stacks: {resp.status_code} - {resp.text}")
		except httpx.RequestError as exc:
			logger.error("Portainer request error: {}", exc)
			raise PortainerError(f"Request failed: {exc}")

	async def update_stack_environment(
		self,
		stack_id: int,
		env_vars: list[dict[str, str]],
		endpoint_id: int | None = None,
	) -> bool:
		"""
		Update stack environment variables and redeploy.
		
		Args:
			stack_id: Stack ID
			env_vars: List of {"name": "...", "value": "..."} dicts
			endpoint_id: Optional endpoint ID
		
		Returns:
			True if successful
		"""
		if not self.base_url or not self.api_key:
			raise PortainerError("Portainer not configured")
		
		endpoint = endpoint_id or self.endpoint_id
		
		# Get current stack
		stack = await self.get_stack(stack_id, endpoint)
		if not stack:
			raise PortainerError(f"Stack {stack_id} not found")
		
		# Update stack with new env vars
		update_payload = {
			"StackFileContent": stack.get("StackFileContent", ""),
			"Env": env_vars,
			"Prune": True,
		}
		
		try:
			async with httpx.AsyncClient(base_url=self.base_url, headers=self._get_headers(), timeout=60) as client:
				resp = await client.put(
					f"/endpoints/{endpoint}/stacks/{stack_id}",
					json=update_payload,
				)
				
				if resp.status_code in (200, 204):
					logger.info("Successfully updated stack {} environment", stack_id)
					return True
				else:
					error_msg = f"Failed to update stack: {resp.status_code} - {resp.text}"
					logger.error(error_msg)
					raise PortainerError(error_msg)
		except httpx.RequestError as exc:
			logger.error("Portainer update request error: {}", exc)
			raise PortainerError(f"Update request failed: {exc}")

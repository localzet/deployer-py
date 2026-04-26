from datetime import datetime, timedelta
from typing import Any
from jose import jwt
from passlib.context import CryptContext
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.db.session import session_factory
from app.core.deps import get_db
from app.db.models import User

# Use PBKDF2-SHA256 to avoid environment-specific bcrypt backend issues
pwd_context = CryptContext(schemes=["pbkdf2_sha256"], deprecated="auto")
security = HTTPBearer()


def verify_password(plain_password: str, hashed_password: str) -> bool:
	"""Verify a password against a hash."""
	return pwd_context.verify(plain_password, hashed_password)


def get_password_hash(password: str) -> str:
	"""Hash a password."""
	return pwd_context.hash(password)


def create_access_token(data: dict[str, Any], expires_delta: timedelta | None = None) -> str:
	"""Create JWT access token."""
	to_encode = data.copy()
	# Ensure JWT subject is a string per RFC 7519
	if "sub" in to_encode and not isinstance(to_encode["sub"], str):
		to_encode["sub"] = str(to_encode["sub"])
	if expires_delta:
		expire = datetime.utcnow() + expires_delta
	else:
		expire = datetime.utcnow() + timedelta(minutes=settings.jwt_expire_minutes)
	to_encode.update({"exp": expire})
	encoded_jwt = jwt.encode(to_encode, settings.jwt_secret, algorithm="HS256")
	return encoded_jwt


async def get_current_user(
	credentials: HTTPAuthorizationCredentials = Depends(security),
	session: AsyncSession = Depends(get_db),
) -> User:
	"""Get current user from JWT token."""
	credentials_exception = HTTPException(
		status_code=status.HTTP_401_UNAUTHORIZED,
		detail="Could not validate credentials",
		headers={"WWW-Authenticate": "Bearer"},
	)
	try:
		token = credentials.credentials
		payload = jwt.decode(token, settings.jwt_secret, algorithms=["HS256"])
		sub_value = payload.get("sub")
		if isinstance(sub_value, str) and sub_value.isdigit():
			user_id = int(sub_value)
		else:
			user_id = sub_value
		if user_id is None:
			raise credentials_exception
	except Exception:
		raise credentials_exception
	
	user = await session.get(User, user_id)
	if user is None or not user.is_active:
		raise credentials_exception
	return user


async def get_current_active_superuser(
	current_user: User = Depends(get_current_user),
) -> User:
	"""Require superuser role."""
	if not current_user.is_superuser:
		raise HTTPException(
			status_code=status.HTTP_403_FORBIDDEN,
			detail="Not enough permissions",
		)
	return current_user


def check_team_access(user: User, project_teams: list) -> bool:
	"""Check if user has access to project via teams."""
	if user.is_superuser:
		return True
	user_team_ids = {team.id for team in user.teams}
	project_team_ids = {team.id for team in project_teams}
	return bool(user_team_ids & project_team_ids)


def check_project_access(user: User, project) -> bool:
	"""Check if user has access to project via teams or direct assignment."""
	if user.is_superuser:
		return True
	# Check direct user assignment
	if project.users and user in project.users:
		return True
	# Check team assignment
	if project.teams:
		return check_team_access(user, project.teams)
	return False


def check_container_access(user: User, container) -> bool:
	"""Check if user has access to container via teams, direct assignment, or project."""
	if user.is_superuser:
		return True
	# Check direct user assignment
	if container.users and user in container.users:
		return True
	# Check team assignment
	if container.teams:
		user_team_ids = {team.id for team in user.teams}
		container_team_ids = {team.id for team in container.teams}
		if user_team_ids & container_team_ids:
			return True
	# Check via project
	if container.project:
		return check_project_access(user, container.project)
	return False

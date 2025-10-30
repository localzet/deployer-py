"""User management routes."""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.core.deps import get_db
from app.core.security import get_current_active_superuser, get_password_hash
from app.db.models import User
from app.api.schemas import UserCreate, UserUpdate, UserResponse

router = APIRouter()


@router.get("/", response_model=list[UserResponse])
async def list_users(
	db: AsyncSession = Depends(get_db),
	current_user: User = Depends(get_current_active_superuser),
) -> list[User]:
	"""List all users (superuser only)."""
	stmt = select(User)
	result = await db.execute(stmt)
	return list(result.scalars().all())


@router.post("/", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def create_user(
	user_data: UserCreate,
	db: AsyncSession = Depends(get_db),
	current_user: User = Depends(get_current_active_superuser),
) -> User:
	"""Create new user (superuser only)."""
	# Check if username or email exists
	stmt = select(User).where(
		(User.username == user_data.username) | (User.email == user_data.email)
	)
	result = await db.execute(stmt)
	existing = result.scalar_one_or_none()
	
	if existing:
		raise HTTPException(
			status_code=400,
			detail="Username or email already exists",
		)
	
	user = User(
		username=user_data.username,
		email=user_data.email,
		hashed_password=get_password_hash(user_data.password),
	)
	db.add(user)
	await db.commit()
	await db.refresh(user)
	return user


@router.put("/{user_id}", response_model=UserResponse)
async def update_user(
	user_id: int,
	user_data: UserUpdate,
	db: AsyncSession = Depends(get_db),
	current_user: User = Depends(get_current_active_superuser),
) -> User:
	"""Update user (superuser only)."""
	stmt = select(User).where(User.id == user_id)
	result = await db.execute(stmt)
	user = result.scalar_one_or_none()
	
	if not user:
		raise HTTPException(status_code=404, detail="User not found")
	
    update_data = user_data.model_dump(exclude_unset=True)
    # handle password change
    new_password = update_data.pop("password", None)
    for field, value in update_data.items():
        setattr(user, field, value)
    if new_password:
        user.hashed_password = get_password_hash(new_password)
	
	await db.commit()
	await db.refresh(user)
	return user


@router.delete("/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_user(
	user_id: int,
	db: AsyncSession = Depends(get_db),
	current_user: User = Depends(get_current_active_superuser),
) -> None:
	"""Delete user (superuser only)."""
	if user_id == current_user.id:
		raise HTTPException(status_code=400, detail="Cannot delete yourself")
	
	stmt = select(User).where(User.id == user_id)
	result = await db.execute(stmt)
	user = result.scalar_one_or_none()
	
	if not user:
		raise HTTPException(status_code=404, detail="User not found")
	
	await db.delete(user)
	await db.commit()


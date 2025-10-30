"""Authentication routes."""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from app.core.deps import get_db
from app.core.security import verify_password, create_access_token, get_current_user, get_password_hash
from app.db.models import User
from app.api.schemas import LoginRequest, Token, UserResponse, UserCreate

router = APIRouter()


@router.post("/login", response_model=Token)
async def login(
	login_data: LoginRequest,
	db: AsyncSession = Depends(get_db),
) -> dict[str, str]:
	"""Authenticate user and return JWT token."""
	# if no users exist yet, require bootstrap
	users_count = (await db.execute(select(func.count()).select_from(User))).scalar_one()
	if users_count == 0:
		raise HTTPException(
			status_code=status.HTTP_409_CONFLICT,
			detail="No users exist. Bootstrap required.",
		)
	stmt = select(User).where(User.username == login_data.username)
	result = await db.execute(stmt)
	user = result.scalar_one_or_none()
	
	if not user or not verify_password(login_data.password, user.hashed_password):
		raise HTTPException(
			status_code=status.HTTP_401_UNAUTHORIZED,
			detail="Incorrect username or password",
		)
	
	if not user.is_active:
		raise HTTPException(
			status_code=status.HTTP_403_FORBIDDEN,
			detail="User account is disabled",
		)
	
	access_token = create_access_token(data={"sub": user.id})
	return {"access_token": access_token, "token_type": "bearer"}


@router.get("/me", response_model=UserResponse)
async def get_current_user_info(
	current_user: User = Depends(get_current_user),
) -> User:
	"""Get current authenticated user information."""
	return current_user


@router.get("/status")
async def auth_status(db: AsyncSession = Depends(get_db)):
    """Return auth bootstrap status."""
    users_count = (await db.execute(select(func.count()).select_from(User))).scalar_one()
    return {"needs_bootstrap": users_count == 0}


@router.post("/bootstrap", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def bootstrap_first_user(
    data: UserCreate,
    db: AsyncSession = Depends(get_db),
) -> User:
    """Create the first superuser if no users exist.
    Public endpoint, but allowed only once (when users table is empty).
    """
    users_count = (await db.execute(select(func.count()).select_from(User))).scalar_one()
    if users_count > 0:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Bootstrap already completed")

    user = User(
        username=data.username,
        email=data.email,
        hashed_password=get_password_hash(data.password),
        is_active=True,
        is_superuser=True,
    )
    db.add(user)
    await db.commit()
    await db.refresh(user)
    return user


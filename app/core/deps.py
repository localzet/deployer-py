"""Dependencies for FastAPI routes."""
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import session_factory


async def get_db() -> AsyncSession:
	"""Database session dependency."""
	async with session_factory() as session:
		try:
			yield session
		finally:
			await session.close()


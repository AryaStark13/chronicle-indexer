from typing import AsyncGenerator
from sqlalchemy.orm import DeclarativeBase
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from src.settings.settings import get_settings

settings = get_settings()

engine = create_async_engine(settings.db_settings.database_url, echo=False)

AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=False
)

async def get_db_session() -> AsyncGenerator[AsyncSession, None]:
    """Dependency that yields a database session and commits/closes it automatically."""
    async with AsyncSessionLocal() as session:
        yield session

class Base(DeclarativeBase):
    pass

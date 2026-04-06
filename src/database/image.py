import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import String, ForeignKey, DateTime, func
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import JSONB
from pgvector.sqlalchemy import Vector

from src.database.core import Base

class Image(Base):
    __tablename__ = "images"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, server_default=func.gen_random_uuid())
    file_path: Mapped[str] = mapped_column(String(1024), unique=True, nullable=False)
    image_metadata: Mapped[dict[str, Any] | None] = mapped_column(JSONB, nullable=True)
    clip_embedding: Mapped[Any | None] = mapped_column(Vector(), nullable=True)
    width: Mapped[int | None] = mapped_column(nullable=True)
    height: Mapped[int | None] = mapped_column(nullable=True)
    aspect_ratio: Mapped[float | None] = mapped_column(nullable=True)
    timestamp: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.current_timestamp())

    faces: Mapped[list["Face"]] = relationship(back_populates="image", cascade="all, delete-orphan")

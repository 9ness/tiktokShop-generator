"""SQLAlchemy ORM models."""

import json
from datetime import datetime
from typing import Any

from sqlalchemy import (
    JSON,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    func,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


class Account(Base):
    """TikTok accounts managed by the user."""

    __tablename__ = "accounts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False, unique=True)
    niche: Mapped[str | None] = mapped_column(String(100))
    language: Mapped[str] = mapped_column(String(10), default="es")
    drive_folder_id: Mapped[str | None] = mapped_column(String(200))
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    products: Mapped[list["Product"]] = relationship(back_populates="account")


class Product(Base):
    """Products associated with an account."""

    __tablename__ = "products"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    account_id: Mapped[int] = mapped_column(ForeignKey("accounts.id"), nullable=False)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    # Stored as JSON list of file paths/URLs
    photo_paths: Mapped[list[str]] = mapped_column(JSON, default=list)
    # Stored as JSON list of audience strings
    target_audiences: Mapped[list[str]] = mapped_column(JSON, default=list)
    notes: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    account: Mapped["Account"] = relationship(back_populates="products")
    generations: Mapped[list["Generation"]] = relationship(back_populates="product")


class Voice(Base):
    """Cloned voices stored in Minimax."""

    __tablename__ = "voices"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    minimax_voice_id: Mapped[str] = mapped_column(String(200), nullable=False, unique=True)
    language: Mapped[str] = mapped_column(String(10), default="es")
    tags: Mapped[list[str]] = mapped_column(JSON, default=list)
    sample_path: Mapped[str | None] = mapped_column(String(500))
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    generations: Mapped[list["Generation"]] = relationship(back_populates="voice")


class Hook(Base):
    """Reusable hook templates library."""

    __tablename__ = "hooks"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    category: Mapped[str] = mapped_column(String(50), nullable=False)
    template: Mapped[str] = mapped_column(Text, nullable=False)
    language: Mapped[str] = mapped_column(String(10), default="es")
    used_count: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    generations: Mapped[list["Generation"]] = relationship(back_populates="hook")


class Generation(Base):
    """Full history of every video generation attempt."""

    __tablename__ = "generations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    product_id: Mapped[int | None] = mapped_column(ForeignKey("products.id"))
    voice_id: Mapped[int | None] = mapped_column(ForeignKey("voices.id"))
    hook_id: Mapped[int | None] = mapped_column(ForeignKey("hooks.id"))

    tier: Mapped[str] = mapped_column(String(20), nullable=False)
    resolution: Mapped[str] = mapped_column(String(10), default="1080p")
    language: Mapped[str] = mapped_column(String(10), default="es")
    duration_seconds: Mapped[int] = mapped_column(Integer, default=15)
    num_clips: Mapped[int] = mapped_column(Integer, default=3)

    # Full JSON blob from Gemini script step
    prompt_data: Mapped[dict[str, Any] | None] = mapped_column(JSON)
    voiceover_text: Mapped[str | None] = mapped_column(Text)

    cost_estimated: Mapped[float | None] = mapped_column(Float)
    cost_actual: Mapped[float | None] = mapped_column(Float)

    local_path: Mapped[str | None] = mapped_column(String(500))
    drive_url: Mapped[str | None] = mapped_column(String(500))

    status: Mapped[str] = mapped_column(String(20), default="pending")
    # pending | generating | done | failed
    error_msg: Mapped[str | None] = mapped_column(Text)

    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    completed_at: Mapped[datetime | None] = mapped_column(DateTime)

    product: Mapped["Product | None"] = relationship(back_populates="generations")
    voice: Mapped["Voice | None"] = relationship(back_populates="generations")
    hook: Mapped["Hook | None"] = relationship(back_populates="generations")

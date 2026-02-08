"""User model - core identity information."""

from sqlalchemy import (
    BigInteger,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import BaseModel


class User(BaseModel):
    """User model - stores core identity information."""
    __tablename__ = "user"
    __table_args__ = (
        UniqueConstraint("tg_id", "bot_id", name="uq_user_tg_id_bot_id"),
    )

    # Telegram ID
    tg_id: Mapped[int] = mapped_column( BigInteger, nullable=False, index=True, comment="Telegram用户ID")
    # Telegram user name
    username: Mapped[str | None] = mapped_column( String(64), nullable=True, index=True, comment="Telegram用户名")
    # 语言
    language: Mapped[str] = mapped_column( String(10), nullable=False, default="en", comment="语言代码(ISO 639-1)")
"""SQLAlchemy Base model with snowflake ID support."""

from datetime import datetime

from sqlalchemy import BigInteger, DateTime, func, String
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

from app.utils.snowflake import generate_id

class Base(DeclarativeBase):
    """Base class for all SQLAlchemy models."""
    pass


class BaseModel(Base):
    """Base model with snowflake ID, timestamps"""
    __abstract__ = True

    # 主键（雪花算法生成）
    id: Mapped[int] = mapped_column( BigInteger, primary_key=True, default=generate_id, comment="主键(雪花算法)")
    # 所属Bot（多Bot支持）
    bot_id: Mapped[str] = mapped_column( String(32), nullable=False, index=True, comment="所属Bot标识")

    # 时间戳
    create_time: Mapped[datetime] = mapped_column( DateTime, nullable=False, server_default=func.now(), comment="创建时间")
    update_time: Mapped[datetime] = mapped_column( DateTime, nullable=False, server_default=func.now(), onupdate=func.now(), comment="更新时间",)
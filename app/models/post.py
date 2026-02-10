"""Post model — general user-generated content.

Abstract enough to represent ads, announcements, articles, etc.
The ``post_type`` field gives each plugin its own namespace.
"""

from sqlalchemy import BigInteger, ForeignKey, Index, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import BaseModel


class Post(BaseModel):
    __tablename__ = "post"
    __table_args__ = (
        Index("ix_post_user_bot", "user_id", "bot_id"),
    )

    user_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("user.id"), nullable=False,
        comment="作者用户ID",
    )
    post_type: Mapped[str] = mapped_column(
        String(32), nullable=False, comment="内容类型: ad/announcement/article/...",
    )
    title: Mapped[str] = mapped_column(
        String(128), nullable=False, comment="标题",
    )
    content: Mapped[str | None] = mapped_column(
        Text, nullable=True, comment="正文内容",
    )
    status: Mapped[str] = mapped_column(
        String(16), nullable=False, default="draft",
        comment="状态: draft/active/archived",
    )
    metadata_: Mapped[dict | None] = mapped_column(
        "metadata", JSON, nullable=True, comment="扩展数据",
    )

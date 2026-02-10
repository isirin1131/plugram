"""Relation model — general user-to-user relationship.

Abstract enough to represent referrals, follows, blocks, etc.
The ``relation_type`` field gives each plugin its own namespace.
"""

from sqlalchemy import BigInteger, ForeignKey, JSON, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import BaseModel


class Relation(BaseModel):
    __tablename__ = "relation"
    __table_args__ = (
        UniqueConstraint(
            "from_user_id", "to_user_id", "relation_type", "bot_id",
            name="uq_relation_pair_type_bot",
        ),
    )

    from_user_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("user.id"), nullable=False, index=True,
        comment="发起方用户ID",
    )
    to_user_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("user.id"), nullable=False, index=True,
        comment="目标方用户ID",
    )
    relation_type: Mapped[str] = mapped_column(
        String(32), nullable=False, comment="关系类型: referral/follow/block/...",
    )
    metadata_: Mapped[dict | None] = mapped_column(
        "metadata", JSON, nullable=True, comment="扩展数据",
    )

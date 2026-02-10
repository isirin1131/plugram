"""RelationService — user-to-user relationship operations."""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.relation import Relation


class RelationService:
    """CRUD for the abstract Relation model.

    ReferralPlugin uses ``relation_type="referral"``; future plugins
    can reuse this for follows, blocks, etc.
    """

    async def create_relation(
        self,
        session: AsyncSession,
        bot_id: str,
        from_user_id: int,
        to_user_id: int,
        relation_type: str,
        metadata: dict | None = None,
    ) -> Relation:
        relation = Relation(
            bot_id=bot_id,
            from_user_id=from_user_id,
            to_user_id=to_user_id,
            relation_type=relation_type,
            metadata_=metadata,
        )
        session.add(relation)
        await session.flush()
        return relation

    async def get_relations(
        self,
        session: AsyncSession,
        bot_id: str,
        user_id: int,
        relation_type: str,
    ) -> list[Relation]:
        result = await session.execute(
            select(Relation).where(
                Relation.bot_id == bot_id,
                Relation.from_user_id == user_id,
                Relation.relation_type == relation_type,
            )
        )
        return list(result.scalars().all())


relation_service = RelationService()

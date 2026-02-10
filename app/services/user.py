"""UserService — shared user operations for plugins."""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User


class UserService:
    """Reusable user lookup / creation logic.

    Both StartPlugin and ReferralPlugin consume this service,
    demonstrating cross-plugin service sharing.
    """

    async def get_or_create(
        self,
        session: AsyncSession,
        bot_id: str,
        tg_id: int,
        username: str | None = None,
    ) -> tuple[User, bool]:
        """Return ``(user, created)``; updates username if changed."""
        result = await session.execute(
            select(User).where(User.tg_id == tg_id, User.bot_id == bot_id)
        )
        user = result.scalar_one_or_none()

        if user is None:
            user = User(tg_id=tg_id, username=username, bot_id=bot_id)
            session.add(user)
            await session.flush()
            return user, True

        if user.username != username:
            user.username = username
        return user, False

    async def get_by_tg_id(
        self,
        session: AsyncSession,
        bot_id: str,
        tg_id: int,
    ) -> User | None:
        result = await session.execute(
            select(User).where(User.tg_id == tg_id, User.bot_id == bot_id)
        )
        return result.scalar_one_or_none()


user_service = UserService()

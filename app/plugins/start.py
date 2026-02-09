"""Start plugin — handles /start command, creates/greets users."""

import logging

from aiogram.filters import CommandStart
from aiogram.types import Message
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.event_bus import EventBus
from app.models.user import User
from app.plugins.base import Plugin

logger = logging.getLogger(__name__)


class StartPlugin(Plugin):
    name = 'start'

    def register_handlers(self) -> None:
        self.router.message.register(self.cmd_start, CommandStart())

    async def cmd_start( self, message: Message, session: AsyncSession, bot_id: str, event_bus: EventBus,) -> None:
        """Handle /start — create user if new, otherwise welcome back."""
        tg_id = message.from_user.id
        username = message.from_user.username

        result = await session.execute(
            select(User).where(User.tg_id == tg_id, User.bot_id == bot_id)
        )
        user = result.scalar_one_or_none()

        if user is None:
            user = User( tg_id=tg_id, username=username, language=message.from_user.language_code or 'en', bot_id=bot_id,)
            session.add(user)
            await session.flush()
            logger.debug('[%s] New user: tg_id=%d', bot_id, tg_id)

            await event_bus.emit( 'user_created', session=session, bot_id=bot_id, user=user,)
            await message.answer('Welcome!')
        else:
            # Update username if changed
            if user.username != username:
                user.username = username
            await message.answer('Welcome back!')


plugin_class = StartPlugin

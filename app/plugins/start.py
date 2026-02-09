"""Start plugin — handles /start command, creates/greets users.

Deep linking: ``/start <payload>`` passes *payload* through the
``user_created`` event so downstream plugins (e.g. referral) can act on it.

Generating a deep link from any handler::

    from aiogram.utils.deep_linking import create_start_link
    link = await create_start_link(message.bot, "ref_123", encode=True)
"""

import logging

from aiogram.filters import CommandObject, CommandStart
from aiogram.types import Message
from aiogram.utils.i18n import gettext as _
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

    async def cmd_start( self, message: Message, command: CommandObject, session: AsyncSession, bot_id: str, event_bus: EventBus,) -> None:
        """Handle /start — create user if new, otherwise welcome back."""
        tg_id = message.from_user.id
        username = message.from_user.username
        payload = command.args  # deep link payload, None if absent

        result = await session.execute( select(User).where(User.tg_id == tg_id, User.bot_id == bot_id))
        user = result.scalar_one_or_none()

        if user is None:
            user = User(tg_id=tg_id, username=username, bot_id=bot_id)
            session.add(user)
            await session.flush()
            logger.debug('[%s] New user: tg_id=%d payload=%s', bot_id, tg_id, payload)

            await event_bus.emit( 'user_created', session=session, bot_id=bot_id, user=user, payload=payload,)
            await message.answer(_('Welcome!'))
        else:
            if user.username != username:
                user.username = username
            await message.answer(_('Welcome back!'))


plugin_class = StartPlugin

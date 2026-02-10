"""Referral plugin — EventBus + deep linking + service consumption.

Listens to the ``user_created`` event emitted by StartPlugin.
If the deep-link payload looks like ``ref_<tg_id>``, records a
referral relation between the new user and the referrer.

**Key demo:** Bot-A ``[start, referral]`` → referrals tracked.
Bot-B ``[start]`` → no crash, event simply has no listeners.
"""

import logging

from aiogram.utils.i18n import gettext as _
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.event_bus import EventBus
from app.models.user import User
from app.plugins.base import Plugin
from app.services.relation import relation_service
from app.services.user import user_service

logger = logging.getLogger(__name__)


class ReferralPlugin(Plugin):
    name = 'referral'

    def setup(self, event_bus: EventBus) -> None:
        event_bus.on('user_created', self.on_user_created)

    async def on_user_created(
        self,
        session: AsyncSession,
        bot_id: str,
        user: User,
        payload: str | None,
        **_: object,
    ) -> None:
        if not payload or not payload.startswith('ref_'):
            return

        try:
            referrer_tg_id = int(payload[4:])
        except ValueError:
            return

        referrer = await user_service.get_by_tg_id(session, bot_id, referrer_tg_id)
        if referrer is None or referrer.id == user.id:
            return

        await relation_service.create_relation(
            session, bot_id,
            from_user_id=user.id,
            to_user_id=referrer.id,
            relation_type='referral',
            metadata={'payload': payload},
        )
        logger.info(
            '[%s] Referral: user %d → referrer %d',
            bot_id, user.tg_id, referrer_tg_id,
        )


plugin_class = ReferralPlugin

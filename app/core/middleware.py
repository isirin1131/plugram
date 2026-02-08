"""Aiogram middleware for database sessions and bot context injection."""

import logging
from collections.abc import Awaitable, Callable
from typing import Any

from aiogram import BaseMiddleware
from aiogram.types import TelegramObject

from app.core.event_bus import EventBus
from app.database import async_session_factory

logger = logging.getLogger(__name__)


class DatabaseMiddleware(BaseMiddleware):
    """Injects AsyncSession into handler data.  Opens a session per update, auto-commits on success, rolls back on exception.  """

    async def __call__( self, handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]], event: TelegramObject, data: dict[str, Any],) -> Any:
        if async_session_factory is None:
            raise RuntimeError( 'Database not initialized. Call init_database() first.')
        async with async_session_factory() as session:
            data['session'] = session
            try:
                result = await handler(event, data)
                await session.commit()
                return result
            except Exception:
                await session.rollback()
                raise


class BotContextMiddleware(BaseMiddleware):
    """Injects bot_id and event_bus into handler data."""

    def __init__(self, bot_id: str, event_bus: EventBus) -> None:
        self.bot_id = bot_id
        self.event_bus = event_bus
        super().__init__()

    async def __call__( self, handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]], event: TelegramObject, data: dict[str, Any],) -> Any:
        data['bot_id'] = self.bot_id
        data['event_bus'] = self.event_bus
        return await handler(event, data)

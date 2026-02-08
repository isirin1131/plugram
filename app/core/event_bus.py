"""Per-bot async event bus for inter-plugin communication."""

import logging
from collections import defaultdict
from collections.abc import Callable, Coroutine
from typing import Any

logger = logging.getLogger(__name__)

EventHandler = Callable[..., Coroutine[Any, Any, None]]


class EventBus:
    """Per-bot async event bus for inter-plugin communication.

    Plugins register listeners via setup(), emit events from handlers.
    Listener errors are caught and logged (don't crash other plugins).
    """

    def __init__(self) -> None:
        self._listeners: dict[str, list[EventHandler]] = defaultdict(list)

    def on(self, event: str, handler: EventHandler) -> None:
        """Register async listener for an event name."""
        self._listeners[event].append(handler)
        logger.debug('EventBus: registered listener for %r', event)

    async def emit(self, event: str, **data: Any) -> None:
        """Emit event, call all listeners with **data.

        Each listener wrapped in try/except + logging.
        Listeners called sequentially for predictable order.
        """
        for handler in self._listeners.get(event, []):
            try:
                await handler(**data)
            except Exception:
                logger.exception( 'EventBus: error in listener %r for event %r', handler.__qualname__, event,)

"""Base plugin class for class-based plugin architecture."""

from __future__ import annotations

from abc import ABC

from aiogram import Router
from aiogram.fsm.scene import SceneRegistry

from app.core.event_bus import EventBus


class Plugin(ABC):
    """Base class for all plugins.

    Each instantiation creates a fresh Router, so multiple bots
    can each have their own plugin instance without conflicts.

    Subclasses override ``register_handlers()`` to wire aiogram handlers
    onto ``self.router``, and optionally override ``setup()`` for EventBus
    listeners.
    """

    name: str | None = None

    def __init__(self) -> None:
        self.router = Router(name=self.name or type(self).__name__)
        self.register_handlers()

    def register_handlers(self) -> None:
        """Override to register aiogram handlers on ``self.router``."""

    def setup(self, event_bus: EventBus) -> None:
        """Override to register EventBus listeners."""

    def register_scenes(self, registry: SceneRegistry) -> None:
        """Override to register Scene classes with the registry."""

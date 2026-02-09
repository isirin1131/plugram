"""Bot configuration, plugin loading, and multi-bot lifecycle manager."""

import asyncio
import importlib
import logging
from dataclasses import dataclass, field
from pathlib import Path

import yaml
from aiogram import Bot, Dispatcher
from aiogram.fsm.scene import SceneRegistry
from aiogram.fsm.storage.memory import SimpleEventIsolation
from aiogram.utils.i18n import SimpleI18nMiddleware

from app.core.event_bus import EventBus
from app.core.i18n import i18n
from app.core.middleware import BotContextMiddleware, DatabaseMiddleware
from app.plugins.base import Plugin

logger = logging.getLogger(__name__)


def load_plugin(name: str) -> Plugin:
    """Import a plugin module and return a fresh Plugin instance.

    The module must expose a ``plugin_class`` attribute that is a
    Plugin subclass.  Each call returns a new instance with its own Router.

    Raises ImportError if module not found or has no ``plugin_class``.
    """
    module = importlib.import_module(f'app.plugins.{name}')
    if not hasattr(module, 'plugin_class'):
        raise ImportError( f"Plugin 'app.plugins.{name}' has no 'plugin_class' attribute")
    cls = module.plugin_class
    if not (isinstance(cls, type) and issubclass(cls, Plugin)):
        raise ImportError( f"Plugin 'app.plugins.{name}'.plugin_class is not a Plugin subclass")
    return cls()


@dataclass(frozen=True)
class BotConfig:
    """Configuration for a single bot instance."""

    bot_id: str
    token: str
    plugins: list[str] = field(default_factory=list)


def load_bot_configs(path: str = 'bots.yaml') -> list[BotConfig]:
    """Parse bots.yaml and return list of BotConfig."""
    config_path = Path(path)
    if not config_path.exists():
        raise FileNotFoundError( f'{path} not found. Copy bots.yaml.example to bots.yaml ' 'and fill in your bot tokens.')
    with open(config_path) as f:
        data = yaml.safe_load(f)

    configs = []
    for bot_data in data.get('bots', []):
        configs.append(BotConfig( bot_id=bot_data['bot_id'], token=bot_data['token'], plugins=bot_data.get('plugins', []), ))
    return configs


class BotManager:
    """Multi-bot lifecycle manager.

    Sets up dispatchers, middleware, plugins, and event buses
    for each bot, then manages polling start/stop.
    """

    def __init__(self, configs: list[BotConfig]) -> None:
        self._configs = configs
        self._bots: list[Bot] = []
        self._dispatchers: list[Dispatcher] = []

    def setup(self) -> None:
        """Initialize all bots: create dispatchers, wire middleware,
        load plugins, and call plugin setup() hooks."""
        for cfg in self._configs:
            bot = Bot(token=cfg.token)
            dp = Dispatcher(events_isolation=SimpleEventIsolation())
            event_bus = EventBus()

            # outer — locale needed before filters for lazy_gettext
            dp.update.outer_middleware(SimpleI18nMiddleware(i18n=i18n))

            # inner — only run when a handler matches
            for event_type in (dp.message, dp.callback_query):
                event_type.middleware(DatabaseMiddleware())
                event_type.middleware(
                    BotContextMiddleware(cfg.bot_id, event_bus))

            # Scene infrastructure
            scene_registry = SceneRegistry(dp)

            # Load plugins — each bot gets its own fresh instance
            for plugin_name in cfg.plugins:
                plugin = load_plugin(plugin_name)
                plugin.setup(event_bus)
                plugin.register_scenes(scene_registry)
                dp.include_router(plugin.router)
                logger.debug( '[%s] Plugin %r loaded', cfg.bot_id, plugin_name)

            self._bots.append(bot)
            self._dispatchers.append(dp)
            logger.debug('[%s] Bot configured', cfg.bot_id)

    async def start_all(self) -> None:
        """Start polling for all bots concurrently."""
        if not self._bots:
            logger.warning('No bots configured')
            return
        logger.info('Starting %d bot(s)...', len(self._bots))
        await asyncio.gather(*(
            dp.start_polling(bot)
            for dp, bot in zip(self._dispatchers, self._bots)
        ))

    async def stop_all(self) -> None:
        """Stop polling and close all bot sessions."""
        for dp in self._dispatchers:
            await dp.stop_polling()
        for bot in self._bots:
            await bot.session.close()
        logger.info('All bots stopped')

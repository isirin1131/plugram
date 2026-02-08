"""Bot configuration, plugin loading, and multi-bot lifecycle manager."""

import asyncio
import importlib
import logging
from dataclasses import dataclass, field
from pathlib import Path

import yaml
from aiogram import Bot, Dispatcher, Router

from app.core.event_bus import EventBus
from app.core.middleware import BotContextMiddleware, DatabaseMiddleware

logger = logging.getLogger(__name__)


def load_plugin(name: str) -> Router:
    """Import a plugin module and return its Router.

    Raises ImportError if module not found or has no 'router' attribute.
    """
    module = importlib.import_module(f'app.plugins.{name}')
    if not hasattr(module, 'router'):
        raise ImportError(
            f"Plugin 'app.plugins.{name}' has no 'router' attribute"
        )
    router = module.router
    if not isinstance(router, Router):
        raise ImportError(
            f"Plugin 'app.plugins.{name}'.router is not a Router instance"
        )
    return router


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
            dp = Dispatcher()
            event_bus = EventBus()

            # Register middleware (order matters: DB first, then context)
            dp.update.outer_middleware(DatabaseMiddleware())
            dp.update.outer_middleware( BotContextMiddleware(cfg.bot_id, event_bus))

            # Load plugins
            for plugin_name in cfg.plugins:
                module = importlib.import_module( f'app.plugins.{plugin_name}')
                # Call setup() if plugin defines it
                if hasattr(module, 'setup'):
                    module.setup(event_bus)
                    logger.info( '[%s] Plugin %r setup() called', cfg.bot_id, plugin_name,)
                
                dp.include_router(module.router)
                logger.info( '[%s] Plugin %r loaded', cfg.bot_id, plugin_name)

            self._bots.append(bot)
            self._dispatchers.append(dp)
            logger.info('[%s] Bot configured', cfg.bot_id)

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

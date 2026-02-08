"""ads-bot-pro entry point."""

import asyncio
import logging

from app.config import settings
from app.core.loader import BotManager, load_bot_configs
from app.database import close_database, init_database


def _setup_logging() -> None:
    logging.basicConfig( level=settings.log_level, format='%(asctime)s [%(levelname)s] %(name)s: %(message)s',)


async def main() -> None:
    _setup_logging()
    logger = logging.getLogger(__name__)

    init_database()
    logger.info('Database initialized')

    configs = load_bot_configs()
    logger.info('Loaded %d bot config(s)', len(configs))

    manager = BotManager(configs)
    manager.setup()

    try:
        await manager.start_all()
    finally:
        await manager.stop_all()
        await close_database()
        logger.info('Shutdown complete')


if __name__ == '__main__':
    asyncio.run(main())

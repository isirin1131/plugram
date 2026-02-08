"""Database initialization and session management."""

from sqlalchemy import event
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from app.config import settings
from app.utils.snowflake import init_snowflake

engine: AsyncEngine | None = None
async_session_factory: async_sessionmaker[AsyncSession] | None = None


def init_database() -> None:
    """Initialize database engine, session factory and snowflake generator."""
    global engine, async_session_factory

    init_snowflake(settings.machine_id)

    db_url = settings.database.get_db_url()
    engine_kwargs: dict = {
        'echo': settings.database.echo,
    }

    # SQLite 不支持连接池配置
    if not db_url.startswith('sqlite'):
        engine_kwargs.update(
            pool_pre_ping=True,
            pool_size=settings.database.pool_size,
            max_overflow=settings.database.max_overflow,
            pool_timeout=settings.database.pool_timeout,
        )

    engine = create_async_engine(db_url, **engine_kwargs)

    # SQLite PRAGMA 优化
    if db_url.startswith('sqlite'):
        @event.listens_for(engine.sync_engine, 'connect')
        def _set_sqlite_pragma(dbapi_conn, connection_record):
            cursor = dbapi_conn.cursor()
            cursor.execute('PRAGMA journal_mode=WAL')
            cursor.execute('PRAGMA foreign_keys=ON')
            cursor.execute('PRAGMA synchronous=NORMAL')
            cursor.close()

    async_session_factory = async_sessionmaker(
        engine, class_=AsyncSession, expire_on_commit=False
    )


async def close_database() -> None:
    """Close database connections."""
    global engine
    if engine is not None:
        await engine.dispose()
        engine = None

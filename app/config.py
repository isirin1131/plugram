"""Application configuration."""

import os
from dataclasses import dataclass, field

from dotenv import load_dotenv

# 加载 .env 文件
load_dotenv()


@dataclass(frozen=True)
class DatabaseSettings:
    """Database connection settings."""

    url: str = field( default_factory=lambda: os.getenv( 'DATABASE_URL', 'sqlite+aiosqlite:///ads_bot_pro.db'))
    echo: bool = field( default_factory=lambda: os.getenv( 'DATABASE_ECHO', '').lower() == 'true')
    pool_size: int = field( default_factory=lambda: int(os.getenv('DATABASE_POOL_SIZE', '5')))
    max_overflow: int = field( default_factory=lambda: int(os.getenv('DATABASE_MAX_OVERFLOW', '10')))
    pool_timeout: int = field( default_factory=lambda: int(os.getenv('DATABASE_POOL_TIMEOUT', '30')))

    def get_db_url(self) -> str:
        """Get the database connection URL."""
        return self.url


@dataclass(frozen=True)
class Settings:
    """Application settings loaded from environment variables."""

    # 数据库
    database: DatabaseSettings = field(default_factory=DatabaseSettings)

    # 雪花算法机器ID (0-15)
    machine_id: int = field( default_factory=lambda: int(os.getenv('MACHINE_ID', '1')))

    # 日志级别
    log_level: str = field( default_factory=lambda: os.getenv('LOG_LEVEL', 'INFO'))


# 全局配置单例
settings = Settings()

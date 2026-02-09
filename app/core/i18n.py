"""I18n engine singleton — configures aiogram's I18n for the project."""

from pathlib import Path

from aiogram.utils.i18n import I18n

i18n = I18n(
    path=Path(__file__).parent.parent.parent / "locales",
    default_locale="en",
    domain="messages",
)

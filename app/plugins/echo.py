"""Echo plugin — simplest possible plugin (gateway example).

Echoes back any text message the user sends.
Demonstrates the minimum viable plugin structure.
"""

from aiogram import F
from aiogram.types import Message
from aiogram.utils.i18n import gettext as _

from app.plugins.base import Plugin


class EchoPlugin(Plugin):
    name = 'echo'

    def register_handlers(self) -> None:
        self.router.message.register(self.on_text, F.text)

    async def on_text(self, message: Message) -> None:
        await message.answer(_('You said: {text}').format(text=message.text))


plugin_class = EchoPlugin

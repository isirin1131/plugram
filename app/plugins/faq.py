"""FAQ plugin — inline keyboards + callback queries.

``/faq`` shows an inline keyboard with FAQ categories.
Tapping a category edits the message with the answer.
Demonstrates InlineKeyboardBuilder, CallbackQuery, F.data filter, and i18n.
"""

from aiogram import F
from aiogram.filters import Command
from aiogram.types import CallbackQuery, Message
from aiogram.utils.i18n import gettext as _
from aiogram.utils.keyboard import InlineKeyboardBuilder

from app.plugins.base import Plugin

FAQ_PREFIX = 'faq:'


class FaqPlugin(Plugin):
    name = 'faq'

    def register_handlers(self) -> None:
        self.router.message.register(self.cmd_faq, Command('faq'))
        self.router.callback_query.register(
            self.on_faq_callback, F.data.startswith(FAQ_PREFIX),
        )

    async def cmd_faq(self, message: Message) -> None:
        kb = InlineKeyboardBuilder()
        kb.button(text=_('What is this bot?'), callback_data=f'{FAQ_PREFIX}about')
        kb.button(text=_('How to use?'), callback_data=f'{FAQ_PREFIX}usage')
        kb.button(text=_('Contact support'), callback_data=f'{FAQ_PREFIX}support')
        kb.adjust(1)
        await message.answer(_('Choose a question:'), reply_markup=kb.as_markup())

    async def on_faq_callback(self, callback: CallbackQuery) -> None:
        topic = callback.data[len(FAQ_PREFIX):]
        answers = {
            'about': _('This bot is built with ads-bot-pro plugin framework.'),
            'usage': _('Send /start to begin, then explore available commands.'),
            'support': _('Contact @admin for support.'),
        }
        text = answers.get(topic, _('Unknown topic.'))
        await callback.message.edit_text(text)
        await callback.answer()


plugin_class = FaqPlugin

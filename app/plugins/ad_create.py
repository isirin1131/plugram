"""Ad-creation plugin — Scene-based multi-step flow.

``/create_ad`` enters a wizard: title → description → confirm.
Demonstrates Scene subclass, state transitions, inline confirm/cancel
keyboard, and PostService persistence.
"""

from aiogram import F
from aiogram.filters import Command
from aiogram.fsm.scene import Scene, SceneRegistry, on
from aiogram.types import CallbackQuery, Message
from aiogram.utils.i18n import gettext as _
from aiogram.utils.keyboard import InlineKeyboardBuilder
from sqlalchemy.ext.asyncio import AsyncSession

from app.plugins.base import Plugin
from app.services.post import post_service
from app.services.user import user_service


class AdCreateScene(Scene, state='ad_create'):
    """Three-step ad creation wizard."""

    @on.message.enter()
    async def on_enter(self, message: Message) -> None:
        await message.answer(_('Let\'s create an ad!\nSend me the title:'))

    @on.message(F.text)
    async def on_text(self, message: Message) -> None:
        title = await self.wizard.get_value('title')
        if title is None:
            # Step 1 → 2: save title, ask for description
            await self.wizard.update_data(title=message.text)
            await message.answer(_('Got it. Now send the description:'))
            return

        # Step 2 → 3: save description, show confirmation
        await self.wizard.update_data(description=message.text)
        data = await self.wizard.get_data()
        kb = InlineKeyboardBuilder()
        kb.button(text=_('Confirm'), callback_data='ad:confirm')
        kb.button(text=_('Cancel'), callback_data='ad:cancel')
        kb.adjust(2)
        await message.answer(
            _('Title: {title}\nDescription: {desc}\n\nPublish this ad?').format(
                title=data['title'], desc=message.text,
            ),
            reply_markup=kb.as_markup(),
        )

    @on.callback_query(F.data == 'ad:confirm')
    async def on_confirm(
        self,
        callback: CallbackQuery,
        session: AsyncSession,
        bot_id: str,
    ) -> None:
        data = await self.wizard.get_data()
        user = await user_service.get_by_tg_id(
            session, bot_id, callback.from_user.id,
        )
        if user:
            await post_service.create_post(
                session, bot_id,
                user_id=user.id,
                post_type='ad',
                title=data['title'],
                content=data.get('description'),
            )
        await callback.message.edit_text(_('Ad published!'))
        await callback.answer()
        await self.wizard.exit()

    @on.callback_query(F.data == 'ad:cancel')
    async def on_cancel(self, callback: CallbackQuery) -> None:
        await callback.message.edit_text(_('Ad creation cancelled.'))
        await callback.answer()
        await self.wizard.exit()


class AdCreatePlugin(Plugin):
    name = 'ad_create'

    def register_handlers(self) -> None:
        self.router.message.register(
            AdCreateScene.as_handler(), Command('create_ad'),
        )

    def register_scenes(self, registry: SceneRegistry) -> None:
        registry.add(AdCreateScene)


plugin_class = AdCreatePlugin

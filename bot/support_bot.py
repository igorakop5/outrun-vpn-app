"""
🔮 Outrun VPN — Support Bot (@OutrunSupport_BOT)
Обратная связь с пользователями + быстрый FAQ в стиле Synthwave
"""

import logging
import re
from pathlib import Path
from typing import List

from aiogram import Bot, Dispatcher, F, Router
from aiogram.filters import CommandStart
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import (
    CallbackQuery,
    FSInputFile,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    Message,
)

logger = logging.getLogger(__name__)

BASE_DIR = Path(__file__).resolve().parent.parent
SUPPORT_LOGO_PATH = BASE_DIR / "assets" / "support_logo.jpg"

# Карта: message_id сообщения у админа -> user_id клиента
ticket_map: dict[int, int] = {}

WELCOME_SUPPORT_TEXT = """
🔮 <b>ＯＵＴＲＵＮ • СЛУЖБА ПОДДЕРЖКИ</b>
━━━━━━━━━━━━━━━━━━━━━━━━━
Привет, <b>{name}</b>! 👋

Здесь ты можешь решить любой вопрос по работе VPN, оплате через Telegram Stars или установке приложения.

⚡ <i>Выбери частый вопрос ниже или просто напиши своё сообщение (можно со скриншотом) — оператор ответит прямо сюда:</i>
"""


def faq_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="🔌 Не подключается VPN", callback_data="faq:connect")],
            [InlineKeyboardButton(text="⭐ Проблемы с оплатой Stars", callback_data="faq:payment")],
            [InlineKeyboardButton(text="📱 Где скачать приложение?", callback_data="faq:download")],
            [InlineKeyboardButton(text="👨‍💻 Написать оператору", callback_data="faq:operator")],
        ]
    )


def create_support_router(admin_ids: List[int]) -> Router:
    router = Router()

    @router.message(CommandStart())
    async def support_start(message: Message):
        text = WELCOME_SUPPORT_TEXT.format(name=message.from_user.first_name)
        if SUPPORT_LOGO_PATH.exists():
            photo = FSInputFile(str(SUPPORT_LOGO_PATH))
            await message.answer_photo(
                photo=photo,
                caption=text,
                parse_mode="HTML",
                reply_markup=faq_kb(),
            )
        else:
            await message.answer(
                text,
                parse_mode="HTML",
                reply_markup=faq_kb(),
            )

    @router.callback_query(F.data.startswith("faq:"))
    async def cb_faq(call: CallbackQuery):
        topic = call.data.split(":")[1]
        answers = {
            "connect": (
                "🔌 <b>Если VPN не подключается:</b>\n"
                "━━━━━━━━━━━━━━━━━━━━━━━━━\n"
                "1. Проверь в основном боте <b>«🔑 Мои ключи»</b>, активна ли подписка.\n"
                "2. Убедись, что скопировал ссылку-ключ полностью (начинается с <code>vless://</code>).\n"
                "3. В приложении <b>OutrunVPN</b> нажми <b>«Очистить»</b>, затем снова <b>«📋 Вставить из буфера»</b> и нажми <b>⚡ POWER</b>.\n\n"
                "<i>Если не помогло — просто напиши сюда и приложи скриншот ошибки.</i>"
            ),
            "payment": (
                "⭐ <b>Оплата через Telegram Stars:</b>\n"
                "━━━━━━━━━━━━━━━━━━━━━━━━━\n"
                "• Оплата происходит моментально внутри Telegram.\n"
                "• Если Stars списались, но ключ не пришёл — отправь сюда свой Telegram ID: "
                f"<code>{call.from_user.id}</code> и скриншот квитанции."
            ),
            "download": (
                "📱 <b>Скачивание приложения OutrunVPN:</b>\n"
                "━━━━━━━━━━━━━━━━━━━━━━━━━\n"
                "Актуальные дистрибутивы доступны на GitHub Releases:\n"
                "• <b>Android</b> — <code>.apk</code> (Universal и arm64-v8a)\n"
                "• <b>Windows</b> — <code>Setup.exe</code> и <code>Portable.zip</code>\n"
                "• <b>macOS</b> — <code>.zip</code>\n\n"
                "🔗 https://github.com/igorakop5/outrun-vpn-app/releases/latest"
            ),
            "operator": (
                "👨‍💻 <b>Связь с оператором:</b>\n"
                "━━━━━━━━━━━━━━━━━━━━━━━━━\n"
                "Просто напиши свой вопрос в этот чат (можно прикрепить скриншот) — "
                "твоё обращение сразу попадёт к оператору!"
            ),
        }

        reply_text = answers.get(topic, "Напиши свой вопрос в чат!")
        back_kb = InlineKeyboardMarkup(
            inline_keyboard=[[InlineKeyboardButton(text="⬅️ Назад к вопросам", callback_data="faq_back")]]
        )
        if call.message.photo:
            await call.message.edit_caption(caption=reply_text, parse_mode="HTML", reply_markup=back_kb)
        else:
            await call.message.edit_text(reply_text, parse_mode="HTML", reply_markup=back_kb)
        await call.answer()

    @router.callback_query(F.data == "faq_back")
    async def cb_faq_back(call: CallbackQuery):
        text = WELCOME_SUPPORT_TEXT.format(name=call.from_user.first_name)
        if call.message.photo:
            await call.message.edit_caption(caption=text, parse_mode="HTML", reply_markup=faq_kb())
        else:
            await call.message.edit_text(text, parse_mode="HTML", reply_markup=faq_kb())
        await call.answer()

    @router.message()
    async def handle_messages(message: Message, bot: Bot):
        user_id = message.from_user.id

        # ── Если пишет АДМИН (ответом / Reply на тикет) ────────────────────────
        if user_id in admin_ids and message.reply_to_message:
            replied = message.reply_to_message
            target_id = ticket_map.get(replied.message_id)

            # Если бот перезапускался, ищем тег #u123456 в тексте/подписи
            if not target_id:
                source_text = replied.text or replied.caption or ""
                match = re.search(r"#u(\d+)", source_text)
                if match:
                    target_id = int(match.group(1))

            if not target_id:
                await message.reply("⚠️ Не удалось определить получателя. Отвечайте (Reply) на сообщение с тегом <code>#u...</code>.", parse_mode="HTML")
                return

            try:
                if message.text:
                    await bot.send_message(
                        chat_id=target_id,
                        text=f"🔮 <b>Ответ службы поддержки OutrunVPN:</b>\n━━━━━━━━━━━━━━━━━━━━━━━━━\n{message.text}",
                        parse_mode="HTML",
                    )
                else:
                    await message.copy_to(chat_id=target_id)
                await message.reply("✅ Ответ отправлен пользователю!")
            except Exception as e:
                await message.reply(f"❌ Не удалось отправить ответ: {e}")
            return

        # ── Если пишет ПОЛЬЗОВАТЕЛЬ ────────────────────────────────────────────
        if not admin_ids:
            await message.answer("⚠️ Операторы временно не настроены (ADMIN_IDS пуст).")
            return

        username = f"@{message.from_user.username}" if message.from_user.username else "без username"
        header = (
            f"📩 <b>НОВОЕ ОБРАЩЕНИЕ</b> #u{user_id}\n"
            f"👤 <b>От:</b> {message.from_user.full_name} ({username})\n"
            f"🆔 <b>ID:</b> <code>{user_id}</code>\n"
            f"━━━━━━━━━━━━━━━━━━━━━━━━━"
        )

        delivered = False
        for admin_id in admin_ids:
            try:
                if message.text:
                    sent = await bot.send_message(
                        chat_id=admin_id,
                        text=f"{header}\n{message.text}\n\n<i>↩️ Ответь (Reply) на это сообщение, чтобы ответить клиенту.</i>",
                        parse_mode="HTML",
                    )
                    ticket_map[sent.message_id] = user_id
                else:
                    info_msg = await bot.send_message(
                        chat_id=admin_id,
                        text=f"{header}\n📎 <i>Медиафайл ниже. Ответь (Reply) на это сообщение, чтобы ответить клиенту.</i>",
                        parse_mode="HTML",
                    )
                    ticket_map[info_msg.message_id] = user_id
                    copied = await message.copy_to(chat_id=admin_id)
                    ticket_map[copied.message_id] = user_id
                delivered = True
            except Exception as e:
                logger.warning(f"Failed to forward support ticket to admin {admin_id}: {e}")

        if delivered:
            await message.answer(
                "✅ <b>Обращение принято!</b>\n"
                "Оператор получил твоё сообщение и скоро ответит прямо сюда.",
                parse_mode="HTML",
            )
        else:
            await message.answer(
                "⚠️ Ошибка доставки сообщения оператору. Убедись, что администратор запустил @OutrunSupport_BOT командой /start.",
                parse_mode="HTML",
            )

    return router


async def run_support_bot(token: str, admin_ids: List[int]) -> None:
    """Запускает polling бота поддержки."""
    bot = Bot(token=token)
    dp = Dispatcher(storage=MemoryStorage())
    dp.include_router(create_support_router(admin_ids))

    logger.info("Starting Outrun Support Bot...")
    await dp.start_polling(bot, allowed_updates=dp.resolve_used_update_types())

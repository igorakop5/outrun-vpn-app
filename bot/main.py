"""
⚡ Outrun VPN — Telegram Bot
Aesthetic: Synthwave / Outrun Cyber-Tunnel
Protocol: VLESS + xHTTP + Reality
Payment: Telegram Stars (XTR)
Features: 5 Languages (Auto-detect), Free Trial (3 days), Promo Codes, Referrals
"""

import asyncio
import logging
import os
import uuid
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional

from aiogram import Bot, Dispatcher, F, Router
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import (
    CallbackQuery,
    FSInputFile,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    LabeledPrice,
    Message,
    PreCheckoutQuery,
)
from dotenv import load_dotenv

from api.singbox_client import SingBoxClient
from api.xui_client import XUIClient
from bot.i18n import LANGUAGES, detect_lang, t
from bot.scheduler import run_scheduler
from bot.support_bot import run_support_bot
from db.database import Database, User

load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)

BASE_DIR = Path(__file__).resolve().parent.parent
BANNER_PATH = BASE_DIR / "assets" / "banner.jpg"

BOT_TOKEN = os.getenv("BOT_TOKEN", "")
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite+aiosqlite:///./outrun.db")
XUI_URL = os.getenv("XUI_URL", "http://localhost:54321")
XUI_USERNAME = os.getenv("XUI_USERNAME", "admin")
XUI_PASSWORD = os.getenv("XUI_PASSWORD", "admin")
XUI_API_TOKEN = os.getenv("XUI_API_TOKEN", "")
XUI_INBOUND_ID = int(os.getenv("XUI_INBOUND_ID", "1"))
XUI_PUBLIC_HOST = os.getenv("XUI_PUBLIC_HOST", "")
VPN_BACKEND = os.getenv("VPN_BACKEND", "").strip().lower()
SINGBOX_CONFIG_PATH = os.getenv("SINGBOX_CONFIG_PATH", "/etc/sing-box/config.json")
SINGBOX_BIN = os.getenv("SINGBOX_BIN", "/usr/local/bin/sing-box")
SINGBOX_SERVICE = os.getenv("SINGBOX_SERVICE", "sing-box")
SINGBOX_PUBLIC_KEY = os.getenv("SINGBOX_PUBLIC_KEY", "")
SINGBOX_INBOUND_TAG = os.getenv("SINGBOX_INBOUND_TAG", "vless-in")
SINGBOX_FINGERPRINT = os.getenv("SINGBOX_FINGERPRINT", "chrome")
MOCK_MODE = os.getenv("MOCK_MODE", "false").lower() in ("true", "1", "yes")
RELEASES_LATEST_URL = "https://github.com/igorakop5/outrun-vpn-app/releases/latest"
DOWNLOAD_URL = (
    os.getenv("DOWNLOAD_URL")
    or os.getenv("DOWNLOAD_URL_MAC")
    or RELEASES_LATEST_URL
).rstrip("/")
DOWNLOAD_URL_ANDROID = os.getenv(
    "DOWNLOAD_URL_ANDROID",
    f"{RELEASES_LATEST_URL}/download/OutrunVPN-Android-Universal.apk",
)
DOWNLOAD_URL_WINDOWS = os.getenv(
    "DOWNLOAD_URL_WINDOWS",
    f"{RELEASES_LATEST_URL}/download/OutrunVPN-Windows-Setup.exe",
)
DOWNLOAD_URL_MACOS = os.getenv(
    "DOWNLOAD_URL_MACOS",
    f"{RELEASES_LATEST_URL}/download/OutrunVPN-macOS.zip",
)
SUPPORT_BOT_TOKEN = os.getenv("SUPPORT_BOT_TOKEN", "")
SUPPORT_BOT_USERNAME = os.getenv("SUPPORT_BOT_USERNAME", "OutrunSupport_BOT").lstrip("@")
ADMIN_IDS = list(
    map(int, os.getenv("ADMIN_IDS", "").split(",") if os.getenv("ADMIN_IDS") else [])
)

# ──────────────────────────────────────────────────────────────────────────────
# Тарифные планы
# ──────────────────────────────────────────────────────────────────────────────
PLANS = {
    "1m": {"title_key": "plan_1m", "label": "1 month (Starter)", "stars": 100, "days": 30},
    "3m": {"title_key": "plan_3m", "label": "3 months (Popular)", "stars": 250, "days": 90},
    "6m": {"title_key": "plan_6m", "label": "6 months (Pro)", "stars": 450, "days": 180},
    "12m": {"title_key": "plan_12m", "label": "12 months (Infinity)", "stars": 800, "days": 365},
}

TRIAL_DAYS = 3
REFERRAL_REWARD_DAYS = 7


# ──────────────────────────────────────────────────────────────────────────────
# FSM состояния
# ──────────────────────────────────────────────────────────────────────────────
class PromoState(StatesGroup):
    waiting_code = State()


# ──────────────────────────────────────────────────────────────────────────────
# Клавиатуры
# ──────────────────────────────────────────────────────────────────────────────
def main_menu_kb(lang: str, show_trial: bool = True) -> InlineKeyboardMarkup:
    rows = [
        [InlineKeyboardButton(text=t(lang, "btn_buy"), callback_data="buy")],
    ]
    if show_trial:
        rows.append([InlineKeyboardButton(text=t(lang, "btn_trial"), callback_data="trial")])

    rows.extend([
        [
            InlineKeyboardButton(text=t(lang, "btn_mykeys"), callback_data="mykeys"),
            InlineKeyboardButton(text=t(lang, "btn_download"), callback_data="download"),
        ],
        [
            InlineKeyboardButton(text=t(lang, "btn_promo"), callback_data="promo"),
            InlineKeyboardButton(text=t(lang, "btn_referral"), callback_data="referral"),
        ],
        [
            InlineKeyboardButton(text=t(lang, "btn_instruction"), callback_data="instruction"),
            InlineKeyboardButton(text=t(lang, "btn_support"), url=f"https://t.me/{SUPPORT_BOT_USERNAME}"),
        ],
        [
            InlineKeyboardButton(text=t(lang, "btn_lang"), callback_data="choose_lang"),
        ],
    ])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def plans_kb(lang: str, discount: int = 0) -> InlineKeyboardMarkup:
    rows = []
    for plan_id, plan in PLANS.items():
        base_stars = plan["stars"]
        final_stars = max(1, round(base_stars * (100 - discount) / 100)) if discount > 0 else base_stars
        price_str = f"{final_stars} ⭐ (-{discount}%)" if discount > 0 else f"{base_stars} ⭐"
        rows.append(
            [
                InlineKeyboardButton(
                    text=f"{t(lang, plan['title_key'])} — {price_str}",
                    callback_data=f"plan:{plan_id}",
                )
            ]
        )
    rows.append([InlineKeyboardButton(text=t(lang, "btn_back"), callback_data="back_main")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def platform_download_rows(lang: str) -> list[list[InlineKeyboardButton]]:
    """Кнопки скачивания клиентов OutrunVPN для Android, Windows и macOS."""
    return [
        [
            InlineKeyboardButton(text="🤖 Android (.apk)", url=DOWNLOAD_URL_ANDROID),
            InlineKeyboardButton(text="🪟 Windows (.exe)", url=DOWNLOAD_URL_WINDOWS),
        ],
        [
            InlineKeyboardButton(text="🍏 macOS (.zip)", url=DOWNLOAD_URL_MACOS),
            InlineKeyboardButton(text=t(lang, "btn_all_releases"), url=DOWNLOAD_URL),
        ],
    ]


def download_kb(lang: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            *platform_download_rows(lang),
            [
                InlineKeyboardButton(text=t(lang, "btn_instruction"), callback_data="instruction"),
                InlineKeyboardButton(text=t(lang, "btn_main_menu"), callback_data="back_main"),
            ],
        ]
    )


def languages_kb(current_lang: str) -> InlineKeyboardMarkup:
    rows = []
    row = []
    for code, label in LANGUAGES.items():
        mark = " ✅" if code == current_lang else ""
        row.append(InlineKeyboardButton(text=f"{label}{mark}", callback_data=f"set_lang:{code}"))
        if len(row) == 2:
            rows.append(row)
            row = []
    if row:
        rows.append(row)
    rows.append([InlineKeyboardButton(text=t(current_lang, "btn_back"), callback_data="back_main")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


# ──────────────────────────────────────────────────────────────────────────────
# Вспомогательные функции
# ──────────────────────────────────────────────────────────────────────────────
router = Router()
db: Database
xui: SingBoxClient | XUIClient
active_invoices: dict[int, int] = {}


async def cleanup_invoice(bot: Bot, user_id: int) -> None:
    msg_id = active_invoices.pop(user_id, None)
    if msg_id:
        try:
            await bot.delete_message(chat_id=user_id, message_id=msg_id)
        except Exception:
            pass


async def get_or_sync_user(tg_user) -> tuple[User, bool, bool]:
    detected = detect_lang(getattr(tg_user, "language_code", None))
    return await db.upsert_user(
        tg_id=tg_user.id,
        username=tg_user.username or "",
        full_name=tg_user.full_name,
        default_lang=detected,
    )


async def provision_key(tg_id: int, tag: str, days: int) -> tuple[str, str, datetime]:
    """Создаёт или продлевает ключ доступа на XUI-ноде и возвращает (uuid, vless_link, expire_at)."""
    client_uuid = str(uuid.uuid4())
    expire_at = datetime.utcnow() + timedelta(days=days)
    expire_ms = int(expire_at.timestamp() * 1000)
    vless_link = await xui.add_client(
        inbound_id=XUI_INBOUND_ID,
        client_uuid=client_uuid,
        email=f"tg_{tg_id}_{tag}_{int(datetime.utcnow().timestamp())}",
        expire_time_ms=expire_ms,
    )
    return client_uuid, vless_link, expire_at


def build_welcome_caption(user: User, first_name: str, extra_prefix: str = "") -> str:
    lang = user.lang or "ru"
    discount_line = t(lang, "discount_line", discount=user.discount_percent) if (user.discount_percent or 0) > 0 else ""
    return extra_prefix + t(lang, "welcome", name=first_name, discount_line=discount_line)


async def send_main_menu(bot: Bot, chat_id: int, user: User, first_name: str, extra_prefix: str = "") -> None:
    lang = user.lang or "ru"
    caption = build_welcome_caption(user, first_name, extra_prefix=extra_prefix)
    kb = main_menu_kb(lang, show_trial=not bool(user.trial_used))
    if BANNER_PATH.exists():
        photo = FSInputFile(str(BANNER_PATH))
        await bot.send_photo(
            chat_id=chat_id,
            photo=photo,
            caption=caption,
            parse_mode="HTML",
            reply_markup=kb,
        )
    else:
        await bot.send_message(
            chat_id=chat_id,
            text=caption,
            parse_mode="HTML",
            reply_markup=kb,
        )


async def edit_menu_message(call: CallbackQuery, bot: Bot, text: str, kb: InlineKeyboardMarkup) -> None:
    try:
        if call.message.photo:
            await call.message.edit_caption(caption=text, parse_mode="HTML", reply_markup=kb)
        else:
            await call.message.edit_text(text=text, parse_mode="HTML", reply_markup=kb)
    except Exception:
        await bot.send_message(chat_id=call.from_user.id, text=text, parse_mode="HTML", reply_markup=kb)


# ──────────────────────────────────────────────────────────────────────────────
# Основные хендлеры
# ──────────────────────────────────────────────────────────────────────────────
@router.message(CommandStart())
async def cmd_start(message: Message, bot: Bot, state: FSMContext):
    await state.clear()
    tg_user = message.from_user
    await cleanup_invoice(bot, tg_user.id)

    # Проверяем реферальный параметр: /start ref_123456
    referred_by: Optional[int] = None
    parts = (message.text or "").split(maxsplit=1)
    if len(parts) > 1 and parts[1].startswith("ref_"):
        try:
            referred_by = int(parts[1].replace("ref_", "").strip())
        except ValueError:
            referred_by = None

    detected_lang = detect_lang(tg_user.language_code)
    user, is_new, referral_applied = await db.upsert_user(
        tg_id=tg_user.id,
        username=tg_user.username or "",
        full_name=tg_user.full_name,
        default_lang=detected_lang,
        referred_by=referred_by,
    )

    extra_prefix = ""
    if referral_applied:
        extra_prefix = t(user.lang, "referral_welcome_bonus")

    await send_main_menu(bot, message.chat.id, user, tg_user.first_name, extra_prefix=extra_prefix)


@router.callback_query(F.data == "back_main")
async def back_main(call: CallbackQuery, bot: Bot, state: FSMContext):
    await state.clear()
    await cleanup_invoice(bot, call.from_user.id)
    user, _, _ = await get_or_sync_user(call.from_user)
    caption = build_welcome_caption(user, call.from_user.first_name)
    kb = main_menu_kb(user.lang, show_trial=not bool(user.trial_used))
    await edit_menu_message(call, bot, caption, kb)
    await call.answer()


# ── Выбор языка ──────────────────────────────────────────────────────────────
@router.callback_query(F.data == "choose_lang")
async def cb_choose_lang(call: CallbackQuery, bot: Bot):
    await cleanup_invoice(bot, call.from_user.id)
    user, _, _ = await get_or_sync_user(call.from_user)
    await edit_menu_message(call, bot, t(user.lang, "choose_lang"), languages_kb(user.lang))
    await call.answer()


@router.callback_query(F.data.startswith("set_lang:"))
async def cb_set_lang(call: CallbackQuery, bot: Bot):
    new_lang = call.data.split(":")[1]
    if new_lang not in LANGUAGES:
        new_lang = "en"
    await db.set_user_lang(call.from_user.id, new_lang)
    user = await db.get_user(call.from_user.id)
    caption = build_welcome_caption(user, call.from_user.first_name, extra_prefix=t(new_lang, "lang_changed") + "\n\n")
    kb = main_menu_kb(new_lang, show_trial=not bool(user.trial_used))
    await edit_menu_message(call, bot, caption, kb)
    await call.answer()


# ── Бесплатный тест (3 дня) ──────────────────────────────────────────────────
@router.callback_query(F.data == "trial")
async def cb_trial(call: CallbackQuery, bot: Bot):
    await cleanup_invoice(bot, call.from_user.id)
    user, _, _ = await get_or_sync_user(call.from_user)
    lang = user.lang

    if user.trial_used:
        await call.answer(t(lang, "trial_already_used"), show_alert=True)
        return

    try:
        client_uuid, vless_link, expire_at = await provision_key(call.from_user.id, "trial", TRIAL_DAYS)
    except Exception as e:
        logger.error(f"Trial XUI error: {e}")
        await call.answer("⚠️ Server error, please try again later.", show_alert=True)
        return

    await db.mark_trial_used(call.from_user.id)
    await db.create_subscription(
        tg_id=call.from_user.id,
        plan="trial",
        client_uuid=client_uuid,
        vless_link=vless_link,
        expire_at=expire_at,
    )

    text = t(lang, "trial_success", expire=expire_at.strftime("%d.%m.%Y %H:%M"), vless=vless_link)
    await edit_menu_message(call, bot, text, download_kb(lang))
    await call.answer()


# ── Выбор тарифа и оплата Stars ──────────────────────────────────────────────
@router.callback_query(F.data == "buy")
async def cb_buy(call: CallbackQuery, bot: Bot):
    await cleanup_invoice(bot, call.from_user.id)
    user, _, _ = await get_or_sync_user(call.from_user)
    lang = user.lang
    discount = user.discount_percent or 0
    discount_line = t(lang, "discount_line", discount=discount) if discount > 0 else ""
    text = t(lang, "buy_header", discount_line=discount_line)
    await edit_menu_message(call, bot, text, plans_kb(lang, discount=discount))
    await call.answer()


@router.callback_query(F.data.startswith("plan:"))
async def cb_plan(call: CallbackQuery, bot: Bot):
    plan_id = call.data.split(":")[1]
    plan = PLANS.get(plan_id)
    if not plan:
        await call.answer("Unknown plan", show_alert=True)
        return

    user, _, _ = await get_or_sync_user(call.from_user)
    lang = user.lang
    discount = user.discount_percent or 0
    final_stars = max(1, round(plan["stars"] * (100 - discount) / 100)) if discount > 0 else plan["stars"]

    await cleanup_invoice(bot, call.from_user.id)
    try:
        await call.message.delete()
    except Exception:
        pass

    invoice_kb = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text=t(lang, "btn_pay", stars=final_stars), pay=True)],
            [InlineKeyboardButton(text=t(lang, "btn_cancel_invoice"), callback_data="cancel_invoice")],
        ]
    )

    invoice_msg = await bot.send_invoice(
        chat_id=call.from_user.id,
        title=t(lang, "invoice_title", label=plan["label"]),
        description=t(lang, "invoice_desc", label=plan["label"]),
        payload=f"{plan_id}:{call.from_user.id}",
        currency="XTR",
        prices=[LabeledPrice(label=plan["label"], amount=final_stars)],
        reply_markup=invoice_kb,
    )
    active_invoices[call.from_user.id] = invoice_msg.message_id
    await call.answer()


@router.callback_query(F.data == "cancel_invoice")
async def cb_cancel_invoice(call: CallbackQuery, bot: Bot):
    active_invoices.pop(call.from_user.id, None)
    try:
        await call.message.delete()
    except Exception:
        pass
    user, _, _ = await get_or_sync_user(call.from_user)
    await send_main_menu(bot, call.from_user.id, user, call.from_user.first_name)
    await call.answer(t(user.lang, "invoice_cancelled"))


@router.pre_checkout_query()
async def pre_checkout(query: PreCheckoutQuery, bot: Bot):
    await bot.answer_pre_checkout_query(query.id, ok=True)


@router.message(F.successful_payment)
async def successful_payment(message: Message, bot: Bot):
    await cleanup_invoice(bot, message.from_user.id)
    payment = message.successful_payment
    plan_id, _ = payment.invoice_payload.split(":", 1)
    plan = PLANS.get(plan_id, PLANS["1m"])
    tg_id = message.from_user.id

    user, _, _ = await get_or_sync_user(message.from_user)
    lang = user.lang

    try:
        client_uuid, vless_link, expire_at = await provision_key(tg_id, plan_id, plan["days"])
    except Exception as e:
        logger.error(f"XUI error: {e}")
        await message.answer(t(lang, "xui_error", charge=payment.telegram_payment_charge_id), parse_mode="HTML")
        for admin_id in ADMIN_IDS:
            try:
                await bot.send_message(admin_id, f"🚨 XUI Error: User {tg_id}, {e}")
            except Exception:
                pass
        return

    await db.create_subscription(
        tg_id=tg_id,
        plan=plan_id,
        client_uuid=client_uuid,
        vless_link=vless_link,
        expire_at=expire_at,
        charge_id=payment.telegram_payment_charge_id,
    )
    await db.clear_discount(tg_id)

    # Начисляем реферальную награду пригласившему, если это первая оплата друга
    referrer_id = await db.claim_referral_reward(tg_id, reward_days=REFERRAL_REWARD_DAYS)
    if referrer_id:
        try:
            extended = await db.extend_latest_subscription(referrer_id, REFERRAL_REWARD_DAYS)
            if not extended:
                r_uuid, r_link, r_exp = await provision_key(referrer_id, "refbonus", REFERRAL_REWARD_DAYS)
                await db.create_subscription(
                    tg_id=referrer_id,
                    plan="refbonus",
                    client_uuid=r_uuid,
                    vless_link=r_link,
                    expire_at=r_exp,
                )
            ref_user = await db.get_user(referrer_id)
            ref_lang = ref_user.lang if ref_user else "ru"
            await bot.send_message(referrer_id, t(ref_lang, "referral_reward_notify"), parse_mode="HTML")
        except Exception as e:
            logger.warning(f"Failed to reward referrer {referrer_id}: {e}")

    text = t(
        lang,
        "payment_success",
        label=plan["label"],
        expire=expire_at.strftime("%d.%m.%Y %H:%M"),
        vless=vless_link,
    )
    await message.answer(text, parse_mode="HTML", reply_markup=download_kb(lang))


# ── Мои ключи ────────────────────────────────────────────────────────────────
@router.callback_query(F.data == "mykeys")
async def cb_mykeys(call: CallbackQuery, bot: Bot):
    await cleanup_invoice(bot, call.from_user.id)
    user, _, _ = await get_or_sync_user(call.from_user)
    lang = user.lang
    subs = await db.get_active_subscriptions(call.from_user.id)

    if not subs:
        rows = [[InlineKeyboardButton(text=t(lang, "btn_buy"), callback_data="buy")]]
        if not user.trial_used:
            rows.append([InlineKeyboardButton(text=t(lang, "btn_trial"), callback_data="trial")])
        rows.append([InlineKeyboardButton(text=t(lang, "btn_back"), callback_data="back_main")])
        await edit_menu_message(call, bot, t(lang, "mykeys_empty"), InlineKeyboardMarkup(inline_keyboard=rows))
        await call.answer()
        return

    text = t(lang, "mykeys_header")
    for i, sub in enumerate(subs, 1):
        days_left = max((sub.expire_at - datetime.utcnow()).days, 0)
        label = PLANS[sub.plan]["label"] if sub.plan in PLANS else sub.plan.upper()
        text += t(
            lang,
            "mykeys_item",
            idx=i,
            label=label,
            days=days_left,
            expire=sub.expire_at.strftime("%d.%m.%Y"),
            vless=sub.vless_link,
        )

    kb = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text=t(lang, "btn_download"), callback_data="download")],
            [InlineKeyboardButton(text=t(lang, "btn_back"), callback_data="back_main")],
        ]
    )
    await edit_menu_message(call, bot, text, kb)
    await call.answer()


# ── Промокоды ────────────────────────────────────────────────────────────────
@router.callback_query(F.data == "promo")
async def cb_promo(call: CallbackQuery, bot: Bot, state: FSMContext):
    await cleanup_invoice(bot, call.from_user.id)
    user, _, _ = await get_or_sync_user(call.from_user)
    await state.set_state(PromoState.waiting_code)
    kb = InlineKeyboardMarkup(
        inline_keyboard=[[InlineKeyboardButton(text=t(user.lang, "btn_back"), callback_data="back_main")]]
    )
    await edit_menu_message(call, bot, t(user.lang, "promo_prompt"), kb)
    await call.answer()


@router.message(PromoState.waiting_code)
async def handle_promo_input(message: Message, state: FSMContext, bot: Bot):
    code = (message.text or "").strip().upper()
    user, _, _ = await get_or_sync_user(message.from_user)
    lang = user.lang

    if code.startswith("/"):
        await state.clear()
        return

    ok, reason, promo = await db.redeem_promo(message.from_user.id, code)
    if not ok:
        kb = InlineKeyboardMarkup(
            inline_keyboard=[[InlineKeyboardButton(text=t(lang, "btn_back"), callback_data="back_main")]]
        )
        await message.answer(t(lang, reason, code=code), parse_mode="HTML", reply_markup=kb)
        return

    await state.clear()
    if promo.reward_type == "days":
        try:
            client_uuid, vless_link, expire_at = await provision_key(message.from_user.id, f"promo_{code}", promo.value)
        except Exception as e:
            logger.error(f"Promo XUI error: {e}")
            await message.answer("⚠️ Server error creating key, please try again later.")
            return
        await db.create_subscription(
            tg_id=message.from_user.id,
            plan=f"promo:{code}",
            client_uuid=client_uuid,
            vless_link=vless_link,
            expire_at=expire_at,
        )
        await message.answer(
            t(
                lang,
                "promo_days_success",
                value=promo.value,
                expire=expire_at.strftime("%d.%m.%Y %H:%M"),
                vless=vless_link,
            ),
            parse_mode="HTML",
            reply_markup=download_kb(lang),
        )
    else:
        kb = InlineKeyboardMarkup(
            inline_keyboard=[
                [InlineKeyboardButton(text=t(lang, "btn_buy"), callback_data="buy")],
                [InlineKeyboardButton(text=t(lang, "btn_main_menu"), callback_data="back_main")],
            ]
        )
        await message.answer(
            t(lang, "promo_discount_success", value=promo.value),
            parse_mode="HTML",
            reply_markup=kb,
        )


# ── Рефералы ─────────────────────────────────────────────────────────────────
@router.callback_query(F.data == "referral")
async def cb_referral(call: CallbackQuery, bot: Bot):
    await cleanup_invoice(bot, call.from_user.id)
    user, _, _ = await get_or_sync_user(call.from_user)
    lang = user.lang
    me = await bot.get_me()
    ref_link = f"https://t.me/{me.username}?start=ref_{user.tg_id}"

    text = t(
        lang,
        "referral_text",
        count=user.referrals_count or 0,
        days=user.bonus_days_earned or 0,
        link=ref_link,
    )
    kb = InlineKeyboardMarkup(
        inline_keyboard=[[InlineKeyboardButton(text=t(lang, "btn_back"), callback_data="back_main")]]
    )
    await edit_menu_message(call, bot, text, kb)
    await call.answer()


# ── Скачивание клиентов ──────────────────────────────────────────────────────
@router.callback_query(F.data == "download")
async def cb_download(call: CallbackQuery, bot: Bot):
    await cleanup_invoice(bot, call.from_user.id)
    user, _, _ = await get_or_sync_user(call.from_user)
    lang = user.lang
    kb = InlineKeyboardMarkup(
        inline_keyboard=[
            *platform_download_rows(lang),
            [InlineKeyboardButton(text=t(lang, "btn_back"), callback_data="back_main")],
        ]
    )
    await edit_menu_message(call, bot, t(lang, "download_screen"), kb)
    await call.answer()


# ── Инструкция ───────────────────────────────────────────────────────────────
@router.callback_query(F.data == "instruction")
async def cb_instruction(call: CallbackQuery, bot: Bot):
    await cleanup_invoice(bot, call.from_user.id)
    user, _, _ = await get_or_sync_user(call.from_user)
    lang = user.lang
    kb = InlineKeyboardMarkup(
        inline_keyboard=[
            *platform_download_rows(lang),
            [InlineKeyboardButton(text=t(lang, "btn_back"), callback_data="back_main")],
        ]
    )
    await edit_menu_message(call, bot, t(lang, "instruction", support=SUPPORT_BOT_USERNAME), kb)
    await call.answer()


# ──────────────────────────────────────────────────────────────────────────────
# Административные команды
# ──────────────────────────────────────────────────────────────────────────────
@router.message(Command("stats"))
async def cmd_stats(message: Message):
    if message.from_user.id not in ADMIN_IDS:
        return
    stats = await db.get_stats()
    text = (
        "📊 <b>СТАТИСТИКА OUTRUN VPN</b>\n"
        "━━━━━━━━━━━━━━━━━━━━━━━━━\n"
        f"👥 Всего пользователей: <code>{stats['total_users']}</code>\n"
        f"🟢 Активных подписок: <code>{stats['active_subs']}</code>\n"
        f"💰 Всего оформлено: <code>{stats['total_subs']}</code>"
    )
    await message.answer(text, parse_mode="HTML")


@router.message(Command("addpromo"))
async def cmd_addpromo(message: Message):
    """Создать промокод: /addpromo CODE days 7 100  или  /addpromo SALE25 discount 25 50"""
    if message.from_user.id not in ADMIN_IDS:
        return
    parts = (message.text or "").split()
    if len(parts) < 4 or parts[2] not in ("days", "discount"):
        await message.answer(
            "Формат:\n<code>/addpromo КОД days ДНИ [ЛИМИТ]</code>\n"
            "<code>/addpromo КОД discount ПРОЦЕНТ [ЛИМИТ]</code>",
            parse_mode="HTML",
        )
        return
    code = parts[1].upper()
    rtype = parts[2]
    val = int(parts[3])
    max_uses = int(parts[4]) if len(parts) >= 5 else 100
    promo = await db.create_promo(code, rtype, val, max_uses)
    await message.answer(
        f"✅ Промокод <code>{promo.code}</code> создан!\n"
        f"Тип: <b>{promo.reward_type}</b> | Значение: <b>{promo.value}</b> | Лимит: <b>{promo.max_uses}</b>",
        parse_mode="HTML",
    )


@router.message(Command("promos"))
async def cmd_promos(message: Message):
    if message.from_user.id not in ADMIN_IDS:
        return
    promos = await db.list_promos()
    if not promos:
        await message.answer("Промокодов пока нет.")
        return
    lines = ["🎟 <b>СПИСОК ПРОМОКОДОВ:</b>\n"]
    for p in promos:
        unit = "дн." if p.reward_type == "days" else "%"
        lines.append(f"• <code>{p.code}</code> → +{p.value}{unit} ({p.used_count}/{p.max_uses})")
    await message.answer("\n".join(lines), parse_mode="HTML")


@router.message(Command("refund"))
async def cmd_refund(message: Message, bot: Bot):
    if message.from_user.id not in ADMIN_IDS:
        return
    parts = (message.text or "").split()
    if len(parts) != 3:
        await message.answer("Формат: <code>/refund &lt;tg_id&gt; &lt;charge_id&gt;</code>", parse_mode="HTML")
        return
    tg_id, charge_id = int(parts[1]), parts[2]
    try:
        await bot.refund_star_payment(user_id=tg_id, telegram_payment_charge_id=charge_id)
        await message.answer(f"✅ Платёж <code>{charge_id}</code> возвращён пользователю {tg_id}!", parse_mode="HTML")
    except Exception as e:
        await message.answer(f"❌ Ошибка возврата: {e}")


# ──────────────────────────────────────────────────────────────────────────────
# Запуск
# ──────────────────────────────────────────────────────────────────────────────
async def main():
    global db, xui

    if not BOT_TOKEN or BOT_TOKEN == "your_bot_token_here":
        logger.error("❌ ОШИБКА: BOT_TOKEN не задан в .env!")
        return

    db = Database(DATABASE_URL)
    await db.init()

    use_singbox = VPN_BACKEND == "singbox" or (not VPN_BACKEND and bool(SINGBOX_PUBLIC_KEY))
    if use_singbox:
        xui = SingBoxClient(
            config_path=SINGBOX_CONFIG_PATH,
            singbox_bin=SINGBOX_BIN,
            service_name=SINGBOX_SERVICE,
            public_host=XUI_PUBLIC_HOST,
            public_key=SINGBOX_PUBLIC_KEY,
            inbound_tag=SINGBOX_INBOUND_TAG,
            fingerprint=SINGBOX_FINGERPRINT,
            mock_mode=MOCK_MODE,
        )
        logger.info(f"VPN backend: sing-box ({SINGBOX_CONFIG_PATH})")
    else:
        xui = XUIClient(
            base_url=XUI_URL,
            username=XUI_USERNAME,
            password=XUI_PASSWORD,
            api_token=XUI_API_TOKEN,
            public_host=XUI_PUBLIC_HOST,
            mock_mode=MOCK_MODE,
        )
        logger.info(f"VPN backend: 3x-ui ({XUI_URL})")

    if MOCK_MODE:
        logger.warning("⚠️ MOCK_MODE is ENABLED! VLESS keys will be simulated for testing.")

    bot = Bot(token=BOT_TOKEN)
    dp = Dispatcher(storage=MemoryStorage())
    dp.include_router(router)

    asyncio.create_task(run_scheduler(bot, db, xui, inbound_id=XUI_INBOUND_ID))

    logger.info("Starting Outrun VPN Bot (Multilang + Trial + Promo + Referrals)...")
    tasks = [dp.start_polling(bot, allowed_updates=dp.resolve_used_update_types())]

    if SUPPORT_BOT_TOKEN and SUPPORT_BOT_TOKEN != "your_support_bot_token_here":
        tasks.append(run_support_bot(SUPPORT_BOT_TOKEN, ADMIN_IDS))

    await asyncio.gather(*tasks)


if __name__ == "__main__":
    asyncio.run(main())

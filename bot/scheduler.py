"""
Scheduler — фоновые задачи:
 - Каждый час: деактивировать просроченные подписки и удалить ключи с ноды
 - Раз в сутки утром (по умолчанию в 10:00 МСК): уведомить пользователей об истечении подписки
"""

import asyncio
import logging
import os
from datetime import datetime, timedelta, timezone

from aiogram import Bot
from sqlalchemy import or_, select

from db.database import Database, Subscription

logger = logging.getLogger(__name__)

MSK_TZ = timezone(timedelta(hours=3))
NOTIFY_MORNING_HOUR = int(os.getenv("NOTIFY_MORNING_HOUR", "10"))


async def notify_expiring(bot: Bot, db: Database) -> int:
    """Уведомляем пользователей, у которых подписка истекает в ближайшие 3 дня (не чаще раза в сутки)."""
    now_utc = datetime.utcnow()
    now_msk = datetime.now(MSK_TZ)
    today_start_utc = (
        now_msk.replace(hour=0, minute=0, second=0, microsecond=0)
        .astimezone(timezone.utc)
        .replace(tzinfo=None)
    )
    target_date = now_utc + timedelta(days=3)
    min_age_cutoff = now_utc - timedelta(hours=12)

    async with db.session_factory() as session:
        result = await session.execute(
            select(Subscription)
            .where(Subscription.is_active == True)
            .where(Subscription.expire_at <= target_date)
            .where(Subscription.expire_at > now_utc)
            .where(Subscription.created_at <= min_age_cutoff)
            .where(
                or_(
                    Subscription.last_notified_at.is_(None),
                    Subscription.last_notified_at < today_start_utc,
                )
            )
        )
        expiring = list(result.scalars().all())

        sent_count = 0
        for sub in expiring:
            days_left = max((sub.expire_at - now_utc).days, 0)
            left_text = "менее 24 часов" if days_left == 0 else f"через {days_left} дн."
            try:
                await bot.send_message(
                    sub.tg_id,
                    f"⏰ *Подписка Outrun VPN заканчивается ({left_text})*\n\n"
                    f"Не забудь продлить, чтобы не потерять доступ!\n\n"
                    f"Нажми /start для продления.",
                    parse_mode="Markdown",
                )
                sub.last_notified_at = now_utc
                sent_count += 1
            except Exception as e:
                logger.warning(f"Can't notify {sub.tg_id}: {e}")

        if sent_count:
            await session.commit()
    return sent_count


async def run_scheduler(bot: Bot, db: Database, xui, inbound_id: int = 1):
    """Основной цикл планировщика: чистка каждый час, напоминания раз в сутки утром."""
    while True:
        await asyncio.sleep(3600)
        try:
            # Деактивируем просроченные каждый час
            expired = await db.deactivate_expired()
            for sub in expired:
                try:
                    await xui.delete_client(inbound_id, sub.client_uuid)
                    logger.info(f"Deleted expired client {sub.client_uuid}")
                except Exception as e:
                    logger.error(f"Failed to delete client {sub.client_uuid}: {e}")

            # Напоминания отправляем только в утренний час (по умолчанию 10:00–10:59 МСК)
            now_msk = datetime.now(MSK_TZ)
            if now_msk.hour == NOTIFY_MORNING_HOUR:
                await notify_expiring(bot, db)

        except Exception as e:
            logger.error(f"Scheduler error: {e}")

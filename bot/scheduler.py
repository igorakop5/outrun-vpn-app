"""
Scheduler — фоновые задачи:
 - Каждый час: деактивировать просроченные подписки и удалить ключи с ноды
 - За 3 дня до истечения: уведомить пользователя
"""

import asyncio
import logging
from datetime import datetime, timedelta

from aiogram import Bot
from sqlalchemy import select

from db.database import Database, Subscription

logger = logging.getLogger(__name__)


async def notify_expiring(bot: Bot, db: Database):
    """Уведомляем пользователей, у которых подписка истекает через 3 дня."""
    target_date = datetime.utcnow() + timedelta(days=3)
    async with db.session_factory() as session:
        result = await session.execute(
            select(Subscription)
            .where(Subscription.is_active == True)
            .where(Subscription.expire_at <= target_date)
            .where(Subscription.expire_at > datetime.utcnow())
        )
        expiring = list(result.scalars().all())

    for sub in expiring:
        days_left = (sub.expire_at - datetime.utcnow()).days
        try:
            await bot.send_message(
                sub.tg_id,
                f"⏰ *Подписка Outrun VPN заканчивается через {days_left} дн.*\n\n"
                f"Не забудь продлить, чтобы не потерять доступ!\n\n"
                f"Нажми /start для продления.",
                parse_mode="Markdown",
            )
        except Exception as e:
            logger.warning(f"Can't notify {sub.tg_id}: {e}")


async def run_scheduler(bot: Bot, db: Database, xui, inbound_id: int = 1):
    """Основной цикл планировщика — запускается каждый час."""
    while True:
        await asyncio.sleep(3600)
        try:
            # Деактивируем просроченные
            expired = await db.deactivate_expired()
            for sub in expired:
                try:
                    await xui.delete_client(inbound_id, sub.client_uuid)
                    logger.info(f"Deleted expired client {sub.client_uuid}")
                except Exception as e:
                    logger.error(f"Failed to delete client {sub.client_uuid}: {e}")

            # Уведомляем об истекающих
            await notify_expiring(bot, db)

        except Exception as e:
            logger.error(f"Scheduler error: {e}")

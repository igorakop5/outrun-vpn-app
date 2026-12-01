"""
Database layer — SQLAlchemy async + SQLite (dev) / PostgreSQL (prod)
Поддержка: мультиязычность, тестовый триал, промокоды, реферальная система.
"""

from __future__ import annotations

import logging
from datetime import datetime, timedelta
from typing import List, Optional, Tuple

from sqlalchemy import (
    BigInteger,
    Boolean,
    Column,
    DateTime,
    Integer,
    String,
    Text,
    func,
    select,
    text,
)
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase

logger = logging.getLogger(__name__)


# ──────────────────────────────────────────────────────────────────────────────
# Models
# ──────────────────────────────────────────────────────────────────────────────
class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, autoincrement=True)
    tg_id = Column(BigInteger, unique=True, nullable=False, index=True)
    username = Column(String(64), nullable=True)
    full_name = Column(String(256), nullable=True)
    lang = Column(String(8), default="ru")
    trial_used = Column(Boolean, default=False)
    discount_percent = Column(Integer, default=0)
    referred_by = Column(BigInteger, nullable=True)
    referrals_count = Column(Integer, default=0)
    bonus_days_earned = Column(Integer, default=0)
    referral_rewarded = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)


class Subscription(Base):
    __tablename__ = "subscriptions"

    id = Column(Integer, primary_key=True, autoincrement=True)
    tg_id = Column(BigInteger, nullable=False, index=True)
    plan = Column(String(16), nullable=False)  # "trial", "promo", "1m", "3m", ...
    client_uuid = Column(String(36), nullable=False)
    vless_link = Column(Text, nullable=False)
    expire_at = Column(DateTime, nullable=False)
    charge_id = Column(String(128), nullable=True)
    is_active = Column(Boolean, default=True)
    last_notified_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)


class PromoCode(Base):
    __tablename__ = "promo_codes"

    id = Column(Integer, primary_key=True, autoincrement=True)
    code = Column(String(32), unique=True, nullable=False, index=True)
    reward_type = Column(String(16), nullable=False)  # "days" или "discount"
    value = Column(Integer, nullable=False)           # кол-во дней или % скидки
    max_uses = Column(Integer, default=100)
    used_count = Column(Integer, default=0)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)


class PromoUse(Base):
    __tablename__ = "promo_uses"

    id = Column(Integer, primary_key=True, autoincrement=True)
    tg_id = Column(BigInteger, nullable=False, index=True)
    code = Column(String(32), nullable=False, index=True)
    used_at = Column(DateTime, default=datetime.utcnow)


# ──────────────────────────────────────────────────────────────────────────────
# Database class
# ──────────────────────────────────────────────────────────────────────────────
class Database:
    def __init__(self, url: str):
        self.url = url
        self.engine = create_async_engine(url, echo=False)
        self.session_factory = async_sessionmaker(
            self.engine, class_=AsyncSession, expire_on_commit=False
        )

    async def init(self):
        """Создаёт таблицы и выполняет безопасную миграцию недостающих колонок."""
        async with self.engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)

            # Безопасное добавление новых колонок к существующей таблице users
            new_columns = [
                ("lang", "VARCHAR(8) DEFAULT 'ru'"),
                ("trial_used", "BOOLEAN DEFAULT 0"),
                ("discount_percent", "INTEGER DEFAULT 0"),
                ("referred_by", "BIGINT"),
                ("referrals_count", "INTEGER DEFAULT 0"),
                ("bonus_days_earned", "INTEGER DEFAULT 0"),
                ("referral_rewarded", "BOOLEAN DEFAULT 0"),
            ]
            for col_name, col_def in new_columns:
                try:
                    await conn.execute(text(f"ALTER TABLE users ADD COLUMN {col_name} {col_def}"))
                except Exception:
                    pass

            try:
                await conn.execute(text("ALTER TABLE subscriptions ADD COLUMN last_notified_at DATETIME"))
            except Exception:
                pass

        # Создаём стартовые промокоды для демонстрации, если таблица пустая
        async with self.session_factory() as session:
            count = (await session.execute(func.count(PromoCode.id))).scalar() or 0
            if count == 0:
                session.add_all([
                    PromoCode(code="OUTRUN3", reward_type="days", value=3, max_uses=500),
                    PromoCode(code="CYBER20", reward_type="discount", value=20, max_uses=500),
                ])
                await session.commit()

        logger.info("Database initialized.")

    # ── Users ────────────────────────────────────────────────────────────────

    async def upsert_user(
        self,
        tg_id: int,
        username: str,
        full_name: str,
        default_lang: str = "ru",
        referred_by: Optional[int] = None,
    ) -> Tuple[User, bool, bool]:
        """
        Создаёт или обновляет пользователя.
        Возвращает: (user, is_new, referral_applied)
        """
        async with self.session_factory() as session:
            result = await session.execute(select(User).where(User.tg_id == tg_id))
            user = result.scalar_one_or_none()
            is_new = False
            referral_applied = False

            if user is None:
                is_new = True
                valid_ref = None
                discount = 0
                if referred_by and referred_by != tg_id:
                    ref_res = await session.execute(select(User).where(User.tg_id == referred_by))
                    ref_user = ref_res.scalar_one_or_none()
                    if ref_user:
                        valid_ref = referred_by
                        discount = 15  # -15% другу на первую покупку
                        ref_user.referrals_count = (ref_user.referrals_count or 0) + 1
                        referral_applied = True

                user = User(
                    tg_id=tg_id,
                    username=username,
                    full_name=full_name,
                    lang=default_lang,
                    referred_by=valid_ref,
                    discount_percent=discount,
                )
                session.add(user)
            else:
                user.username = username
                user.full_name = full_name

            await session.commit()
            await session.refresh(user)
            return user, is_new, referral_applied

    async def get_user(self, tg_id: int) -> Optional[User]:
        async with self.session_factory() as session:
            result = await session.execute(select(User).where(User.tg_id == tg_id))
            return result.scalar_one_or_none()

    async def set_user_lang(self, tg_id: int, lang: str) -> None:
        async with self.session_factory() as session:
            result = await session.execute(select(User).where(User.tg_id == tg_id))
            user = result.scalar_one_or_none()
            if user:
                user.lang = lang
                await session.commit()

    async def mark_trial_used(self, tg_id: int) -> None:
        async with self.session_factory() as session:
            result = await session.execute(select(User).where(User.tg_id == tg_id))
            user = result.scalar_one_or_none()
            if user:
                user.trial_used = True
                await session.commit()

    async def clear_discount(self, tg_id: int) -> None:
        async with self.session_factory() as session:
            result = await session.execute(select(User).where(User.tg_id == tg_id))
            user = result.scalar_one_or_none()
            if user:
                user.discount_percent = 0
                await session.commit()

    # ── Subscriptions ────────────────────────────────────────────────────────

    async def create_subscription(
        self,
        tg_id: int,
        plan: str,
        client_uuid: str,
        vless_link: str,
        expire_at: datetime,
        charge_id: Optional[str] = None,
    ) -> Subscription:
        async with self.session_factory() as session:
            sub = Subscription(
                tg_id=tg_id,
                plan=plan,
                client_uuid=client_uuid,
                vless_link=vless_link,
                expire_at=expire_at,
                charge_id=charge_id,
                is_active=True,
            )
            session.add(sub)
            await session.commit()
            await session.refresh(sub)
            return sub

    async def get_active_subscriptions(self, tg_id: int) -> List[Subscription]:
        async with self.session_factory() as session:
            result = await session.execute(
                select(Subscription)
                .where(Subscription.tg_id == tg_id)
                .where(Subscription.is_active == True)
                .where(Subscription.expire_at > datetime.utcnow())
                .order_by(Subscription.expire_at.desc())
            )
            return list(result.scalars().all())

    async def extend_latest_subscription(self, tg_id: int, extra_days: int) -> Optional[Subscription]:
        """Продлевает самую свежую активную подписку пользователя на extra_days."""
        async with self.session_factory() as session:
            result = await session.execute(
                select(Subscription)
                .where(Subscription.tg_id == tg_id)
                .where(Subscription.is_active == True)
                .where(Subscription.expire_at > datetime.utcnow())
                .order_by(Subscription.expire_at.desc())
            )
            sub = result.scalars().first()
            if sub:
                sub.expire_at = sub.expire_at + timedelta(days=extra_days)
                await session.commit()
                await session.refresh(sub)
                return sub
            return None

    async def deactivate_expired(self):
        async with self.session_factory() as session:
            result = await session.execute(
                select(Subscription)
                .where(Subscription.is_active == True)
                .where(Subscription.expire_at <= datetime.utcnow())
            )
            expired = list(result.scalars().all())
            for sub in expired:
                sub.is_active = False
            await session.commit()
            return expired

    # ── Referrals ────────────────────────────────────────────────────────────

    async def claim_referral_reward(self, payer_tg_id: int, reward_days: int = 7) -> Optional[int]:
        """
        Если оплативший пользователь был приглашён и награда ещё не выдавалась —
        отмечает награду выданной, добавляет дни пригласившему и возвращает tg_id пригласившего.
        """
        async with self.session_factory() as session:
            res = await session.execute(select(User).where(User.tg_id == payer_tg_id))
            payer = res.scalar_one_or_none()
            if not payer or not payer.referred_by or payer.referral_rewarded:
                return None

            referrer_id = payer.referred_by
            payer.referral_rewarded = True

            ref_res = await session.execute(select(User).where(User.tg_id == referrer_id))
            referrer = ref_res.scalar_one_or_none()
            if referrer:
                referrer.bonus_days_earned = (referrer.bonus_days_earned or 0) + reward_days

            await session.commit()
            return referrer_id

    # ── Promo Codes ──────────────────────────────────────────────────────────

    async def create_promo(self, code: str, reward_type: str, value: int, max_uses: int = 100) -> PromoCode:
        code = code.strip().upper()
        async with self.session_factory() as session:
            res = await session.execute(select(PromoCode).where(PromoCode.code == code))
            existing = res.scalar_one_or_none()
            if existing:
                existing.reward_type = reward_type
                existing.value = value
                existing.max_uses = max_uses
                existing.is_active = True
                promo = existing
            else:
                promo = PromoCode(
                    code=code,
                    reward_type=reward_type,
                    value=value,
                    max_uses=max_uses,
                    is_active=True,
                )
                session.add(promo)
            await session.commit()
            await session.refresh(promo)
            return promo

    async def list_promos(self) -> List[PromoCode]:
        async with self.session_factory() as session:
            res = await session.execute(select(PromoCode).order_by(PromoCode.id.desc()))
            return list(res.scalars().all())

    async def redeem_promo(self, tg_id: int, code: str) -> Tuple[bool, str, Optional[PromoCode]]:
        """
        Проверяет и активирует промокод.
        Возвращает: (success, reason_key, promo_obj)
        """
        code = code.strip().upper()
        async with self.session_factory() as session:
            res = await session.execute(
                select(PromoCode)
                .where(PromoCode.code == code)
                .where(PromoCode.is_active == True)
            )
            promo = res.scalar_one_or_none()
            if not promo or promo.used_count >= promo.max_uses:
                return False, "promo_not_found", None

            use_res = await session.execute(
                select(PromoUse)
                .where(PromoUse.tg_id == tg_id)
                .where(PromoUse.code == code)
            )
            if use_res.scalar_one_or_none():
                return False, "promo_already_used", promo

            promo.used_count += 1
            session.add(PromoUse(tg_id=tg_id, code=code))

            if promo.reward_type == "discount":
                u_res = await session.execute(select(User).where(User.tg_id == tg_id))
                user = u_res.scalar_one_or_none()
                if user:
                    user.discount_percent = max(user.discount_percent or 0, promo.value)

            await session.commit()
            await session.refresh(promo)
            return True, "ok", promo

    # ── Stats ────────────────────────────────────────────────────────────────

    async def get_stats(self) -> dict:
        async with self.session_factory() as session:
            total_users = (await session.execute(func.count(User.id))).scalar() or 0
            total_subs = (await session.execute(func.count(Subscription.id))).scalar() or 0
            active_subs = (
                await session.execute(
                    select(func.count(Subscription.id))
                    .where(Subscription.is_active == True)
                    .where(Subscription.expire_at > datetime.utcnow())
                )
            ).scalar() or 0
            return {
                "total_users": total_users,
                "total_subs": total_subs,
                "active_subs": active_subs,
            }

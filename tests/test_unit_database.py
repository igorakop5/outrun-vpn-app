"""Unit-тесты слоя базы данных SQLite (db/database.py)."""

from __future__ import annotations

from datetime import datetime, timedelta

import pytest


@pytest.mark.asyncio
async def test_init_creates_default_promos(db):
    promos = await db.list_promos()
    codes = {p.code for p in promos}
    assert {"OUTRUN3", "CYBER20"}.issubset(codes)


@pytest.mark.asyncio
async def test_upsert_user_and_update_profile(db):
    user, is_new, ref_applied = await db.upsert_user(101, "alice", "Alice A", default_lang="ru")
    assert is_new is True
    assert ref_applied is False
    assert user.lang == "ru"

    updated, is_new2, _ = await db.upsert_user(101, "alice_new", "Alice B", default_lang="en")
    assert is_new2 is False
    assert updated.username == "alice_new"
    assert updated.full_name == "Alice B"
    assert updated.lang == "ru"


@pytest.mark.asyncio
async def test_referral_discount_and_reward_claim(db):
    await db.upsert_user(200, "inviter", "Inviter")
    friend, is_new, ref_applied = await db.upsert_user(201, "friend", "Friend", referred_by=200)
    assert is_new is True
    assert ref_applied is True
    assert friend.discount_percent == 15

    # Самореферал не допускается
    self_ref, _, self_applied = await db.upsert_user(202, "self", "Self", referred_by=202)
    assert self_applied is False
    assert self_ref.discount_percent == 0

    # Награда пригласившему начисляется ровно 1 раз
    referrer_id = await db.claim_referral_reward(201, reward_days=7)
    assert referrer_id == 200
    assert await db.claim_referral_reward(201, reward_days=7) is None

    inviter = await db.get_user(200)
    assert inviter.referrals_count == 1
    assert inviter.bonus_days_earned == 7


@pytest.mark.asyncio
async def test_subscriptions_lifecycle_extend_and_expire(db):
    await db.upsert_user(300, "bob", "Bob")
    now = datetime.utcnow()

    active = await db.create_subscription(300, "1m", "uuid-active", "vless://active", now + timedelta(days=10))
    await db.create_subscription(300, "trial", "uuid-old", "vless://old", now - timedelta(hours=1))

    active_list = await db.get_active_subscriptions(300)
    assert len(active_list) == 1
    assert active_list[0].client_uuid == "uuid-active"

    extended = await db.extend_latest_subscription(300, extra_days=7)
    assert extended is not None
    assert extended.expire_at > active.expire_at + timedelta(days=6)

    expired = await db.deactivate_expired()
    assert [s.client_uuid for s in expired] == ["uuid-old"]
    assert await db.deactivate_expired() == []


@pytest.mark.asyncio
async def test_promo_create_redeem_limits_and_stats(db):
    await db.upsert_user(400, "u1", "User 1")
    await db.upsert_user(401, "u2", "User 2")

    p_days = await db.create_promo("test7", "days", 7, max_uses=2)
    assert p_days.code == "TEST7"

    ok, reason, promo = await db.redeem_promo(400, "test7")
    assert ok is True and reason == "ok" and promo.value == 7

    # Повторное использование тем же пользователем запрещено
    ok2, reason2, _ = await db.redeem_promo(400, "TEST7")
    assert ok2 is False and reason2 == "promo_already_used"

    # Второй пользователь использует последний слот, после чего промокод исчерпан
    ok_second, _, _ = await db.redeem_promo(401, "TEST7")
    assert ok_second is True
    await db.upsert_user(402, "u3", "User 3")
    ok3, reason3, _ = await db.redeem_promo(402, "TEST7")
    assert ok3 is False and reason3 == "promo_not_found"

    # Обновление существующего промокода
    updated = await db.create_promo("TEST7", "days", 14, max_uses=5)
    assert updated.value == 14 and updated.max_uses == 5

    # Промокод на скидку обновляет discount_percent
    await db.create_promo("SALE30", "discount", 30, max_uses=10)
    ok4, _, _ = await db.redeem_promo(401, "SALE30")
    assert ok4 is True
    assert (await db.get_user(401)).discount_percent == 30

    await db.clear_discount(401)
    assert (await db.get_user(401)).discount_percent == 0

    await db.mark_trial_used(400)
    assert (await db.get_user(400)).trial_used is True

    stats = await db.get_stats()
    assert stats["total_users"] == 3

"""Unit-тесты слоя базы данных SQLite (db/database.py)."""

from __future__ import annotations

from datetime import datetime, timedelta

import pytest


# Блок 1: Проверка автоматического создания стартовых промокодов при инициализации БД
@pytest.mark.asyncio
async def test_init_creates_default_promos(db):
    print("\n[UNIT БД] Тестируем инициализацию SQLite и создание стартовых промокодов OUTRUN3 / CYBER20...")
    promos = await db.list_promos()
    codes = {p.code for p in promos}
    assert {"OUTRUN3", "CYBER20"}.issubset(codes)
    print(f"[UNIT БД] OK: найдены стартовые промокоды {sorted(codes)}")


# Блок 2: Проверка регистрации нового пользователя и обновления профиля при повторном входе
@pytest.mark.asyncio
async def test_upsert_user_and_update_profile(db):
    print("\n[UNIT БД] Тестируем upsert_user(): первичную регистрацию и обновление username/full_name...")
    # Arrange & Act: создаём пользователя впервые
    user, is_new, ref_applied = await db.upsert_user(101, "alice", "Alice A", default_lang="ru")
    assert is_new is True
    assert ref_applied is False
    assert user.lang == "ru"

    # Act & Assert: обновляем существующего пользователя (язык должен сохраниться)
    updated, is_new2, _ = await db.upsert_user(101, "alice_new", "Alice B", default_lang="en")
    assert is_new2 is False
    assert updated.username == "alice_new"
    assert updated.full_name == "Alice B"
    assert updated.lang == "ru"
    print("[UNIT БД] OK: регистрация и обновление пользователя работают корректно")


# Блок 3: Проверка реферальной системы (скидка -15% другу, защита от самореферала, +7 дней пригласившему)
@pytest.mark.asyncio
async def test_referral_discount_and_reward_claim(db):
    print("\n[UNIT БД] Тестируем реферальную систему: скидка -15%, запрет самореферала и однократную награду +7 дн...")
    # Arrange: регистрируем пригласившего и друга по его ссылке
    await db.upsert_user(200, "inviter", "Inviter")
    friend, is_new, ref_applied = await db.upsert_user(201, "friend", "Friend", referred_by=200)
    assert is_new is True
    assert ref_applied is True
    assert friend.discount_percent == 15

    # Проверка защиты от самореферала (пользователь указывает собственный tg_id)
    self_ref, _, self_applied = await db.upsert_user(202, "self", "Self", referred_by=202)
    assert self_applied is False
    assert self_ref.discount_percent == 0

    # Награда пригласившему начисляется ровно 1 раз после первой оплаты друга
    referrer_id = await db.claim_referral_reward(201, reward_days=7)
    assert referrer_id == 200
    assert await db.claim_referral_reward(201, reward_days=7) is None

    inviter = await db.get_user(200)
    assert inviter.referrals_count == 1
    assert inviter.bonus_days_earned == 7
    print("[UNIT БД] OK: реферальные начисления и защита от повторной выдачи подтверждены")


# Блок 4: Проверка полного жизненного цикла подписок (создание, выборка активных, продление, деактивация)
@pytest.mark.asyncio
async def test_subscriptions_lifecycle_extend_and_expire(db):
    print("\n[UNIT БД] Тестируем жизненный цикл подписок: активная, продление +7 дн. и деактивация просроченной...")
    await db.upsert_user(300, "bob", "Bob")
    now = datetime.utcnow()

    # Arrange: создаём 1 активную и 1 просроченную подписку
    active = await db.create_subscription(300, "1m", "uuid-active", "vless://active", now + timedelta(days=10))
    await db.create_subscription(300, "trial", "uuid-old", "vless://old", now - timedelta(hours=1))

    # Act & Assert: активной должна считаться только первая подписка
    active_list = await db.get_active_subscriptions(300)
    assert len(active_list) == 1
    assert active_list[0].client_uuid == "uuid-active"

    # Продлеваем свежую подписку на 7 дней
    extended = await db.extend_latest_subscription(300, extra_days=7)
    assert extended is not None
    assert extended.expire_at > active.expire_at + timedelta(days=6)

    # Деактивируем просроченные подписки; повторный вызов должен вернуть пустой список
    expired = await db.deactivate_expired()
    assert [s.client_uuid for s in expired] == ["uuid-old"]
    assert await db.deactivate_expired() == []
    print("[UNIT БД] OK: подписки корректно фильтруются, продлеваются и деактивируются")


# Блок 5: Проверка создания, погашения, лимитов промокодов, триала и сбора статистики БД
@pytest.mark.asyncio
async def test_promo_create_redeem_limits_and_stats(db):
    print("\n[UNIT БД] Тестируем промокоды (дни/скидка/лимиты/повтор), флаг trial_used и get_stats()...")
    await db.upsert_user(400, "u1", "User 1")
    await db.upsert_user(401, "u2", "User 2")

    # Создаём промокод с лимитом 2 активации
    p_days = await db.create_promo("test7", "days", 7, max_uses=2)
    assert p_days.code == "TEST7"

    ok, reason, promo = await db.redeem_promo(400, "test7")
    assert ok is True and reason == "ok" and promo.value == 7

    # Повторное использование тем же пользователем запрещено
    ok2, reason2, _ = await db.redeem_promo(400, "TEST7")
    assert ok2 is False and reason2 == "promo_already_used"

    # Второй пользователь забирает последний слот, после чего для третьего промокод исчерпан
    ok_second, _, _ = await db.redeem_promo(401, "TEST7")
    assert ok_second is True
    await db.upsert_user(402, "u3", "User 3")
    ok3, reason3, _ = await db.redeem_promo(402, "TEST7")
    assert ok3 is False and reason3 == "promo_not_found"

    # Обновляем существующий промокод новыми параметрами
    updated = await db.create_promo("TEST7", "days", 14, max_uses=5)
    assert updated.value == 14 and updated.max_uses == 5

    # Промокод на скидку устанавливает discount_percent и затем очищается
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
    print(f"[UNIT БД] OK: статистика БД = {stats}")

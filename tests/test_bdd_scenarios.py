"""BDD-тесты (pytest-bdd) для ключевых бизнес-сценариев Outrun VPN Bot."""

from __future__ import annotations

import asyncio
from datetime import datetime, timedelta
from pathlib import Path

import pytest
from pytest_bdd import given, parsers, scenarios, then, when

from api.singbox_client import SingBoxClient
from db.database import Database

# Блок 1: Связываем Python-реализацию шагов с Gherkin-сценариями из файла vpn_bot.feature
scenarios(str(Path(__file__).resolve().parent / "features" / "vpn_bot.feature"))


def _run(coro):
    return asyncio.run(coro)


# Блок 2: Контекст BDD-сценария с изолированной БД SQLite и клиентом SingBoxClient
class BddContext:
    def __init__(self, tmp_path: Path):
        self.db = Database(f"sqlite+aiosqlite:///{(tmp_path / 'bdd.db').as_posix()}")
        _run(self.db.init())
        self.client = SingBoxClient(public_host="185.228.72.92", mock_mode=True)
        self.issued_link: str | None = None

    def close(self):
        _run(self.db.engine.dispose())


@pytest.fixture
def bdd_ctx(tmp_path: Path):
    ctx = BddContext(tmp_path)
    yield ctx
    ctx.close()


# Блок 3: Шаги «Допустим» (подготовка исходного состояния)
@given(parsers.parse("пользователь с tg_id {tg_id:d} зарегистрирован в системе"))
def step_register_user(bdd_ctx: BddContext, tg_id: int):
    print(f"\n[BDD] Допустим пользователь tg_id={tg_id} зарегистрирован в БД")
    _run(bdd_ctx.db.upsert_user(tg_id, f"user_{tg_id}", f"User {tg_id}"))


@given(parsers.parse('создан промокод "{code}" на скидку {val:d} процентов с лимитом {limit:d}'))
def step_create_discount_promo(bdd_ctx: BddContext, code: str, val: int, limit: int):
    print(f"\n[BDD] Допустим создан промокод {code} (-{val}%, лимит {limit})")
    _run(bdd_ctx.db.create_promo(code, "discount", val, max_uses=limit))


# Блок 4: Шаги «Когда» (выполнение действий пользователя)
@when("пользователь активирует бесплатный триал на 3 дня")
def step_activate_trial(bdd_ctx: BddContext):
    print("[BDD] Когда пользователь активирует бесплатный 3-дневный триал")
    user = _run(bdd_ctx.db.get_user(7001))
    assert not user.trial_used
    link = _run(bdd_ctx.client.add_client(1, "uuid-bdd-trial", "tg_7001_trial", 0))
    _run(bdd_ctx.db.mark_trial_used(7001))
    _run(
        bdd_ctx.db.create_subscription(
            7001, "trial", "uuid-bdd-trial", link, datetime.utcnow() + timedelta(days=3)
        )
    )
    bdd_ctx.issued_link = link


@when(parsers.parse('пользователь с tg_id {tg_id:d} применяет промокод "{code}"'))
def step_redeem_promo(bdd_ctx: BddContext, tg_id: int, code: str):
    print(f"[BDD] Когда пользователь {tg_id} применяет промокод {code}")
    ok, _, _ = _run(bdd_ctx.db.redeem_promo(tg_id, code))
    assert ok is True


@when(parsers.parse("пользователь с tg_id {tg_id:d} регистрируется по реферальной ссылке от {ref_id:d}"))
def step_register_by_referral(bdd_ctx: BddContext, tg_id: int, ref_id: int):
    print(f"[BDD] Когда пользователь {tg_id} регистрируется по реферальной ссылке от {ref_id}")
    _, _, applied = _run(bdd_ctx.db.upsert_user(tg_id, f"u{tg_id}", f"User {tg_id}", referred_by=ref_id))
    assert applied is True


# Блок 5: Шаги «Тогда / И» (проверка ожидаемого результата)
@then("ему выдаётся активный VLESS-ключ")
def step_check_vless_issued(bdd_ctx: BddContext):
    assert bdd_ctx.issued_link and bdd_ctx.issued_link.startswith("vless://")
    subs = _run(bdd_ctx.db.get_active_subscriptions(7001))
    assert len(subs) == 1
    print("[BDD] Тогда выдан активный VLESS-ключ и сохранён в подписках")


@then("повторная попытка активировать триал отклоняется")
def step_check_trial_blocked(bdd_ctx: BddContext):
    user = _run(bdd_ctx.db.get_user(7001))
    assert user.trial_used is True
    print("[BDD] И повторная попытка триала заблокирована (trial_used=True)")


@then(parsers.parse("скидка пользователя становится {val:d} процентов"))
def step_check_discount(bdd_ctx: BddContext, val: int):
    user = _run(bdd_ctx.db.get_user(7002))
    assert user.discount_percent == val
    print(f"[BDD] Тогда скидка пользователя 7002 стала {val}%")


@then(parsers.parse('пользователь с tg_id {tg_id:d} не может применить промокод "{code}"'))
def step_check_limit_exhausted(bdd_ctx: BddContext, tg_id: int, code: str):
    _run(bdd_ctx.db.upsert_user(tg_id, f"user_{tg_id}", f"User {tg_id}"))
    ok, reason, _ = _run(bdd_ctx.db.redeem_promo(tg_id, code))
    assert ok is False and reason == "promo_not_found"
    print(f"[BDD] И пользователь {tg_id} получил отказ ({reason}) из-за исчерпания лимита")


@then(parsers.parse("у пользователя {tg_id:d} активируется скидка {val:d} процентов"))
def step_check_referral_discount(bdd_ctx: BddContext, tg_id: int, val: int):
    user = _run(bdd_ctx.db.get_user(tg_id))
    assert user.discount_percent == val
    print(f"[BDD] Тогда у приглашённого {tg_id} активировалась скидка {val}%")


@then(parsers.parse("после первой оплаты {payer_id:d} пригласивший {ref_id:d} получает {days:d} бонусных дней"))
def step_check_referral_reward(bdd_ctx: BddContext, payer_id: int, ref_id: int, days: int):
    rewarded = _run(bdd_ctx.db.claim_referral_reward(payer_id, reward_days=days))
    assert rewarded == ref_id
    inviter = _run(bdd_ctx.db.get_user(ref_id))
    assert inviter.bonus_days_earned == days
    print(f"[BDD] И пригласивший {ref_id} получил +{days} бонусных дней")

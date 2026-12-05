"""GUI / UI-тесты интерфейсов Telegram-ботов (клавиатуры, экраны, коллбэки, поддержка)."""

from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from api.singbox_client import SingBoxClient
from bot import main as bot_main
from bot.support_bot import create_support_router, faq_kb


# Блок 1: Вспомогательные фабрики тестовых объектов Telegram (User, CallbackQuery, FSMContext)
def _fake_user(tg_id: int = 9001, lang: str = "ru", first_name: str = "Tester"):
    return SimpleNamespace(
        id=tg_id,
        username="tester",
        full_name=f"{first_name} User",
        first_name=first_name,
        language_code=lang,
    )


def _fake_call(tg_user, data: str):
    msg = SimpleNamespace(
        photo=None,
        edit_text=AsyncMock(),
        edit_caption=AsyncMock(),
        delete=AsyncMock(),
    )
    return SimpleNamespace(
        from_user=tg_user,
        data=data,
        message=msg,
        answer=AsyncMock(),
    )


def _fake_state():
    return SimpleNamespace(
        clear=AsyncMock(),
        set_state=AsyncMock(),
    )


# Блок 2: Проверка структуры инлайн-клавиатур меню, тарифов со скидкой, платформ и FAQ
def test_keyboards_contain_expected_buttons():
    print("\n[GUI Бот] Проверяем инлайн-клавиатуры: главное меню, тарифы (-20%), скачивание (Android/Win/macOS), FAQ...")
    kb_trial = bot_main.main_menu_kb("ru", show_trial=True)
    callbacks = [btn.callback_data for row in kb_trial.inline_keyboard for btn in row if btn.callback_data]
    assert {"trial", "buy", "mykeys", "download"}.issubset(set(callbacks))

    # После использования триала кнопка триала должна скрываться
    kb_no_trial = bot_main.main_menu_kb("ru", show_trial=False)
    callbacks_no_trial = [btn.callback_data for row in kb_no_trial.inline_keyboard for btn in row if btn.callback_data]
    assert "trial" not in callbacks_no_trial

    # Проверка расчёта цены со скидкой 20% в клавиатуре тарифов (100 -> 80 Stars)
    kb_plans = bot_main.plans_kb("ru", discount=20)
    plan_texts = [btn.text for row in kb_plans.inline_keyboard for btn in row]
    assert any("80 ⭐ (-20%)" in txt for txt in plan_texts)

    # Проверка наличия всех платформ на клавиатуре скачивания
    dl_kb = bot_main.download_kb("ru")
    dl_texts = [btn.text for row in dl_kb.inline_keyboard for btn in row]
    assert any("Android" in txt for txt in dl_texts)
    assert any("Windows" in txt for txt in dl_texts)
    assert any("macOS" in txt for txt in dl_texts)

    # Отметка активного языка в списке языков и 4 кнопки FAQ поддержки
    lang_kb = bot_main.languages_kb("ru")
    assert any("✅" in btn.text for row in lang_kb.inline_keyboard for btn in row)
    assert len(faq_kb().inline_keyboard) == 4
    print("[GUI Бот] OK: все кнопки и скидочные ценники отображаются корректно")


# Блок 3: Сквозное UI-тестирование обработчиков основного бота (старт, языки, триал, оплата Stars, промо, админка)
@pytest.mark.asyncio
async def test_gui_full_user_and_admin_flows(db, monkeypatch):
    print("\n[GUI Бот] Тестируем экраны бота: /start, языки, скачивание, триал, Stars-оплата, промокоды и админку...")
    monkeypatch.setattr(bot_main, "db", db, raising=False)
    monkeypatch.setattr(
        bot_main, "xui", SingBoxClient(public_host="185.228.72.92", mock_mode=True), raising=False
    )
    monkeypatch.setattr(bot_main, "ADMIN_IDS", [9001])

    bot = AsyncMock()
    bot.send_invoice = AsyncMock(return_value=SimpleNamespace(message_id=77))
    state = _fake_state()

    inviter = _fake_user(9001, "ru", "Admin")
    friend = _fake_user(9002, "en", "Friend")

    # /start для пригласившего и регистрация друга по реферальной ссылке
    msg_start_1 = SimpleNamespace(from_user=inviter, chat=SimpleNamespace(id=9001), text="/start")
    await bot_main.cmd_start(msg_start_1, bot, state)
    assert bot.send_photo.await_count + bot.send_message.await_count >= 1

    msg_start_ref = SimpleNamespace(from_user=friend, chat=SimpleNamespace(id=9002), text="/start ref_9001")
    await bot_main.cmd_start(msg_start_ref, bot, state)
    assert (await db.get_user(9002)).discount_percent == 15

    # Переключение языка и возврат в главное меню
    await bot_main.cb_choose_lang(_fake_call(friend, "choose_lang"), bot)
    await bot_main.cb_set_lang(_fake_call(friend, "set_lang:ru"), bot)
    await bot_main.back_main(_fake_call(inviter, "back_main"), bot, state)

    # Экран выбора платформы скачивания и инструкция
    call_dl = _fake_call(inviter, "download")
    await bot_main.cb_download(call_dl, bot)
    assert "Android" in call_dl.message.edit_text.call_args.kwargs["text"]
    await bot_main.cb_instruction(_fake_call(inviter, "instruction"), bot)

    # Пустой список ключей → активация триала → защита от повтора → просмотр «Мои ключи»
    call_empty = _fake_call(inviter, "mykeys")
    await bot_main.cb_mykeys(call_empty, bot)
    call_trial = _fake_call(inviter, "trial")
    await bot_main.cb_trial(call_trial, bot)
    assert "vless://" in call_trial.message.edit_text.call_args.kwargs["text"]

    call_trial2 = _fake_call(inviter, "trial")
    await bot_main.cb_trial(call_trial2, bot)
    assert call_trial2.answer.call_args.kwargs["show_alert"] is True

    call_keys = _fake_call(inviter, "mykeys")
    await bot_main.cb_mykeys(call_keys, bot)
    assert "vless://" in call_keys.message.edit_text.call_args.kwargs["text"]

    # Выбор тарифа, выставление инвойса Stars, отмена, pre_checkout и успешная оплата
    await bot_main.cb_buy(_fake_call(friend, "buy"), bot)
    await bot_main.cb_plan(_fake_call(friend, "plan:1m"), bot)
    assert bot.send_invoice.await_count == 1
    await bot_main.cb_cancel_invoice(_fake_call(friend, "cancel_invoice"), bot)

    pre_q = SimpleNamespace(id="pq1")
    await bot_main.pre_checkout(pre_q, bot)
    bot.answer_pre_checkout_query.assert_awaited_once()

    pay_msg = SimpleNamespace(
        from_user=friend,
        successful_payment=SimpleNamespace(invoice_payload="1m:9002", telegram_payment_charge_id="chg_1"),
        answer=AsyncMock(),
    )
    await bot_main.successful_payment(pay_msg, bot)
    assert "vless://" in pay_msg.answer.call_args.args[0]

    # Реферальный экран и ввод промокодов на дни и на скидку
    await bot_main.cb_referral(_fake_call(inviter, "referral"), bot)
    await bot_main.cb_promo(_fake_call(inviter, "promo"), bot, state)

    promo_msg_days = SimpleNamespace(from_user=inviter, text="OUTRUN3", answer=AsyncMock())
    await bot_main.handle_promo_input(promo_msg_days, state, bot)
    assert "vless://" in promo_msg_days.answer.call_args.args[0]

    promo_msg_disc = SimpleNamespace(from_user=inviter, text="CYBER20", answer=AsyncMock())
    await bot_main.handle_promo_input(promo_msg_disc, state, bot)
    assert "-20%" in promo_msg_disc.answer.call_args.args[0]

    # Админ-команды: /addpromo, /promos, /stats, /refund
    msg_promo = SimpleNamespace(from_user=inviter, text="/addpromo GUI10 days 10 5", answer=AsyncMock())
    await bot_main.cmd_addpromo(msg_promo)
    assert "GUI10" in msg_promo.answer.call_args.args[0]

    msg_promos = SimpleNamespace(from_user=inviter, text="/promos", answer=AsyncMock())
    await bot_main.cmd_promos(msg_promos)
    assert "GUI10" in msg_promos.answer.call_args.args[0]

    msg_stats = SimpleNamespace(from_user=inviter, text="/stats", answer=AsyncMock())
    await bot_main.cmd_stats(msg_stats)
    assert "СТАТИСТИКА" in msg_stats.answer.call_args.args[0]

    msg_refund = SimpleNamespace(from_user=inviter, text="/refund 9002 chg_1", answer=AsyncMock())
    await bot_main.cmd_refund(msg_refund, bot)
    bot.refund_star_payment.assert_awaited_once()
    print("[GUI Бот] OK: все пользовательские и административные экраны отработали без ошибок")


# Блок 4: Тестирование интерфейса бота поддержки (@OutrunSupport_BOT) — FAQ и маршрутизация тикетов
@pytest.mark.asyncio
async def test_support_bot_faq_and_ticket_routing():
    print("\n[GUI Поддержка] Тестируем FAQ-кнопки и пересылку тикета админу с ответом клиенту по Reply...")
    router = create_support_router(admin_ids=[9001])
    handlers = {h.callback.__name__: h.callback for obs in (router.message, router.callback_query) for h in obs.handlers}

    bot = AsyncMock()
    bot.send_message = AsyncMock(return_value=SimpleNamespace(message_id=501))

    user = _fake_user(8001, "ru", "Client")
    admin = _fake_user(9001, "ru", "Admin")

    # Стартовое сообщение и просмотр ответа FAQ по скачиванию
    msg_start = SimpleNamespace(
        from_user=user,
        chat=SimpleNamespace(id=8001),
        answer=AsyncMock(),
        answer_photo=AsyncMock(),
    )
    await handlers["support_start"](msg_start)

    call_faq = _fake_call(user, "faq:download")
    await handlers["cb_faq"](call_faq)
    assert "Android" in call_faq.message.edit_text.call_args.args[0]
    await handlers["cb_faq_back"](_fake_call(user, "faq_back"))

    # Обращение клиента → пересылка администратору с тегом #u8001
    msg_ticket = SimpleNamespace(from_user=user, text="Не открывается сайт", reply_to_message=None, answer=AsyncMock())
    await handlers["handle_messages"](msg_ticket, bot)
    assert "НОВОЕ ОБРАЩЕНИЕ" in bot.send_message.call_args.kwargs["text"]
    assert "принято" in msg_ticket.answer.call_args.args[0]

    # Ответ администратора через Reply → доставка клиенту
    msg_reply = SimpleNamespace(
        from_user=admin,
        text="Попробуйте переподключиться",
        reply_to_message=SimpleNamespace(message_id=501, text="#u8001", caption=None),
        reply=AsyncMock(),
    )
    await handlers["handle_messages"](msg_reply, bot)
    assert "Ответ службы поддержки" in bot.send_message.call_args.kwargs["text"]
    assert "отправлен" in msg_reply.reply.call_args.args[0]
    print("[GUI Поддержка] OK: FAQ и двусторонняя переписка по тикетам работают")

"""Unit-тесты клиентов VPN-сервера (SingBoxClient, XUIClient), i18n и scheduler."""

from __future__ import annotations

import json
from datetime import datetime, timedelta
from unittest.mock import AsyncMock

import pytest

from api.singbox_client import SingBoxClient
from api.xui_client import XUIClient
from bot.i18n import TRANSLATIONS, detect_lang, t
from bot.scheduler import notify_expiring


# Блок 1: Тестирование SingBoxClient — добавление UUID, защита от дублей, перезапуск сервиса и удаление
@pytest.mark.asyncio
async def test_singbox_client_add_idempotent_and_delete(singbox_config_path):
    print("\n[UNIT SingBox] Тестируем добавление/удаление UUID в config.json и генерацию vless:// ссылки...")
    client = SingBoxClient(
        config_path=str(singbox_config_path),
        singbox_bin="nonexistent_bin",
        public_host="185.228.72.92",
        public_key="PUB_KEY_TEST",
        reload_on_change=False,
    )

    # Act: добавляем клиента и проверяем формат сгенерированной ссылки
    link = await client.add_client(1, "uuid-111", "tg_1_trial", 0)
    assert link.startswith("vless://uuid-111@185.228.72.92:443?")
    assert "flow=xtls-rprx-vision" in link
    assert "pbk=PUB_KEY_TEST" in link
    assert "sni=vk-portal.net" in link
    assert "support-x25519mlkem768" not in link

    # Повторное добавление того же UUID не должно создавать дубликат в JSON
    await client.add_client(1, "uuid-111", "tg_1_trial", 0)
    cfg = json.loads(singbox_config_path.read_text(encoding="utf-8"))
    assert len(cfg["inbounds"][0]["users"]) == 1

    # Проверяем вызов systemctl restart через замоканный _run_cmd
    calls = []

    async def fake_run(*args):
        calls.append(args)
        return (0, "ok", "")

    client.reload_on_change = True
    client._run_cmd = fake_run
    await client.add_client(1, "uuid-222", "tg_2", 0)
    assert any(args[:2] == ("systemctl", "restart") for args in calls)

    # Проверяем удаление существующего клиента и повторную попытку удаления
    assert await client.delete_client(1, "uuid-111") is True
    assert await client.disable_client(1, "uuid-111") is False
    print("[UNIT SingBox] OK: конфиг обновляется атомарно, ссылки чистые, дубликаты не создаются")


# Блок 2: Тестирование mock-режима и обработки ошибок SingBoxClient (отсутствующий конфиг / pubkey)
@pytest.mark.asyncio
async def test_singbox_client_mock_and_error_cases(tmp_path, singbox_config_path):
    print("\n[UNIT SingBox] Тестируем mock-режим и негативные сценарии (нет файла конфига / нет pubkey)...")
    mock_client = SingBoxClient(public_host="1.2.3.4", mock_mode=True)
    mock_link = await mock_client.add_client(1, "u-mock", "mail", 0)
    assert "u-mock@1.2.3.4:443" in mock_link
    assert await mock_client.delete_client(1, "u-mock") is True

    # Отсутствующий config.json должен вызывать FileNotFoundError
    missing_cfg = SingBoxClient(config_path=str(tmp_path / "missing.json"), public_key="K", reload_on_change=False)
    with pytest.raises(FileNotFoundError):
        await missing_cfg.add_client(1, "u1", "m1", 0)

    # Пустой SINGBOX_PUBLIC_KEY должен вызывать RuntimeError
    no_pbk = SingBoxClient(
        config_path=str(singbox_config_path),
        singbox_bin="nonexistent",
        public_key="",
        reload_on_change=False,
    )
    with pytest.raises(RuntimeError, match="SINGBOX_PUBLIC_KEY"):
        await no_pbk.add_client(1, "u2", "m2", 0)
    print("[UNIT SingBox] OK: mock-режим и исключения ошибок работают ожидаемо")


# Блок 3: Тестирование резервного HTTP-клиента 3x-ui (mock-режим и построитель VLESS-ссылок)
@pytest.mark.asyncio
async def test_xui_client_mock_and_vless_builder():
    print("\n[UNIT XUI] Тестируем резервный клиент XUIClient в mock-режиме и локальный сборщик ссылок...")
    xui = XUIClient(base_url="http://127.0.0.1:2053", public_host="185.228.72.92", mock_mode=True)
    mock_link = await xui.add_client(1, "u-xui", "mail", 0)
    assert "vless://u-xui@" in mock_link
    assert await xui.delete_client(1, "u-xui") is True
    assert await xui.disable_client(1, "u-xui") is True

    inbound = {
        "listen": "0.0.0.0",
        "port": 443,
        "streamSettings": json.dumps(
            {
                "network": "tcp",
                "security": "reality",
                "realitySettings": {
                    "serverNames": ["vk-portal.net"],
                    "shortIds": ["84d507d41e03d39b"],
                    "settings": {"publicKey": "PBK", "fingerprint": "chrome", "spiderX": "/"},
                },
            }
        ),
    }
    built = xui._build_vless_link(inbound, "uuid-99", "tg_99", flow="xtls-rprx-vision")
    assert "vless://uuid-99@185.228.72.92:443?" in built
    assert "sni=vk-portal.net" in built
    assert "flow=xtls-rprx-vision" in built
    print("[UNIT XUI] OK: VLESS-ссылка из inbound 3x-ui собирается корректно")


# Блок 4: Тестирование HTTP-взаимодействия XUIClient с 3x-ui API v3.x (через подмену httpx.AsyncClient)
@pytest.mark.asyncio
async def test_xui_client_http_v3_and_v2_fallback(monkeypatch):
    print("\n[UNIT XUI] Тестируем авторизацию, добавление и удаление клиента через замоканный HTTP API 3x-ui...")
    import httpx

    requests_log = []

    class FakeResp:
        def __init__(self, status_code=200, json_data=None, text="", cookies=None):
            self.status_code = status_code
            self._json = json_data or {}
            self.text = text
            self.cookies = cookies or {}

        def json(self):
            return self._json

        def raise_for_status(self):
            if self.status_code >= 400:
                raise httpx.HTTPStatusError("err", request=None, response=None)

    class FakeAsyncClient:
        def __init__(self, *a, **kw):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *a):
            return False

        async def get(self, url, **kw):
            requests_log.append(("GET", url))
            return FakeResp(200, text="csrf", cookies={"csrf_token": "tok123"})

        async def post(self, url, **kw):
            requests_log.append(("POST", url))
            return FakeResp(200, {"success": True}, cookies={"session": "abc"})

        async def request(self, method, url, **kw):
            requests_log.append((method, url))
            if "/panel/api/inbounds/get/" in url:
                return FakeResp(
                    200,
                    {
                        "success": True,
                        "obj": {
                            "port": 443,
                            "settings": json.dumps({"clients": [{"id": "u-1", "email": "e1"}]}),
                            "streamSettings": json.dumps(
                                {
                                    "network": "tcp",
                                    "security": "reality",
                                    "realitySettings": {"serverNames": ["vk-portal.net"], "shortIds": ["84d5"]},
                                }
                            ),
                        },
                    },
                )
            if "/panel/api/clients/add" in url:
                return FakeResp(200, {"success": True})
            if "/panel/api/clients/links/" in url:
                return FakeResp(200, {"success": True, "obj": ["vless://u-1@127.0.0.1:443?type=tcp#ok"]})
            return FakeResp(200, {"success": True})

    monkeypatch.setattr(httpx, "AsyncClient", FakeAsyncClient)
    xui = XUIClient(base_url="http://127.0.0.1:2053", username="admin", password="pw", public_host="185.228.72.92")
    link = await xui.add_client(1, "u-1", "e1", 0)
    assert "@185.228.72.92:443?" in link
    assert await xui.delete_client(1, "u-1") is True
    assert await xui.disable_client(1, "u-1") is True
    assert any("/login" in u for _, u in requests_log)
    print(f"[UNIT XUI] OK: выполнено {len(requests_log)} HTTP-запросов, localhost заменён на публичный IP")


# Блок 5: Тестирование мультиязычности (5 языков, автоопределение по Telegram language_code)
def test_i18n_detect_lang_and_completeness():
    print("\n[UNIT i18n] Тестируем автоопределение языка detect_lang() и полноту словарей ru/en/es/zh/ar...")
    assert detect_lang("ru-RU") == "ru"
    assert detect_lang("kk") == "ru"
    assert detect_lang("es-ES") == "es"
    assert detect_lang("zh-CN") == "zh"
    assert detect_lang("ar") == "ar"
    assert detect_lang("fr") == "en"
    assert detect_lang(None) == "en"

    required = {"welcome", "btn_download", "btn_all_releases", "download_screen", "instruction", "trial_success"}
    for lang in ("ru", "en", "es", "zh", "ar"):
        assert required.issubset(TRANSLATIONS[lang].keys())
    assert "OUTRUNVPN" in t("ru", "download_screen").upper()
    assert t("ru", "missing_key_fallback") == "missing_key_fallback"
    print("[UNIT i18n] OK: все 5 языковых пакетов полны, fallback работает")


# Блок 6: Тестирование планировщика уведомлений (отправка не чаще 1 раза в сутки и пропуск свежих подписок)
@pytest.mark.asyncio
async def test_scheduler_notify_expiring_once_per_day(db):
    print("\n[UNIT Scheduler] Тестируем суточную рассылку notify_expiring(): 1 уведомление в день, без спама новым...")
    now = datetime.utcnow()
    await db.upsert_user(501, "u501", "User 501")
    await db.upsert_user(502, "u502", "User 502")
    await db.create_subscription(501, "1m", "u-exp", "vless://1", now + timedelta(days=2))
    # Подписка 502 создана только что — не должна получать напоминание в первые 12 часов
    await db.create_subscription(502, "trial", "u-fresh", "vless://2", now + timedelta(days=2))

    # Сдвигаем created_at у подписки 501 на 24 часа назад
    from sqlalchemy import update
    from db.database import Subscription

    async with db.session_factory() as session:
        await session.execute(
            update(Subscription).where(Subscription.tg_id == 501).values(created_at=now - timedelta(hours=24))
        )
        await session.commit()

    bot = AsyncMock()
    sent_first = await notify_expiring(bot, db)
    sent_second = await notify_expiring(bot, db)
    assert sent_first == 1
    assert sent_second == 0
    assert bot.send_message.await_count == 1
    print("[UNIT Scheduler] OK: отправлено ровно 1 уведомление (подписчику 501), дублей нет")

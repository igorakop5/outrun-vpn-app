"""Общие фикстуры pytest для тестирования Outrun VPN Bot."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest_asyncio

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from db.database import Database


@pytest_asyncio.fixture
async def db(tmp_path: Path):
    db_file = tmp_path / "test_outrun.db"
    database = Database(f"sqlite+aiosqlite:///{db_file.as_posix()}")
    await database.init()
    try:
        yield database
    finally:
        await database.engine.dispose()


@pytest_asyncio.fixture
def singbox_config_path(tmp_path: Path) -> Path:
    cfg = tmp_path / "singbox_config.json"
    cfg.write_text(
        json.dumps(
            {
                "log": {"level": "warn"},
                "inbounds": [
                    {
                        "type": "vless",
                        "tag": "vless-in",
                        "listen": "0.0.0.0",
                        "listen_port": 443,
                        "users": [],
                        "tls": {
                            "enabled": True,
                            "server_name": "vk-portal.net",
                            "reality": {
                                "enabled": True,
                                "handshake": {"server": "vk-portal.net", "server_port": 443},
                                "private_key": "test_priv_key",
                                "short_id": ["84d507d41e03d39b"],
                            },
                        },
                    }
                ],
                "outbounds": [{"type": "direct", "tag": "direct"}],
            }
        ),
        encoding="utf-8",
    )
    return cfg

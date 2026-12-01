"""
sing-box Configuration Client — управление VLESS + Reality клиентами напрямую без 3x-ui.

Добавляет и удаляет UUID клиентов в config.json, валидирует конфигурацию
через `sing-box check`, атомарно обновляет файл и перезапускает systemd-сервис.
"""

from __future__ import annotations

import asyncio
import json
import logging
import os
import tempfile
from pathlib import Path
from typing import Any, Optional
from urllib.parse import quote

logger = logging.getLogger(__name__)


class SingBoxClient:
    """Управляет пользователями VLESS+Reality в локальном конфиге sing-box."""

    def __init__(
        self,
        config_path: str = "/etc/sing-box/config.json",
        singbox_bin: str = "/usr/local/bin/sing-box",
        service_name: str = "sing-box",
        public_host: str = "",
        public_key: str = "",
        inbound_tag: str = "vless-in",
        fingerprint: str = "chrome",
        mock_mode: bool = False,
        reload_on_change: bool = True,
    ):
        self.config_path = Path(config_path)
        self.singbox_bin = singbox_bin
        self.service_name = service_name
        self.public_host = public_host.strip() or "YOUR_SERVER_IP"
        self.public_key = public_key.strip()
        self.inbound_tag = inbound_tag.strip()
        self.fingerprint = fingerprint.strip() or "chrome"
        self.mock_mode = mock_mode
        self.reload_on_change = reload_on_change
        self._lock = asyncio.Lock()

    def _load_config(self) -> dict[str, Any]:
        if not self.config_path.exists():
            raise FileNotFoundError(f"sing-box config not found: {self.config_path}")
        with self.config_path.open("r", encoding="utf-8") as f:
            return json.load(f)

    def _find_vless_inbound(self, config: dict[str, Any]) -> dict[str, Any]:
        inbounds = config.get("inbounds") or []
        if self.inbound_tag:
            for ib in inbounds:
                if ib.get("tag") == self.inbound_tag and ib.get("type") == "vless":
                    return ib
        for ib in inbounds:
            if ib.get("type") == "vless":
                return ib
        raise RuntimeError(f"VLESS inbound not found in {self.config_path}")

    async def _run_cmd(self, *args: str) -> tuple[int, str, str]:
        proc = await asyncio.create_subprocess_exec(
            *args,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        stdout_b, stderr_b = await proc.communicate()
        return (
            proc.returncode or 0,
            stdout_b.decode("utf-8", errors="replace").strip(),
            stderr_b.decode("utf-8", errors="replace").strip(),
        )

    async def _save_and_reload(self, config: dict[str, Any]) -> None:
        self.config_path.parent.mkdir(parents=True, exist_ok=True)
        fd, tmp_name = tempfile.mkstemp(
            prefix=".singbox_",
            suffix=".json",
            dir=str(self.config_path.parent),
        )
        tmp_path = Path(tmp_name)
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                json.dump(config, f, indent=2, ensure_ascii=False)
                f.write("\n")

            if Path(self.singbox_bin).exists():
                rc, out, err = await self._run_cmd(self.singbox_bin, "check", "-c", str(tmp_path))
                if rc != 0:
                    raise RuntimeError(f"sing-box config validation failed: {err or out}")

            os.replace(tmp_path, self.config_path)
        except Exception:
            tmp_path.unlink(missing_ok=True)
            raise

        if self.reload_on_change:
            rc, out, err = await self._run_cmd("systemctl", "restart", self.service_name)
            if rc != 0:
                raise RuntimeError(f"Failed to restart {self.service_name}: {err or out}")

    def _build_vless_link(self, inbound: dict[str, Any], client_uuid: str, email: str, flow: str) -> str:
        if not self.public_key:
            raise RuntimeError("SINGBOX_PUBLIC_KEY is not set in .env")

        port = int(inbound.get("listen_port", 443))
        tls = inbound.get("tls") or {}
        reality = tls.get("reality") or {}

        sni = tls.get("server_name") or ""
        short_ids = reality.get("short_id") or []
        if isinstance(short_ids, str):
            sid = short_ids
        elif isinstance(short_ids, list) and short_ids:
            sid = str(short_ids[0])
        else:
            sid = ""

        params = [
            "encryption=none",
            f"flow={quote(flow)}" if flow else "",
            "security=reality" if reality.get("enabled") else ("security=tls" if tls.get("enabled") else "security=none"),
            f"sni={quote(sni)}" if sni else "",
            f"fp={quote(self.fingerprint)}",
            f"pbk={quote(self.public_key)}",
            f"sid={quote(sid)}" if sid else "",
            "type=tcp",
        ]
        query = "&".join(p for p in params if p)
        remark = quote(f"Outrun VPN - {email}")
        return f"vless://{client_uuid}@{self.public_host}:{port}?{query}#{remark}"

    async def add_client(
        self,
        inbound_id: int,
        client_uuid: str,
        email: str,
        expire_time_ms: int,
        total_gb: int = 0,
    ) -> str:
        """Добавляет клиента в inbound sing-box и возвращает чистую VLESS-ссылку."""
        del inbound_id, expire_time_ms, total_gb  # Срок подписки контролирует планировщик бота
        if self.mock_mode:
            logger.info(f"[MOCK sing-box] Added client {client_uuid} ({email})")
            remark = quote(f"Outrun VPN - {email}")
            return (
                f"vless://{client_uuid}@{self.public_host}:443"
                f"?encryption=none&flow=xtls-rprx-vision&security=reality"
                f"&sni=vk-portal.net&fp={quote(self.fingerprint)}&pbk=mock_pbk&sid=84d507d41e03d39b"
                f"&type=tcp#{remark}"
            )

        async with self._lock:
            config = self._load_config()
            inbound = self._find_vless_inbound(config)
            users = inbound.setdefault("users", [])

            tls = inbound.get("tls") or {}
            flow = "xtls-rprx-vision" if tls.get("enabled") else ""

            if not any(u.get("uuid") == client_uuid for u in users):
                user_entry: dict[str, Any] = {"name": email, "uuid": client_uuid}
                if flow:
                    user_entry["flow"] = flow
                users.append(user_entry)
                await self._save_and_reload(config)

            return self._build_vless_link(inbound, client_uuid, email, flow)

    async def delete_client(self, inbound_id: int, client_uuid: str) -> bool:
        """Удаляет клиента по UUID из конфига sing-box."""
        del inbound_id
        if self.mock_mode:
            logger.info(f"[MOCK sing-box] Deleted client {client_uuid}")
            return True

        async with self._lock:
            config = self._load_config()
            inbound = self._find_vless_inbound(config)
            users = inbound.get("users") or []
            new_users = [u for u in users if u.get("uuid") != client_uuid]
            if len(new_users) == len(users):
                return False

            inbound["users"] = new_users
            await self._save_and_reload(config)
            return True

    async def disable_client(self, inbound_id: int, client_uuid: str) -> bool:
        """Отключает клиента (в sing-box эквивалентно удалению из списка users)."""
        return await self.delete_client(inbound_id, client_uuid)

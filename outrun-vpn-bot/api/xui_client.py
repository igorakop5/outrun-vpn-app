"""
3x-ui Panel API Client
Документация: https://github.com/MHSanaei/3x-ui

Используется для:
 - Создания VLESS-клиентов на inbound
 - Удаления/отключения клиентов при истечении подписки
"""

from __future__ import annotations

import logging
from typing import Optional

import httpx

logger = logging.getLogger(__name__)


class XUIClient:
    def __init__(self, base_url: str, username: str, password: str, mock_mode: bool = False):
        self.base_url = base_url.rstrip("/")
        self.username = username
        self.password = password
        self.mock_mode = mock_mode
        self._session_cookie: Optional[str] = None

    async def _login(self) -> None:
        """Авторизуемся в 3x-ui и получаем cookie сессии."""
        async with httpx.AsyncClient(verify=False) as client:
            resp = await client.post(
                f"{self.base_url}/login",
                data={"username": self.username, "password": self.password},
            )
            resp.raise_for_status()
            data = resp.json()
            if not data.get("success"):
                raise RuntimeError(f"3x-ui login failed: {data}")
            self._session_cookie = resp.headers.get("set-cookie", "")
            logger.info("3x-ui login successful.")

    async def _request(self, method: str, path: str, **kwargs) -> dict:
        """Выполняет запрос с авторизацией, при необходимости логинится заново."""
        if not self._session_cookie:
            await self._login()

        cookies = {}
        for part in self._session_cookie.split(";"):
            part = part.strip()
            if "=" in part:
                k, v = part.split("=", 1)
                cookies[k.strip()] = v.strip()

        async with httpx.AsyncClient(verify=False) as client:
            resp = await client.request(
                method,
                f"{self.base_url}{path}",
                cookies=cookies,
                **kwargs,
            )

        # Если сессия истекла — логинимся и повторяем
        if resp.status_code == 401:
            self._session_cookie = None
            await self._login()
            return await self._request(method, path, **kwargs)

        resp.raise_for_status()
        return resp.json()

    async def add_client(
        self,
        inbound_id: int,
        client_uuid: str,
        email: str,
        expire_time_ms: int,
        total_gb: int = 0,
    ) -> str:
        """
        Добавляет клиента в inbound и возвращает VLESS-ссылку.

        :param inbound_id: ID inbound в 3x-ui
        :param client_uuid: UUID клиента
        :param email: Уникальный email (используется как метка)
        :param expire_time_ms: Время истечения в миллисекундах (Unix timestamp * 1000)
        :param total_gb: Лимит трафика в ГБ (0 = безлимит)
        :return: vless:// ссылка конфига
        """
        if self.mock_mode:
            from urllib.parse import quote
            logger.info(f"[MOCK] Added client {client_uuid} ({email}) to inbound {inbound_id}")
            remark = quote(f"Outrun VPN - {email}")
            return f"vless://{client_uuid}@node1.outrun-vpn.com:443?security=reality&type=xhttp&sni=yahoo.com&fp=chrome&pbk=mock_pbk&sid=mock_sid&path=%2Fxhttp#{remark}"

        payload = {
            "id": inbound_id,
            "settings": {
                "clients": [
                    {
                        "id": client_uuid,
                        "email": email,
                        "expiryTime": expire_time_ms,
                        "totalGB": total_gb * 1024 * 1024 * 1024,
                        "enable": True,
                        "flow": "xtls-rprx-vision",
                    }
                ]
            },
        }
        result = await self._request("POST", f"/panel/api/inbounds/addClient", json=payload)
        if not result.get("success"):
            raise RuntimeError(f"Failed to add client: {result.get('msg')}")

        # Получаем данные inbound для построения ссылки
        inbound_info = await self._request("GET", f"/panel/api/inbounds/get/{inbound_id}")
        return self._build_vless_link(inbound_info["obj"], client_uuid, email)

    def _build_vless_link(self, inbound: dict, client_uuid: str, email: str) -> str:
        """
        Строим VLESS-ссылку из данных inbound.
        Формат: vless://UUID@HOST:PORT?security=...&type=...#REMARK
        """
        import json

        host = inbound.get("listenIp") or "YOUR_SERVER_IP"
        port = inbound.get("port", 443)
        remark = f"Outrun VPN - {email}"

        # Парсим stream settings
        stream_raw = inbound.get("streamSettings", "{}")
        if isinstance(stream_raw, str):
            stream = json.loads(stream_raw)
        else:
            stream = stream_raw

        network = stream.get("network", "tcp")
        security = stream.get("security", "none")

        params = f"security={security}&type={network}"

        if security == "reality":
            reality_settings = stream.get("realitySettings", {})
            sni = reality_settings.get("serverNames", [""])[0]
            fp = reality_settings.get("fingerprint", "chrome")
            pbk = reality_settings.get("publicKey", "")
            sid = reality_settings.get("shortIds", [""])[0]
            params += f"&sni={sni}&fp={fp}&pbk={pbk}&sid={sid}"

        if network == "xhttp" or network == "splithttp":
            xhttp_settings = stream.get("xhttpSettings", {})
            path = xhttp_settings.get("path", "/")
            params += f"&path={path}"

        from urllib.parse import quote
        return f"vless://{client_uuid}@{host}:{port}?{params}#{quote(remark)}"

    async def delete_client(self, inbound_id: int, client_uuid: str) -> bool:
        """Удаляет клиента из inbound (при отмене/истечении подписки)."""
        if self.mock_mode:
            logger.info(f"[MOCK] Deleted client {client_uuid} from inbound {inbound_id}")
            return True
        result = await self._request(
            "POST",
            f"/panel/api/inbounds/{inbound_id}/delClient/{client_uuid}",
        )
        return result.get("success", False)

    async def disable_client(self, inbound_id: int, client_uuid: str) -> bool:
        """Деактивирует клиента (альтернатива удалению)."""
        if self.mock_mode:
            logger.info(f"[MOCK] Disabled client {client_uuid}")
            return True
        result = await self._request(
            "POST",
            f"/panel/api/inbounds/updateClient/{client_uuid}",
            json={
                "id": inbound_id,
                "settings": {
                    "clients": [
                        {
                            "id": client_uuid,
                            "enable": False,
                        }
                    ]
                },
            },
        )
        return result.get("success", False)

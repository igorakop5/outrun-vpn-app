"""
3x-ui Panel API Client
Документация: https://github.com/MHSanaei/3x-ui

Используется для:
 - Создания VLESS-клиентов на inbound (TCP Reality / xHTTP Reality)
 - Удаления/отключения клиентов при истечении подписки
"""

from __future__ import annotations

import json
import logging
from typing import Optional
from urllib.parse import quote, urlparse

import httpx

logger = logging.getLogger(__name__)


class XUIClient:
    def __init__(
        self,
        base_url: str,
        username: str,
        password: str,
        public_host: str = "",
        mock_mode: bool = False,
    ):
        self.base_url = base_url.rstrip("/")
        self.username = username
        self.password = password
        # Если public_host не указан явно, берём хост из base_url (например, 185.228.72.92)
        self.public_host = public_host.strip() or (urlparse(self.base_url).hostname or "YOUR_SERVER_IP")
        self.mock_mode = mock_mode
        self._cookies: dict[str, str] = {}

    async def _login(self) -> None:
        """Авторизуемся в 3x-ui и получаем cookie сессии."""
        async with httpx.AsyncClient(verify=False, timeout=15.0) as client:
            resp = await client.post(
                f"{self.base_url}/login",
                data={"username": self.username, "password": self.password},
            )
            resp.raise_for_status()
            data = resp.json()
            if not data.get("success"):
                raise RuntimeError(f"3x-ui login failed: {data}")
            self._cookies = dict(resp.cookies)
            logger.info("3x-ui login successful.")

    async def _request(self, method: str, path: str, **kwargs) -> dict:
        """Выполняет запрос с авторизацией, при необходимости логинится заново."""
        if not self._cookies:
            await self._login()

        async with httpx.AsyncClient(verify=False, timeout=15.0) as client:
            resp = await client.request(
                method,
                f"{self.base_url}{path}",
                cookies=self._cookies,
                **kwargs,
            )

        if resp.status_code in (401, 403):
            self._cookies = {}
            await self._login()
            async with httpx.AsyncClient(verify=False, timeout=15.0) as client:
                resp = await client.request(
                    method,
                    f"{self.base_url}{path}",
                    cookies=self._cookies,
                    **kwargs,
                )

        resp.raise_for_status()
        return resp.json()

    async def get_inbound(self, inbound_id: int) -> dict:
        """Возвращает объект inbound из 3x-ui."""
        inbound_info = await self._request("GET", f"/panel/api/inbounds/get/{inbound_id}")
        if not inbound_info.get("success") or not inbound_info.get("obj"):
            raise RuntimeError(f"Inbound {inbound_id} not found: {inbound_info}")
        return inbound_info["obj"]

    async def add_client(
        self,
        inbound_id: int,
        client_uuid: str,
        email: str,
        expire_time_ms: int,
        total_gb: int = 0,
    ) -> str:
        """
        Добавляет клиента в inbound 3x-ui и возвращает готовую VLESS-ссылку.
        """
        if self.mock_mode:
            logger.info(f"[MOCK] Added client {client_uuid} ({email}) to inbound {inbound_id}")
            remark = quote(f"Outrun VPN - {email}")
            return (
                f"vless://{client_uuid}@node1.outrun-vpn.com:443"
                f"?security=reality&type=xhttp&sni=yahoo.com&fp=chrome"
                f"&pbk=mock_pbk&sid=mock_sid&path=%2Fxhttp#{remark}"
            )

        inbound = await self.get_inbound(inbound_id)
        stream_raw = inbound.get("streamSettings", "{}")
        stream = json.loads(stream_raw) if isinstance(stream_raw, str) else stream_raw
        network = stream.get("network", "tcp")
        security = stream.get("security", "none")

        # xtls-rprx-vision работает только для tcp + reality/tls (для xhttp flow должен быть пустым)
        flow = "xtls-rprx-vision" if (network == "tcp" and security in ("reality", "tls")) else ""

        settings_json = json.dumps(
            {
                "clients": [
                    {
                        "id": client_uuid,
                        "alterId": 0,
                        "email": email,
                        "limitIp": 0,
                        "totalGB": total_gb * 1024 * 1024 * 1024,
                        "expiryTime": expire_time_ms,
                        "enable": True,
                        "tgId": "",
                        "subId": client_uuid.replace("-", "")[:16],
                        "flow": flow,
                    }
                ]
            }
        )

        payload = {
            "id": inbound_id,
            "settings": settings_json,
        }
        result = await self._request("POST", "/panel/api/inbounds/addClient", json=payload)
        if not result.get("success"):
            raise RuntimeError(f"Failed to add client: {result.get('msg')}")

        return self._build_vless_link(inbound, client_uuid, email, flow=flow)

    def _build_vless_link(
        self,
        inbound: dict,
        client_uuid: str,
        email: str,
        flow: str = "",
    ) -> str:
        """
        Строит VLESS-ссылку из данных inbound 3x-ui.
        """
        listen_ip = inbound.get("listen") or inbound.get("listenIp") or ""
        host = self.public_host if listen_ip in ("", "0.0.0.0", "::") else listen_ip
        port = inbound.get("port", 443)
        remark = f"Outrun VPN - {email}"

        stream_raw = inbound.get("streamSettings", "{}")
        stream = json.loads(stream_raw) if isinstance(stream_raw, str) else stream_raw

        network = stream.get("network", "tcp")
        security = stream.get("security", "none")

        params = [f"type={network}", f"security={security}"]

        if security == "reality":
            reality = stream.get("realitySettings", {})
            inner = reality.get("settings", {})
            server_names = reality.get("serverNames") or [""]
            short_ids = reality.get("shortIds") or [""]

            sni = server_names[0] if server_names else ""
            fp = inner.get("fingerprint") or reality.get("fingerprint") or "chrome"
            pbk = inner.get("publicKey") or reality.get("publicKey") or ""
            sid = short_ids[0] if short_ids else ""
            spx = inner.get("spiderX") or "/"

            if pbk:
                params.append(f"pbk={quote(pbk)}")
            if fp:
                params.append(f"fp={quote(fp)}")
            if sni:
                params.append(f"sni={quote(sni)}")
            if sid:
                params.append(f"sid={quote(sid)}")
            if spx:
                params.append(f"spx={quote(spx, safe='')}")

        if flow:
            params.append(f"flow={flow}")

        if network in ("xhttp", "splithttp"):
            xhttp_settings = stream.get("xhttpSettings") or stream.get("splithttpSettings") or {}
            path = xhttp_settings.get("path", "/")
            mode = xhttp_settings.get("mode", "auto")
            xhttp_host = xhttp_settings.get("host", "")
            params.append(f"path={quote(path, safe='')}")
            if mode:
                params.append(f"mode={quote(mode, safe='')}")
            if xhttp_host:
                params.append(f"host={quote(xhttp_host, safe='')}")
        elif network == "ws":
            ws_settings = stream.get("wsSettings", {})
            path = ws_settings.get("path", "/")
            params.append(f"path={quote(path, safe='')}")
        elif network == "grpc":
            grpc_settings = stream.get("grpcSettings", {})
            service_name = grpc_settings.get("serviceName", "")
            if service_name:
                params.append(f"serviceName={quote(service_name)}")

        query = "&".join(params)
        return f"vless://{client_uuid}@{host}:{port}?{query}#{quote(remark)}"

    async def delete_client(self, inbound_id: int, client_uuid: str) -> bool:
        """Удаляет клиента из inbound (при истечении подписки)."""
        if self.mock_mode:
            logger.info(f"[MOCK] Deleted client {client_uuid} from inbound {inbound_id}")
            return True
        result = await self._request(
            "POST",
            f"/panel/api/inbounds/{inbound_id}/delClient/{client_uuid}",
        )
        return result.get("success", False)

    async def disable_client(self, inbound_id: int, client_uuid: str) -> bool:
        """Деактивирует клиента."""
        if self.mock_mode:
            logger.info(f"[MOCK] Disabled client {client_uuid}")
            return True
        settings_json = json.dumps(
            {
                "clients": [
                    {
                        "id": client_uuid,
                        "enable": False,
                    }
                ]
            }
        )
        result = await self._request(
            "POST",
            f"/panel/api/inbounds/updateClient/{client_uuid}",
            json={
                "id": inbound_id,
                "settings": settings_json,
            },
        )
        return result.get("success", False)

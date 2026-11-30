"""
3x-ui Panel API Client (совместимость с 3x-ui v3.x и v2.x)
Документация: https://github.com/MHSanaei/3x-ui

Поддерживает:
 - Авторизацию через API Token (Authorization: Bearer <token>) и через логин/пароль
 - Создание VLESS-клиентов (/panel/api/clients/add в v3.x и /panel/api/inbounds/addClient в v2.x)
 - Удаление/отключение клиентов при истечении подписки
"""

from __future__ import annotations

import json
import logging
import re
from typing import Optional
from urllib.parse import quote, urlparse

import httpx

logger = logging.getLogger(__name__)


class XUIClient:
    def __init__(
        self,
        base_url: str,
        username: str = "",
        password: str = "",
        api_token: str = "",
        public_host: str = "",
        mock_mode: bool = False,
    ):
        self.base_url = base_url.rstrip("/")
        self.username = username
        self.password = password
        self.api_token = api_token.strip()
        self.public_host = public_host.strip() or (urlparse(self.base_url).hostname or "YOUR_SERVER_IP")
        self.mock_mode = mock_mode
        self._cookies: dict[str, str] = {}
        self._csrf_token: str = ""

    def _base_headers(self) -> dict[str, str]:
        parsed = urlparse(self.base_url)
        origin = f"{parsed.scheme}://{parsed.netloc}" if parsed.scheme and parsed.netloc else self.base_url
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/125.0.0.0 Safari/537.36",
            "Accept": "application/json, text/plain, */*",
            "Origin": origin,
            "Referer": f"{self.base_url}/",
        }
        if self.api_token:
            headers["Authorization"] = f"Bearer {self.api_token}"
        if self._csrf_token:
            headers["X-CSRF-Token"] = self._csrf_token
        return headers

    async def _login(self) -> None:
        """Авторизуемся в 3x-ui (если не задан Bearer API Token)."""
        if self.api_token:
            return

        async with httpx.AsyncClient(verify=False, timeout=15.0, follow_redirects=True) as client:
            try:
                init_resp = await client.get(f"{self.base_url}/", headers=self._base_headers())
                self._cookies.update(dict(init_resp.cookies))
                for k, v in init_resp.cookies.items():
                    if "csrf" in k.lower():
                        self._csrf_token = v
                if not self._csrf_token:
                    m = re.search(r'csrf[_-]?token["\']?\s*[:=]\s*["\']([^"\']+)', init_resp.text, re.I)
                    if m:
                        self._csrf_token = m.group(1)
            except Exception as e:
                logger.debug(f"Initial GET failed (non-fatal): {e}")

            resp = await client.post(
                f"{self.base_url}/login",
                data={"username": self.username, "password": self.password},
                headers=self._base_headers(),
                cookies=self._cookies,
            )
            resp.raise_for_status()
            data = resp.json()
            if not data.get("success"):
                raise RuntimeError(f"3x-ui login failed: {data}")
            self._cookies.update(dict(resp.cookies))
            logger.info("3x-ui login successful.")

    async def _request_raw(self, method: str, path: str, **kwargs) -> httpx.Response:
        if not self.api_token and not self._cookies:
            await self._login()

        headers = self._base_headers()
        if "headers" in kwargs:
            headers.update(kwargs.pop("headers"))

        async with httpx.AsyncClient(verify=False, timeout=15.0, follow_redirects=True) as client:
            resp = await client.request(
                method,
                f"{self.base_url}{path}",
                headers=headers,
                cookies=None if self.api_token else self._cookies,
                **kwargs,
            )

        if resp.status_code in (401, 403) and not self.api_token:
            self._cookies = {}
            self._csrf_token = ""
            await self._login()
            headers = self._base_headers()
            async with httpx.AsyncClient(verify=False, timeout=15.0, follow_redirects=True) as client:
                resp = await client.request(
                    method,
                    f"{self.base_url}{path}",
                    headers=headers,
                    cookies=self._cookies,
                    **kwargs,
                )
        return resp

    async def _request(self, method: str, path: str, **kwargs) -> dict:
        resp = await self._request_raw(method, path, **kwargs)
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
        Добавляет клиента в inbound 3x-ui (v3.x / v2.x) и возвращает готовую VLESS-ссылку.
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

        flow = "xtls-rprx-vision" if (network == "tcp" and security in ("reality", "tls")) else ""
        sub_id = client_uuid.replace("-", "")[:16]

        client_obj = {
            "id": client_uuid,
            "email": email,
            "limitIp": 0,
            "totalGB": total_gb * 1024 * 1024 * 1024,
            "expiryTime": expire_time_ms,
            "enable": True,
            "tgId": 0,
            "subId": sub_id,
            "flow": flow,
        }

        # Пробуем новый API 3x-ui v3.x: POST /panel/api/clients/add
        v3_payload = {
            "inboundIds": [inbound_id],
            "client": client_obj,
        }
        resp = await self._request_raw("POST", "/panel/api/clients/add", json=v3_payload)

        if resp.status_code == 404:
            # Fallback для старых версий 3x-ui v2.x
            v2_payload = {
                "id": inbound_id,
                "settings": json.dumps({"clients": [client_obj]}),
            }
            result = await self._request("POST", "/panel/api/inbounds/addClient", json=v2_payload)
        else:
            resp.raise_for_status()
            result = resp.json()

        if not result.get("success"):
            raise RuntimeError(f"Failed to add client: {result.get('msg') or result}")

        # Перезагружаем Xray, чтобы новый ключ заработал мгновенно (занимает ~30ms)
        try:
            await self._request_raw("POST", "/panel/api/server/restartXrayService")
        except Exception as e:
            logger.debug(f"Xray restart skipped: {e}")

        # Пробуем получить готовую ссылку напрямую из 3x-ui v3.x (с encryption=none, extra и т.д.)
        try:
            links_resp = await self._request_raw("GET", f"/panel/api/clients/links/{quote(email, safe='')}")
            if links_resp.status_code == 200:
                links_data = links_resp.json()
                links_list = links_data.get("obj") or []
                if links_data.get("success") and isinstance(links_list, list) and links_list:
                    raw_link = links_list[0]
                    # Если панель привязана к localhost/127.0.0.1, подставляем публичный IP/домен
                    raw_link = re.sub(
                        r"@(?:localhost|127\.0\.0\.1|0\.0\.0\.0):",
                        f"@{self.public_host}:",
                        raw_link,
                    )
                    return raw_link
        except Exception as e:
            logger.debug(f"Fallback to local VLESS builder: {e}")

        return self._build_vless_link(inbound, client_uuid, email, flow=flow)

    def _build_vless_link(
        self,
        inbound: dict,
        client_uuid: str,
        email: str,
        flow: str = "",
    ) -> str:
        """Строит VLESS-ссылку из данных inbound 3x-ui."""
        listen_ip = inbound.get("listen") or inbound.get("listenIp") or ""
        host = self.public_host if listen_ip in ("", "0.0.0.0", "::") else listen_ip
        port = inbound.get("port", 443)
        remark = f"Outrun VPN - {email}"

        stream_raw = inbound.get("streamSettings", "{}")
        stream = json.loads(stream_raw) if isinstance(stream_raw, str) else stream_raw

        network = stream.get("network", "tcp")
        security = stream.get("security", "none")

        params = ["encryption=none", f"type={network}", f"security={security}"]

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

    async def _find_email_by_uuid(self, inbound_id: int, client_uuid: str) -> Optional[str]:
        """Ищет email клиента по UUID внутри настроек inbound."""
        try:
            inbound = await self.get_inbound(inbound_id)
            settings_raw = inbound.get("settings", "{}")
            settings = json.loads(settings_raw) if isinstance(settings_raw, str) else settings_raw
            for cl in settings.get("clients", []):
                if cl.get("id") == client_uuid:
                    return cl.get("email")
        except Exception:
            pass
        return None

    async def delete_client(self, inbound_id: int, client_uuid: str) -> bool:
        """Удаляет клиента из inbound (поддерживает 3x-ui v3.x и v2.x)."""
        if self.mock_mode:
            logger.info(f"[MOCK] Deleted client {client_uuid} from inbound {inbound_id}")
            return True

        email = await self._find_email_by_uuid(inbound_id, client_uuid)
        if email:
            resp = await self._request_raw("POST", f"/panel/api/clients/del/{quote(email, safe='')}")
            if resp.status_code != 404:
                resp.raise_for_status()
                return resp.json().get("success", False)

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
        settings_json = json.dumps({"clients": [{"id": client_uuid, "enable": False}]})
        result = await self._request(
            "POST",
            f"/panel/api/inbounds/updateClient/{client_uuid}",
            json={"id": inbound_id, "settings": settings_json},
        )
        return result.get("success", False)

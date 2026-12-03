"""
Лёгкая веб-админ-панель Outrun VPN на aiohttp + SQLite (Database).

Позволяет просматривать статистику пользователей/подписок, управлять промокодами
и проверять ссылки на дистрибутивы (Android, Windows, macOS).
"""

from __future__ import annotations

import html
import os
from urllib.parse import quote_plus

from aiohttp import web

from db.database import Database

RELEASES_BASE = "https://github.com/igorakop5/outrun-vpn-app/releases/latest"


def _render_page(stats: dict, promos: list, message: str = "", error: str = "") -> str:
    promo_rows = []
    for p in promos:
        unit = "дн." if p.reward_type == "days" else "%"
        promo_rows.append(
            "<tr>"
            f"<td><code>{html.escape(p.code)}</code></td>"
            f"<td>{html.escape(p.reward_type)}</td>"
            f"<td>+{p.value}{unit}</td>"
            f"<td>{p.used_count} / {p.max_uses}</td>"
            "</tr>"
        )
    rows_html = "\n".join(promo_rows) if promo_rows else "<tr><td colspan='4'>Промокодов нет</td></tr>"

    alert_html = ""
    if message:
        alert_html = f"<div id='alert-success' class='alert success'>{html.escape(message)}</div>"
    elif error:
        alert_html = f"<div id='alert-error' class='alert error'>{html.escape(error)}</div>"

    return f"""<!DOCTYPE html>
<html lang="ru">
<head>
  <meta charset="UTF-8">
  <title>Outrun VPN — Панель администратора</title>
  <style>
    body {{ font-family: Arial, sans-serif; margin: 32px; background: #f6f7f9; color: #111; }}
    .container {{ max-width: 900px; margin: 0 auto; background: #fff; padding: 24px; border-radius: 8px; border: 1px solid #ddd; }}
    h1 {{ margin-top: 0; font-size: 24px; }}
    .stats {{ display: flex; gap: 16px; margin-bottom: 24px; }}
    .card {{ flex: 1; padding: 14px; border: 1px solid #ddd; border-radius: 6px; background: #fafafa; }}
    .card-val {{ font-size: 22px; font-weight: bold; margin-top: 6px; }}
    .alert {{ padding: 10px 14px; border-radius: 6px; margin-bottom: 16px; font-weight: bold; }}
    .success {{ background: #e8f5e9; border: 1px solid #81c784; }}
    .error {{ background: #ffebee; border: 1px solid #e57373; }}
    form {{ display: flex; gap: 10px; flex-wrap: wrap; margin-bottom: 24px; align-items: flex-end; }}
    label {{ display: flex; flex-direction: column; font-size: 13px; gap: 4px; }}
    input, select, button {{ padding: 8px 10px; font-size: 14px; border: 1px solid #bbb; border-radius: 4px; }}
    button {{ background: #222; color: #fff; cursor: pointer; border-color: #222; }}
    table {{ width: 100%; border-collapse: collapse; margin-bottom: 24px; }}
    th, td {{ border: 1px solid #ddd; padding: 8px 10px; text-align: left; }}
    th {{ background: #f0f0f0; }}
    .downloads {{ display: flex; gap: 12px; flex-wrap: wrap; }}
    .dl-btn {{ display: inline-block; padding: 8px 14px; border: 1px solid #333; border-radius: 4px; text-decoration: none; color: #111; background: #fff; }}
  </style>
</head>
<body>
  <div class="container">
    <h1>Outrun VPN — Панель администратора</h1>
    {alert_html}
    <div class="stats">
      <div class="card"><div>Всего пользователей</div><div id="stat-users" class="card-val">{stats['total_users']}</div></div>
      <div class="card"><div>Активных подписок</div><div id="stat-active" class="card-val">{stats['active_subs']}</div></div>
      <div class="card"><div>Всего подписок</div><div id="stat-total" class="card-val">{stats['total_subs']}</div></div>
    </div>

    <h2>Создать промокод</h2>
    <form id="promo-form" method="post" action="/promo">
      <label>Код<input id="promo-code" name="code" type="text" placeholder="OUTRUN7"></label>
      <label>Тип
        <select id="promo-type" name="reward_type">
          <option value="days">days</option>
          <option value="discount">discount</option>
        </select>
      </label>
      <label>Значение<input id="promo-value" name="value" type="number" value="7"></label>
      <label>Лимит<input id="promo-limit" name="max_uses" type="number" value="100"></label>
      <button id="promo-submit" type="submit">Создать</button>
    </form>

    <h2>Промокоды</h2>
    <table id="promos-table">
      <thead><tr><th>Код</th><th>Тип</th><th>Бонус</th><th>Использовано</th></tr></thead>
      <tbody>{rows_html}</tbody>
    </table>

    <h2>Клиентские дистрибутивы</h2>
    <div class="downloads">
      <a id="dl-android" class="dl-btn" href="{RELEASES_BASE}/download/OutrunVPN-Android-Universal.apk">Android (.apk)</a>
      <a id="dl-windows" class="dl-btn" href="{RELEASES_BASE}/download/OutrunVPN-Windows-Setup.exe">Windows (.exe)</a>
      <a id="dl-macos" class="dl-btn" href="{RELEASES_BASE}/download/OutrunVPN-macOS.zip">macOS (.zip)</a>
    </div>
  </div>
</body>
</html>"""


def create_web_app(db: Database) -> web.Application:
    app = web.Application()
    app["db"] = db

    async def index(request: web.Request) -> web.Response:
        msg = request.query.get("msg", "")
        err = request.query.get("err", "")
        stats = await db.get_stats()
        promos = await db.list_promos()
        return web.Response(text=_render_page(stats, promos, message=msg, error=err), content_type="text/html")

    async def create_promo_handler(request: web.Request) -> web.Response:
        data = await request.post()
        code = str(data.get("code", "")).strip().upper()
        reward_type = str(data.get("reward_type", "")).strip()
        raw_value = str(data.get("value", "")).strip()
        raw_limit = str(data.get("max_uses", "100")).strip()

        if not code:
            raise web.HTTPFound(f"/?err={quote_plus('Введите код промокода')}")
        if reward_type not in ("days", "discount"):
            raise web.HTTPFound(f"/?err={quote_plus('Неверный тип промокода')}")
        try:
            value = int(raw_value)
            max_uses = int(raw_limit)
        except ValueError:
            raise web.HTTPFound(f"/?err={quote_plus('Значение и лимит должны быть числами')}")
        if value <= 0 or max_uses <= 0 or (reward_type == "discount" and value > 100):
            raise web.HTTPFound(f"/?err={quote_plus('Некорректный диапазон значения или лимита')}")

        promo = await db.create_promo(code, reward_type, value, max_uses)
        raise web.HTTPFound(f"/?msg={quote_plus(f'Промокод {promo.code} сохранён')}")

    async def api_stats(request: web.Request) -> web.Response:
        stats = await db.get_stats()
        return web.json_response(stats)

    app.router.add_get("/", index)
    app.router.add_post("/promo", create_promo_handler)
    app.router.add_get("/api/stats", api_stats)
    return app


if __name__ == "__main__":
    import asyncio

    async def _serve():
        db_url = os.getenv("DATABASE_URL", "sqlite+aiosqlite:///./outrun.db")
        database = Database(db_url)
        await database.init()
        app = create_web_app(database)
        runner = web.AppRunner(app)
        await runner.setup()
        site = web.TCPSite(runner, "127.0.0.1", 8088)
        await site.start()
        print("Admin web panel running on http://127.0.0.1:8088")
        await asyncio.Event().wait()

    asyncio.run(_serve())

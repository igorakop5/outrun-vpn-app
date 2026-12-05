"""Нагрузочные тесты БД SQLite, генератора ключей SingBoxClient и веб-панели aiohttp."""

from __future__ import annotations

import asyncio
import time

import aiohttp
import pytest
from aiohttp import web

from api.singbox_client import SingBoxClient
from web.admin_panel import create_web_app


# Блок 1: Нагрузочный тест БД SQLite — последовательная запись 500 пользователей и замер скорости
@pytest.mark.asyncio
async def test_load_sqlite_500_users_and_subscriptions(db):
    print("\n[LOAD SQLite] Запускаем нагрузочную запись 500 пользователей в SQLite...")
    start = time.perf_counter()
    for idx in range(500):
        await db.upsert_user(10000 + idx, f"load_{idx}", f"Load User {idx}")
    elapsed = time.perf_counter() - start
    ops_per_sec = 500 / elapsed

    stats = await db.get_stats()
    assert stats["total_users"] == 500
    assert elapsed < 15.0, f"SQLite upsert слишком медленный: {elapsed:.2f}s"
    print(f"[LOAD SQLite] OK: 500 пользователей записано за {elapsed:.3f}s ({ops_per_sec:.1f} ops/s)")


# Блок 2: Нагрузочный тест генератора ключей — 1000 VLESS-ключей подряд с расчётом p95
@pytest.mark.asyncio
async def test_load_singbox_1000_keys_generation():
    print("\n[LOAD SingBox] Генерируем 1000 VLESS-ключей подряд и замеряем 95-й перцентиль задержки...")
    client = SingBoxClient(public_host="185.228.72.92", mock_mode=True)
    latencies = []
    start = time.perf_counter()
    for i in range(1000):
        t0 = time.perf_counter()
        link = await client.add_client(1, f"00000000-0000-0000-0000-{i:012d}", f"tg_{i}", 0)
        latencies.append((time.perf_counter() - t0) * 1000)
        assert link.startswith("vless://")
    total = time.perf_counter() - start
    latencies.sort()
    p95 = latencies[int(len(latencies) * 0.95)]
    assert total < 5.0
    print(f"[LOAD SingBox] OK: 1000 ключей за {total:.4f}s (p95={p95:.3f}ms, {1000/total:.0f} keys/s)")


# Блок 3: Нагрузочный тест веб-панели — 300 конкурентных HTTP GET-запросов (по 30 параллельно)
@pytest.mark.asyncio
async def test_load_web_admin_300_concurrent_requests(db):
    print("\n[LOAD Web] Отправляем 300 конкурентных HTTP GET /api/stats (30 параллельных потоков)...")
    await db.upsert_user(1, "u1", "User 1")
    app = create_web_app(db)
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, "127.0.0.1", 0)
    await site.start()
    port = site._server.sockets[0].getsockname()[1]
    base_url = f"http://127.0.0.1:{port}"

    try:
        async with aiohttp.ClientSession() as session:
            sem = asyncio.Semaphore(30)
            latencies = []

            async def _hit():
                async with sem:
                    t0 = time.perf_counter()
                    async with session.get(f"{base_url}/api/stats") as resp:
                        assert resp.status == 200
                        data = await resp.json()
                        assert data["total_users"] == 1
                    latencies.append((time.perf_counter() - t0) * 1000)

            start = time.perf_counter()
            await asyncio.gather(*[_hit() for _ in range(300)])
            total = time.perf_counter() - start
            latencies.sort()
            p95 = latencies[int(len(latencies) * 0.95)]
            assert total < 10.0
            print(f"[LOAD Web] OK: 300 GET-запросов за {total:.3f}s ({300/total:.1f} RPS, p95={p95:.2f}ms)")
    finally:
        await runner.cleanup()

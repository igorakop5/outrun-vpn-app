"""Selenium WebDriver GUI/E2E-тесты веб-панели администратора Outrun VPN (web/admin_panel.py)."""

from __future__ import annotations

import asyncio
import threading
from pathlib import Path

import pytest
from aiohttp import web
from selenium import webdriver
from selenium.webdriver.chrome.options import Options as ChromeOptions
from selenium.webdriver.common.by import By
from selenium.webdriver.edge.options import Options as EdgeOptions
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import Select, WebDriverWait

from db.database import Database
from web.admin_panel import create_web_app


# Блок 1: Запуск локального aiohttp веб-сервера с тестовой БД SQLite в отдельном потоке
def _start_web_server(db_path: Path):
    ready = threading.Event()
    info: dict = {}

    def _worker():
        async def _runner():
            database = Database(f"sqlite+aiosqlite:///{db_path.as_posix()}")
            await database.init()
            await database.upsert_user(1001, "webuser", "Web User")
            app = create_web_app(database)
            runner = web.AppRunner(app)
            await runner.setup()
            site = web.TCPSite(runner, "127.0.0.1", 0)
            await site.start()
            port = site._server.sockets[0].getsockname()[1]
            info["url"] = f"http://127.0.0.1:{port}"
            info["stop"] = asyncio.Event()
            info["loop"] = asyncio.get_running_loop()
            ready.set()
            await info["stop"].wait()
            await runner.cleanup()
            await database.engine.dispose()

        asyncio.run(_runner())

    thread = threading.Thread(target=_worker, daemon=True)
    thread.start()
    assert ready.wait(timeout=10), "Веб-сервер не запустился вовремя"
    return info, thread


# Блок 2: Инициализация headless-браузера (Google Chrome, при недоступности — Microsoft Edge)
def _create_browser():
    chrome_opts = ChromeOptions()
    chrome_opts.add_argument("--headless=new")
    chrome_opts.add_argument("--no-sandbox")
    chrome_opts.add_argument("--disable-gpu")
    try:
        return webdriver.Chrome(options=chrome_opts)
    except Exception:
        edge_opts = EdgeOptions()
        edge_opts.add_argument("--headless=new")
        edge_opts.add_argument("--no-sandbox")
        edge_opts.add_argument("--disable-gpu")
        return webdriver.Edge(options=edge_opts)


# Блок 3: Фикстура жизненного цикла браузера и веб-сервера на время модуля тестов
@pytest.fixture(scope="module")
def live_admin_and_browser(tmp_path_factory):
    tmp_dir = tmp_path_factory.mktemp("selenium_web")
    info, thread = _start_web_server(tmp_dir / "selenium.db")
    driver = _create_browser()
    driver.set_window_size(1280, 900)
    try:
        yield info["url"], driver
    finally:
        driver.quit()
        info["loop"].call_soon_threadsafe(info["stop"].set)
        thread.join(timeout=5)


# Блок 4: Selenium-тест отображения статистики из SQLite и ссылок на клиентские дистрибутивы
def test_selenium_dashboard_stats_and_downloads(live_admin_and_browser):
    url, driver = live_admin_and_browser
    print(f"\n[SELENIUM] Открываем веб-панель {url}, проверяем статистику SQLite и ссылки скачивания...")
    driver.get(url)

    wait = WebDriverWait(driver, 10)
    wait.until(EC.presence_of_element_located((By.ID, "stat-users")))

    assert "Outrun VPN" in driver.title
    assert driver.find_element(By.ID, "stat-users").text == "1"

    android_href = driver.find_element(By.ID, "dl-android").get_attribute("href")
    windows_href = driver.find_element(By.ID, "dl-windows").get_attribute("href")
    macos_href = driver.find_element(By.ID, "dl-macos").get_attribute("href")
    assert android_href.endswith("OutrunVPN-Android-Universal.apk")
    assert windows_href.endswith("OutrunVPN-Windows-Setup.exe")
    assert macos_href.endswith("OutrunVPN-macOS.zip")
    print("[SELENIUM] OK: заголовок, счётчик пользователей (1) и 3 ссылки дистрибутивов проверены")


# Блок 5: Selenium-тест негативной валидации и позитивного создания промокода через HTML-форму
def test_selenium_create_promo_positive_and_negative(live_admin_and_browser):
    url, driver = live_admin_and_browser
    print("\n[SELENIUM] Тестируем форму промокодов: пустой код, скидка 150% и успешное создание SELENIUM15...")
    driver.get(url)
    wait = WebDriverWait(driver, 10)

    # Негативный сценарий 1: отправка пустого кода промокода
    driver.find_element(By.ID, "promo-code").clear()
    driver.find_element(By.ID, "promo-submit").click()
    err_box = wait.until(EC.presence_of_element_located((By.ID, "alert-error")))
    assert "Введите код" in err_box.text

    # Негативный сценарий 2: скидка > 100% (предварительно обновляем страницу для сброса старого алерта)
    driver.get(url)
    wait.until(EC.presence_of_element_located((By.ID, "promo-code"))).send_keys("BADDISC")
    Select(driver.find_element(By.ID, "promo-type")).select_by_value("discount")
    v_bad = driver.find_element(By.ID, "promo-value")
    v_bad.clear()
    v_bad.send_keys("150")
    driver.find_element(By.ID, "promo-submit").click()
    err_box2 = wait.until(EC.presence_of_element_located((By.ID, "alert-error")))
    assert "Некорректный диапазон" in err_box2.text

    # Позитивный сценарий: создание нового промокода SELENIUM15 (скидка 15%, лимит 50)
    driver.get(url)
    code_input = wait.until(EC.presence_of_element_located((By.ID, "promo-code")))
    code_input.clear()
    code_input.send_keys("selenium15")
    Select(driver.find_element(By.ID, "promo-type")).select_by_value("discount")
    val_input = driver.find_element(By.ID, "promo-value")
    val_input.clear()
    val_input.send_keys("15")
    limit_input = driver.find_element(By.ID, "promo-limit")
    limit_input.clear()
    limit_input.send_keys("50")
    driver.find_element(By.ID, "promo-submit").click()

    ok_box = wait.until(EC.presence_of_element_located((By.ID, "alert-success")))
    assert "SELENIUM15" in ok_box.text
    table_text = driver.find_element(By.ID, "promos-table").text
    assert "SELENIUM15" in table_text
    assert "+15%" in table_text
    assert "0 / 50" in table_text
    print("[SELENIUM] OK: ошибки валидации пойманы, промокод SELENIUM15 сохранён и отобразился в таблице")

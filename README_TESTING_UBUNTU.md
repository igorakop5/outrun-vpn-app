# Outrun VPN Bot — Руководство по запуску на Ubuntu, теория тестирования и разбор автотестов

Документ описывает:
1. Пошаговый запуск проекта и всех видов автотестов на **Ubuntu**.
2. Теоретические основы комплексного тестирования ПО (для защиты Лабораторной работы № 7).
3. Подробный разбор каждого файла тестирования и логики его блоков кода.

---

## 1. Запуск проекта и тестов на Ubuntu

### 1.1. Подготовка системы и установка зависимостей
Откройте терминал на Ubuntu (22.04 / 24.04 / 26.04) и установите Python, Git и браузер Chromium/Chrome (необходим для Selenium-тестов):

```bash
sudo apt-get update
sudo apt-get install -y python3 python3-venv python3-pip git curl wget
```

Для запуска **Selenium-тестов** в headless-режиме установите Google Chrome (или Chromium):

```bash
# Вариант A — Google Chrome (amd64)
wget -q https://dl.google.com/linux/direct/google-chrome-stable_current_amd64.deb -O /tmp/chrome.deb
sudo apt-get install -y /tmp/chrome.deb
rm -f /tmp/chrome.deb

# Вариант B — Chromium (если нужен открытый пакет)
# sudo apt-get install -y chromium-browser chromium-chromedriver
```

### 1.2. Клонирование ветки `bot-tg` и настройка виртуального окружения
```bash
git clone -b bot-tg https://github.com/igorakop5/outrun-vpn-app.git outrun-vpn-bot
cd outrun-vpn-bot

python3 -m venv venv
source venv/bin/activate

pip install --upgrade pip
pip install -r requirements.txt
pip install pytest pytest-asyncio pytest-cov pytest-bdd selenium
```

### 1.3. Конфигурация `.env` и запуск проекта
Для локального запуска в режиме разработки (с SQLite и тестовой генерацией ключей без реального `sing-box`):

```bash
cp .env.example .env
```

Минимальные настройки в `.env` для локального теста:
```env
BOT_TOKEN=ваш_токен_от_BotFather
DATABASE_URL=sqlite+aiosqlite:///./outrun.db
VPN_BACKEND=singbox
XUI_PUBLIC_HOST=127.0.0.1
MOCK_MODE=true
ADMIN_IDS=ваш_telegram_id
```

Запуск Telegram-бота:
```bash
./venv/bin/python -m bot.main
```

Запуск веб-панели администратора (в отдельном окне терминала, откроется на `http://127.0.0.1:8088`):
```bash
./venv/bin/python -m web.admin_panel
```

> На боевом Ubuntu VPS для постоянной работы 24/7 используются systemd-сервисы `deploy/sing-box.service` и `deploy/outrun-bot.service` (подробности в [README.md](README.md)).

### 1.4. Запуск автотестов на Ubuntu (с подробным выводом и покрытием кода)

Благодаря настройкам в `pytest.ini` (`addopts = -v -s`), при запуске `pytest` в терминал автоматически выводится подробная диагностика того, какой модуль и сценарий проверяется в данный момент.

```bash
# Запуск всех тестов (Unit + BDD + GUI + Selenium + Load) с расчётом покрытия кода:
./venv/bin/pytest --cov=api --cov=bot --cov=db --cov=web --cov-report=term-missing
```

Запуск отдельных категорий тестов:
```bash
# Только юнит-тесты БД, SingBoxClient, XUIClient, i18n и планировщика:
./venv/bin/pytest tests/test_unit_database.py tests/test_unit_clients_and_i18n.py

# Только BDD-сценарии (Gherkin):
./venv/bin/pytest tests/test_bdd_scenarios.py

# Только GUI-тесты интерфейсов Telegram-ботов:
./venv/bin/pytest tests/test_gui_bot.py

# Только Selenium-тесты веб-панели (в headless-браузере):
./venv/bin/pytest tests/test_selenium_web.py

# Только нагрузочные тесты:
./venv/bin/pytest tests/test_load.py
```

Генерация HTML-отчёта о покрытии кода (после запуска появится папка `htmlcov/index.html`):
```bash
./venv/bin/pytest --cov=api --cov=bot --cov=db --cov=web --cov-report=html
```

---

## 2. Теория тестирования ПО (конспект для защиты ЛР № 7)

### 2.1. Пирамида и уровни тестирования
Комплексное тестирование строится по уровням:
1. **Модульное тестирование (Unit Testing)** — основа пирамиды: проверка отдельных функций, методов и классов в изоляции от внешних систем (сети, реального диска, Telegram API). Работает максимально быстро.
2. **Интеграционное / BDD-тестирование** — проверка взаимодействия нескольких модулей (например, БД + клиент ключей + бизнес-правила) в рамках законченных пользовательских сценариев.
3. **GUI / UI-тестирование** — проверка графического и командного интерфейса: структуры меню, кнопок, текстов, валидации форм и реакции на действия пользователя.
4. **Системное E2E-тестирование (Selenium)** — сквозная проверка приложения в реальном браузере от лица пользователя: открытие страницы, ввод данных в формы, клики по кнопкам, проверка итогового отображения на экране.
5. **Нагрузочное тестирование (Load / Performance Testing)** — оценка пропускной способности (`RPS`, `ops/s`), стабильности и времени отклика (`p95`) при большом количестве последовательных или конкурентных запросов.

### 2.2. Подходы по знанию системы
- **Чёрный ящик (Black Box)** — тестировщик проверяет соответствие входных данных и ожидаемых результатов без опоры на внутреннюю реализацию (используется в BDD, GUI, Selenium и при составлении тест-кейсов).
- **Белый ящик (White Box)** — тестирование с полным знанием кода, веток условий и путей выполнения; применяется в юнит-тестах и для анализа **Code Coverage**.
- **Серый ящик (Gray Box)** — комбинация обоих подходов (например, модульно-интеграционные тесты БД SQLite, когда мы знаем структуру таблиц и проверяем внешнее поведение API).

### 2.3. Паттерн Arrange–Act–Assert (AAA)
Стандартная структура юнит-теста состоит из трёх секций:
- **Arrange (Подготовка)** — создание тестовых объектов, фикстур, моков и начального состояния БД.
- **Act (Действие)** — вызов тестируемой функции или метода.
- **Assert (Проверка)** — сравнение фактического результата с ожидаемым через `assert`.

### 2.4. Тестовые дублёры (Test Doubles: Mock, Stub, Fake)
Чтобы юнит- и GUI-тесты не зависели от внешних серверов Telegram или `systemd`:
- **Mock (`AsyncMock`)** — имитация объекта (`Bot`, `CallbackQuery`, `Message`), которая фиксирует факт вызова методов и переданные аргументы (`assert_awaited_once`, `call_args`).
- **Fake** — облегчённая рабочая реализация зависимости, например изолированная временная БД SQLite в `tmp_path` или `FakeAsyncClient` вместо реального `httpx.AsyncClient`.
- **Stub / `mock_mode`** — заглушка, возвращающая предопределённый ответ (`SingBoxClient(mock_mode=True)` возвращает тестовую `vless://`-ссылку без обращения к `/etc/sing-box/config.json`).

### 2.5. Методология BDD (Behavior-Driven Development) и Gherkin
**BDD** (разработка через поведение) связывает бизнес-требования и автотесты с помощью человекочитаемого языка **Gherkin**. Сценарии описываются в `.feature`-файлах через ключевые слова:
- `Функционал` (`Feature`) — описание тестируемой возможности;
- `Сценарий` (`Scenario`) — конкретная пользовательская история;
- `Допустим` (`Given`) — предусловие (исходное состояние);
- `Когда` (`When`) — действие пользователя;
- `Тогда` / `И` (`Then` / `And`) — проверяемый результат.

Фреймворк `pytest-bdd` автоматически сопоставляет каждую строку `.feature`-файла с Python-функцией через декораторы `@given`, `@when`, `@then`.

### 2.6. Selenium WebDriver и явные ожидания
**Selenium** управляет настоящим браузером (Chrome/Edge) через протокол WebDriver (в Selenium 4 встроен `Selenium Manager`, автоматически подбирающий драйвер):
- В headless-режиме (`--headless=new`) браузер работает без графического окна, что удобно для серверов Ubuntu и CI.
- Для надёжности вместо жёстких пауз (`time.sleep`) применяются **явные ожидания `WebDriverWait(..., 10).until(EC.presence_of_element_located(...))`**, которые ждут появления элемента в DOM после HTTP-редиректа.

### 2.7. Покрытие кода (Code Coverage) и нагрузочные метрики
- **Code Coverage (`pytest-cov`)**: процент исполняемых строк (statements), выполненных при прогоне тестов:
  `Cover = (Выполненные строки / Всего строк) × 100%`.
  Рекомендуемый порог для проектов — не менее `70%`.
- **Нагрузочные метрики**:
  - `ops/s` или `RPS` (Requests Per Second) — число операций/запросов в секунду;
  - `p95` (95-й перцентиль) — время, в которое укладываются 95% самых быстрых запросов (показывает реальную задержку под нагрузкой без искажения единичными выбросами).

---

## 3. Подробный разбор тестовых файлов и блоков кода

### `pytest.ini`
Конфигурация `pytest`:
- `pythonpath = .` — позволяет импортировать пакеты `api`, `bot`, `db`, `web` из корня проекта.
- `addopts = -v -s` — включает подробный вывод названий каждого теста (`-v`) и отображение диагностических `print(...)` сообщений в терминале (`-s`).
- `asyncio_default_fixture_loop_scope = function` — задаёт область цикла событий `asyncio` на уровне каждой тестовой функции.

### `tests/conftest.py` — общие фикстуры
- **Блок 1 (`sys.path`):** добавляет корень репозитория в пути поиска модулей Python.
- **Блок 2 (`db`):** создаёт чистую временную БД SQLite в каталоге `tmp_path`, инициализирует все таблицы и миграции (`await database.init()`), передаёт её в тест и после завершения закрывает движок (`await database.engine.dispose()`).
- **Блок 3 (`singbox_config_path`):** генерирует временный `singbox_config.json` со структурой `VLESS + Reality` (`vk-portal.net`, пустой список `users`) для безопасного тестирования `SingBoxClient`.

### `tests/test_unit_database.py` — юнит-тесты БД SQLite (`db/database.py`)
- **Блок 1 (`test_init_creates_default_promos`):** проверяет, что при первом запуске `Database.init()` создаёт стартовые промокоды `OUTRUN3` и `CYBER20`.
- **Блок 2 (`test_upsert_user_and_update_profile`):** проверяет первичную регистрацию пользователя (`is_new=True`) и обновление `username`/`full_name` при повторном вызове без перезаписи выбранного языка.
- **Блок 3 (`test_referral_discount_and_reward_claim`):** проверяет начисление скидки `-15%` приглашённому другу, запрет самореферала (`referred_by == tg_id`) и гарантию, что бонус `+7` дней пригласившему выдаётся ровно один раз.
- **Блок 4 (`test_subscriptions_lifecycle_extend_and_expire`):** проверяет фильтрацию активных подписок, продление (`extend_latest_subscription`) и деактивацию просроченных (`deactivate_expired`).
- **Блок 5 (`test_promo_create_redeem_limits_and_stats`):** проверяет создание и обновление промокодов, запрет повторного использования одним пользователем (`promo_already_used`), исчерпание лимита `max_uses` (`promo_not_found`), скидочные промокоды, флаг `trial_used` и счётчики `get_stats()`.

### `tests/test_unit_clients_and_i18n.py` — юнит-тесты клиентов, локализации и планировщика
- **Блок 1 (`test_singbox_client_add_idempotent_and_delete`):** проверяет генерацию чистой ссылки `vless://` (с `flow=xtls-rprx-vision`, `sni=vk-portal.net`, без `support-x25519mlkem768`), защиту от дублирования UUID в `config.json`, вызов `systemctl restart` (через мок `_run_cmd`) и удаление/отключение пользователя.
- **Блок 2 (`test_singbox_client_mock_and_error_cases`):** проверяет `mock_mode=True` и корректные исключения `FileNotFoundError` (если нет файла конфига) и `RuntimeError` (если не задан `SINGBOX_PUBLIC_KEY`).
- **Блок 3 (`test_xui_client_mock_and_vless_builder`):** проверяет `mock_mode` и построитель ссылки `_build_vless_link` для резервного бэкенда `3x-ui`.
- **Блок 4 (`test_xui_client_http_v3_and_v2_fallback`):** с помощью `FakeAsyncClient` (подмена `httpx.AsyncClient`) проверяет полный цикл работы с `3x-ui` API v3: логин с CSRF, получение inbound, добавление клиента, замену `127.0.0.1` на публичный IP и удаление.
- **Блок 5 (`test_i18n_detect_lang_and_completeness`):** проверяет автоопределение языка `detect_lang()` (включая `kk -> ru`, `None -> en`) и наличие всех ключей во всех 5 языках (`ru`, `en`, `es`, `zh`, `ar`).
- **Блок 6 (`test_scheduler_notify_expiring_once_per_day`):** проверяет, что `notify_expiring()` отправляет уведомление истекающей подписке строго 1 раз в сутки и не спамит новые подписки моложе 12 часов.

### `tests/features/vpn_bot.feature` и `tests/test_bdd_scenarios.py` — BDD-тесты
- **`.feature`-файл:** содержит 3 бизнес-сценария на русском языке в синтаксисе Gherkin (активация триала, промокод с лимитом, реферальная программа).
- **Блоки 1–5 (`test_bdd_scenarios.py`):** связывают сценарии через `scenarios(...)`, создают изолированный контекст `BddContext` с собственной SQLite БД и реализуют шаги `@given`, `@when`, `@then` для сквозной проверки бизнес-правил.

### `tests/test_gui_bot.py` — GUI-тесты Telegram-ботов
- **Блок 1 (`_fake_user`, `_fake_call`, `_fake_state`):** фабрики мок-объектов Telegram для имитации нажатий кнопок и сообщений.
- **Блок 2 (`test_keyboards_contain_expected_buttons`):** проверяет кнопки `main_menu_kb` (появление/скрытие триала), расчёт скидки `-20%` в `plans_kb`, кнопки `Android/Windows/macOS` в `download_kb`, отметки языков и 4 кнопки FAQ.
- **Блок 3 (`test_gui_full_user_and_admin_flows`):** последовательно прогоняет все экраны основного бота (`/start`, смена языка, скачивание, инструкция, пустые ключи, триал и повторный алерт, инвойс Stars и `successful_payment`, промокоды, `/addpromo`, `/promos`, `/stats`, `/refund`).
- **Блок 4 (`test_support_bot_faq_and_ticket_routing`):** проверяет `/start`, FAQ и двустороннюю пересылку тикета поддержки по тегу `#u<tg_id>` через `Reply`.

### `tests/test_selenium_web.py` — Selenium-тесты веб-панели (`web/admin_panel.py`)
- **Блоки 1–3:** поднимают в фоновом потоке реальный HTTP-сервер `aiohttp` (`create_web_app`) с тестовой БД SQLite и запускают headless-браузер Chrome/Edge на весь модуль.
- **Блок 4 (`test_selenium_dashboard_stats_and_downloads`):** открывает главную страницу панели, проверяет заголовок, счётчик пользователей `#stat-users` из SQLite и ссылки скачивания APK/EXE/ZIP.
- **Блок 5 (`test_selenium_create_promo_positive_and_negative`):** тестирует валидацию пустого кода и скидки `> 100%` (`#alert-error`), затем создаёт промокод `SELENIUM15` через форму и проверяет появление строки `+15%` и `0 / 50` в таблице `#promos-table`.

### `tests/test_load.py` — нагрузочные тесты
- **Блок 1 (`test_load_sqlite_500_users_and_subscriptions`):** последовательно записывает 500 пользователей в SQLite, проверяет итоговый счётчик и укладывается в порог `< 15 c`.
- **Блок 2 (`test_load_singbox_1000_keys_generation`):** генерирует 1 000 VLESS-ключей подряд и вычисляет 95-й перцентиль задержки (`p95`).
- **Блок 3 (`test_load_web_admin_300_concurrent_requests`):** с помощью `asyncio.Semaphore(30)` и `aiohttp.ClientSession` отправляет 300 конкурентных HTTP GET-запросов к `/api/stats`, проверяя 100% ответов `HTTP 200`, итоговый `RPS` и `p95`.

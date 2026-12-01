# 🚀 Outrun VPN — Telegram Bot

Telegram-бот для продажи и выдачи подписок на VPN-сервис **Outrun VPN** (**VLESS + Reality**, `TCP` + `xtls-rprx-vision`).  
Оплата через **Telegram Stars ⭐** — встроенная валюта Telegram, работает без внешних платёжных систем.

---

## Архитектура

```text
outrun-vpn-bot/
├── api/
│   ├── singbox_client.py  # Прямое управление sing-box (config.json + systemctl)
│   └── xui_client.py      # Альтернативный HTTP-клиент для панели 3x-ui (опционально)
├── bot/
│   ├── main.py            # Точка входа, меню, Stars, триал, промокоды, рефералы, админка
│   ├── i18n.py            # Мультиязычность (ru, en, es, zh, ar)
│   ├── scheduler.py       # Фоновая очистка каждый час + утренние уведомления раз в сутки
│   └── support_bot.py     # Бот поддержки (@OutrunSupport_BOT) с FAQ и тикетами
├── db/
│   └── database.py        # SQLAlchemy async (SQLite / PostgreSQL)
├── deploy/
│   ├── install_vps.sh     # Скрипт развёртывания на Ubuntu VPS
│   ├── outrun-bot.service # systemd-юнит бота
│   └── sing-box.service   # systemd-юнит VPN-сервера sing-box
├── .env.example           # Пример конфигурации
├── docker-compose.yml     # Docker Compose (бот + PostgreSQL)
├── Dockerfile
└── requirements.txt
```

## Функциональность

| Возможность | Статус |
|---|---|
| Прямая интеграция с `sing-box` (VLESS + Reality, без 3x-ui) | ✅ |
| Опциональная совместимость с `3x-ui` (`VPN_BACKEND=xui`) | ✅ |
| Оплата через Telegram Stars ⭐ | ✅ |
| Бесплатный триал на 3 дня | ✅ |
| Промокоды (на дни и на % скидки) | ✅ |
| Реферальная система (-15% другу, +7 дней пригласившему) | ✅ |
| 5 языков интерфейса (RU, EN, ES, ZH, AR, автоопределение) | ✅ |
| Прямые ссылки на клиент OutrunVPN (Android, Windows, macOS) | ✅ |
| Утренние напоминания об истечении подписки (раз в сутки в 10:00 МСК) | ✅ |
| Автоудаление просроченных ключей каждый час | ✅ |
| Встроенный бот поддержки с тикетами | ✅ |

---

## Быстрый старт

### 1. Настройка бота в BotFather

1. Создай бота: `/newbot`
2. Включи оплату Stars: `/mybots` → твой бот → **Payments** → **Telegram Stars**
3. Скопируй токен бота (и при необходимости создай второго бота для поддержки).

### 2. Конфигурация `.env`

```bash
cp .env.example .env
# Заполни .env своими значениями
```

Основные переменные в `.env`:

```env
BOT_TOKEN=1234567890:AAExxxxxxxx
ADMIN_IDS=1496253142

VPN_BACKEND=singbox
SINGBOX_CONFIG_PATH=/etc/sing-box/config.json
SINGBOX_BIN=/usr/local/bin/sing-box
SINGBOX_SERVICE=sing-box
SINGBOX_PUBLIC_KEY=your_reality_public_key
SINGBOX_INBOUND_TAG=vless-in
SINGBOX_FINGERPRINT=chrome
XUI_PUBLIC_HOST=your_server_ip

SUPPORT_BOT_TOKEN=your_support_bot_token
SUPPORT_BOT_USERNAME=OutrunSupport_BOT
NOTIFY_MORNING_HOUR=10
```

### 3. Запуск на VPS (systemd) или локально

```bash
python3 -m venv venv
./venv/bin/pip install -r requirements.txt
./venv/bin/python -m bot.main
```

Для автозапуска 24/7 на Ubuntu VPS используются юниты `deploy/sing-box.service` и `deploy/outrun-bot.service`.

---

## Команды бота

### Пользовательские команды

| Команда | Описание |
|---|---|
| `/start` | Главное меню (также поддерживает реферальные ссылки вида `/start ref_<tg_id>`) |

### Команды администратора

Доступны только пользователям, чей Telegram ID указан в переменной `ADMIN_IDS` в `.env` (через запятую, без `@`).

#### Основной бот (`@OutVPNrun_bot`)

| Команда | Формат и параметры | Описание и пример |
|---|---|---|
| `/stats` | `/stats` | Показывает статистику: всего пользователей, активных подписок и общее число оформленных подписок. |
| `/addpromo` (дни) | `/addpromo <КОД> days <ДНИ> [ЛИМИТ]` | Создаёт или обновляет промокод на бесплатные дни VPN (регистр кода автоматически переводится в верхний; `ЛИМИТ` по умолчанию `100`).<br>Пример: `/addpromo OUTRUN7 days 7 50` |
| `/addpromo` (скидка) | `/addpromo <КОД> discount <ПРОЦЕНТ> [ЛИМИТ]` | Создаёт или обновляет промокод на скидку в процентах на следующую покупку (`ЛИМИТ` по умолчанию `100`).<br>Пример: `/addpromo SALE25 discount 25 100` |
| `/promos` | `/promos` | Выводит список всех промокодов, их бонус и счётчик активаций (`used_count/max_uses`). |
| `/refund` | `/refund <tg_id> <charge_id>` | Оформляет полный возврат платежа в **Telegram Stars** пользователю по его ID и идентификатору транзакции.<br>Пример: `/refund 1496253142 stx_abc123` |

> Примечание: при первом запуске пустой БД автоматически создаются два стартовых промокода: `OUTRUN3` (+3 дня, лимит 500) и `CYBER20` (-20%, лимит 500).

#### Бот поддержки (`@OutrunSupport_BOT`)

| Действие | Как работает |
|---|---|
| **Ответ клиенту по тикету** | Когда пользователь пишет в `@OutrunSupport_BOT`, все админы из `ADMIN_IDS` получают пересланное сообщение с тегом `#u<tg_id>`. Чтобы ответить клиенту, достаточно сделать **Reply (Ответить)** на это сообщение (текстом или медиафайлом) — бот перешлёт ответ пользователю. |

---

## Тарифы (настройка)

Тарифы хранятся в `bot/main.py` в словаре `PLANS`:

```python
PLANS = {
    "1m":  {"title_key": "plan_1m",  "label": "1 month (Starter)",   "stars": 100, "days": 30},
    "3m":  {"title_key": "plan_3m",  "label": "3 months (Popular)",  "stars": 250, "days": 90},
    "6m":  {"title_key": "plan_6m",  "label": "6 months (Pro)",      "stars": 450, "days": 180},
    "12m": {"title_key": "plan_12m", "label": "12 months (Infinity)", "stars": 800, "days": 365},
}
```

> **Справка:** вывод Telegram Stars доступен через [Fragment](https://fragment.com/).

---

## Технический стек

- **Python 3.12+** / **aiogram 3.x** — асинхронный Telegram Bot API
- **sing-box** — VPN-сервер (VLESS + Reality + `xtls-rprx-vision`)
- **SQLAlchemy 2.0 async** — ORM, поддержка SQLite и PostgreSQL
- **httpx** — HTTP-клиент для опционального бэкенда `3x-ui`

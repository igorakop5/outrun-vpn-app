# 🚀 Outrun VPN — Telegram Bot

Telegram-бот для продажи подписок на VPN-сервис **Outrun VPN** (VLESS + xHTTP).  
Оплата через **Telegram Stars ⭐** — встроенная валюта Telegram, работает без внешних платёжных систем.

---

## Архитектура

```
outrun-vpn-bot/
├── bot/
│   ├── main.py          # Точка входа, хендлеры Telegram
│   └── scheduler.py     # Фоновые задачи (уведомления, деактивация)
├── db/
│   └── database.py      # SQLAlchemy async (SQLite / PostgreSQL)
├── api/
│   └── xui_client.py    # HTTP-клиент для 3x-ui панели
├── .env.example         # Пример конфигурации
├── docker-compose.yml   # Docker Compose (бот + PostgreSQL)
├── Dockerfile
└── requirements.txt
```

## Функциональность

| Возможность | Статус |
|---|---|
| Оплата через Telegram Stars ⭐ | ✅ |
| Автоматическая выдача VLESS-ключа | ✅ |
| Ссылка на скачивание + инструкция | ✅ |
| Просмотр активных подписок | ✅ |
| Уведомление за 3 дня до истечения | ✅ |
| Деактивация просроченных ключей | ✅ |
| Команды администратора (stats, refund) | ✅ |
| SQLite (dev) / PostgreSQL (prod) | ✅ |
| Docker Compose | ✅ |

---

## Быстрый старт

### 1. Настройка бота в BotFather

1. Создай бота: `/newbot`
2. Включи оплату Stars: `/mybots` → твой бот → **Payments** → **Telegram Stars**
3. Скопируй токен бота.

### 2. Настройка 3x-ui

1. Установи [3x-ui](https://github.com/MHSanaei/3x-ui) на VPS
2. Создай **inbound** с протоколом VLESS и транспортом xHTTP
3. Запомни номер inbound (обычно `1`)

### 3. Конфигурация

```bash
cp .env.example .env
# Заполни .env своими значениями
```

Обязательные переменные в `.env`:

```env
BOT_TOKEN=1234567890:AAExxxxxxxx          # Токен бота
XUI_URL=http://1.2.3.4:54321              # URL 3x-ui панели
XUI_USERNAME=admin
XUI_PASSWORD=your_password
XUI_INBOUND_ID=1                          # ID inbound в 3x-ui
ADMIN_IDS=123456789                       # Твой Telegram ID
```

### 4. Запуск через Docker Compose (рекомендуется)

```bash
docker compose up -d --build
```

Бот запустится вместе с PostgreSQL. Таблицы создадутся автоматически.

### 5. Локальный запуск (разработка)

```bash
pip install -r requirements.txt
python -m bot.main
```

При локальном запуске используется SQLite (`outrun.db` в папке проекта).

---

## Команды бота

| Команда | Описание |
|---|---|
| `/start` | Главное меню |

### Команды администратора

| Команда | Описание |
|---|---|
| `/stats` | Статистика (пользователи, подписки) |
| `/refund <tg_id> <charge_id>` | Возврат Stars пользователю |

---

## Тарифы (настройка)

Тарифы хранятся в `bot/main.py` в словаре `PLANS`:

```python
PLANS = {
    "1m":  {"label": "1 месяц",    "stars": 100,  "days": 30},
    "3m":  {"label": "3 месяца",   "stars": 250,  "days": 90},
    "6m":  {"label": "6 месяцев",  "stars": 450,  "days": 180},
    "12m": {"label": "12 месяцев", "stars": 800,  "days": 365},
}
```

Измени цены в звёздах (`stars`) по своему усмотрению.

> **Справка:** 1 Telegram Star ≈ $0.013 USD. Вывод Stars в рубли доступен через [Fragment](https://fragment.com/).

---

## Технический стек

- **Python 3.12**
- **aiogram 3.x** — асинхронная работа с Telegram Bot API
- **SQLAlchemy 2.0 async** — ORM, поддержка SQLite и PostgreSQL
- **httpx** — HTTP-клиент для 3x-ui API
- **Docker + PostgreSQL** — продакшн-окружение

---

## Дорожная карта

- [ ] Поддержка нескольких нод (балансировка)
- [ ] Личный кабинет с графиком потребления трафика
- [ ] Реферальная система
- [ ] Платёжный шлюз для крипты (Cryptomus / NOWPayments)
- [ ] Android / Windows / Linux клиент

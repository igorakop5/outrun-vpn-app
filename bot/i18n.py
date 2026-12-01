"""
🌐 Outrun VPN — Модуль мультиязычности (5 самых популярных языков)
Языки: Русский (ru), English (en), Español (es), 中文 (zh), العربية (ar)
"""

from __future__ import annotations

LANGUAGES = {
    "ru": "🇷🇺 Русский",
    "en": "🇬🇧 English",
    "es": "🇪🇸 Español",
    "zh": "🇨🇳 中文",
    "ar": "🇸🇦 العربية",
}

DEFAULT_LANG = "en"


def detect_lang(tg_lang_code: str | None) -> str:
    """Автоматически определяет один из 5 языков по коду языка Telegram-аккаунта."""
    if not tg_lang_code:
        return DEFAULT_LANG
    code = tg_lang_code.lower().split("-")[0].split("_")[0]
    if code in ("ru", "be", "kk", "ky", "uz", "tg", "tk"):
        return "ru"
    if code in ("es", "ca", "gl"):
        return "es"
    if code in ("zh", "yue"):
        return "zh"
    if code == "ar":
        return "ar"
    return "en"


TRANSLATIONS: dict[str, dict[str, str]] = {
    "ru": {
        "welcome": (
            "⚡ <b>Ｏ Ｕ Ｔ Ｒ Ｕ Ｎ   Ｖ Ｐ Ｎ</b> ⚡\n"
            "<i>SYNTHWAVE • CYBER TUNNEL • VLESS</i>\n"
            "━━━━━━━━━━━━━━━━━━━━━━━━━\n"
            "👋 Приветствую, <b>{name}</b>!\n\n"
            "Добро пожаловать в защищённый скоростной туннель нового поколения.\n\n"
            "🌐 <b>Сеть:</b> Премиальные ноды 10 Gbps (NL, DE, FI, US)\n"
            "🛡 <b>Протокол:</b> VLESS + Reality (xtls-rprx-vision)\n"
            "⚡ <b>Шифрование:</b> Военный стандарт, 0 логов\n"
            "📊 <b>Пинг:</b> Сверхнизкий (&lt; 25 ms)\n"
            "{discount_line}"
            "\n<i>Выбери действие в меню терминала:</i>"
        ),
        "discount_line": "\n🎟 <b>Активная скидка на следующую покупку:</b> <code>-{discount}%</code>\n",
        "btn_buy": "⚡ Активировать доступ (Stars ⭐)",
        "btn_trial": "🎁 Тест бесплатно (3 дня)",
        "btn_mykeys": "🔑 Мои ключи",
        "btn_download": "🚀 Скачать клиент",
        "btn_promo": "🎟 Промокод",
        "btn_referral": "👥 Рефералы (+7 дн.)",
        "btn_instruction": "📖 Инструкция",
        "btn_support": "🔮 Поддержка",
        "btn_lang": "🌐 Язык: RU",
        "btn_back": "⬅️ Назад в терминал",
        "btn_cancel_invoice": "❌ Отменить / Вернуться в меню",
        "btn_pay": "⭐ Заплатить {stars} Stars",
        "btn_all_releases": "📦 Все релизы (GitHub)",
        "btn_main_menu": "🏠 Главное меню",
        "download_screen": (
            "🚀 <b>СКАЧАТЬ OUTRUNVPN</b>\n"
            "━━━━━━━━━━━━━━━━━━━━━━━━━\n"
            "Выбери свою платформу для загрузки актуальной версии:\n\n"
            "• <b>Android:</b> <code>.apk</code> (Universal / arm64-v8a)\n"
            "• <b>Windows:</b> <code>Setup.exe</code> (или Portable на GitHub)\n"
            "• <b>macOS:</b> <code>.zip</code>"
        ),
        "buy_header": (
            "💳 <b>ВЫБОР КИБЕР-ТАРИФА</b>\n"
            "━━━━━━━━━━━━━━━━━━━━━━━━━\n"
            "Оплата мгновенно через <b>Telegram Stars ⭐</b>.\n"
            "Все тарифы включают безлимитный трафик до 10 Gbps.\n"
            "{discount_line}"
            "\n<i>Выбери подходящий период:</i>"
        ),
        "plan_1m": "⚡ 1 МЕСЯЦ • STARTER",
        "plan_3m": "⚡ 3 МЕСЯЦА • POPULAR 🔥",
        "plan_6m": "⚡ 6 МЕСЯЦЕВ • PRO 💎",
        "plan_12m": "⚡ 12 МЕСЯЦЕВ • INFINITY 👑",
        "invoice_title": "Outrun VPN — {label}",
        "invoice_desc": "⚡ Подписка Outrun VPN на {label}. Скоростной туннель VLESS + Reality.",
        "invoice_cancelled": "Оплата отменена",
        "payment_success": (
            "🎉 <b>ДОСТУП АКТИВИРОВАН! СТАТУС: ONLINE 🟢</b>\n"
            "━━━━━━━━━━━━━━━━━━━━━━━━━\n"
            "📦 Тариф: <b>{label}</b>\n"
            "📅 Активен до: <code>{expire} UTC</code>\n"
            "⚡ Протокол: <code>VLESS + Reality</code>\n\n"
            "🔑 <b>Твой VPN-ключ (нажми для копирования):</b>\n"
            "<code>{vless}</code>\n\n"
            "<b>Как подключиться:</b>\n"
            "1. Скопируй ключ выше 👆\n"
            "2. Открой <b>OutrunVPN</b> и нажми <b>«Вставить из буфера»</b>\n"
            "3. Нажми неоновую кнопку <b>⚡ POWER</b>!"
        ),
        "trial_already_used": "⚠️ Ты уже использовал бесплатный тестовый период. Выбери тариф или пригласи друга!",
        "trial_success": (
            "🎁 <b>ТЕСТОВЫЙ ДОСТУП АКТИВИРОВАН (3 ДНЯ)!</b>\n"
            "━━━━━━━━━━━━━━━━━━━━━━━━━\n"
            "📅 Действует до: <code>{expire} UTC</code>\n"
            "⚡ Протокол: <code>VLESS + Reality</code>\n\n"
            "🔑 <b>Твой тестовый VPN-ключ:</b>\n"
            "<code>{vless}</code>\n\n"
            "Открой <b>OutrunVPN</b> → <b>«Вставить из буфера»</b> → <b>⚡ POWER</b>!"
        ),
        "mykeys_empty": (
            "🔑 <b>ТЕРМИНАЛ КЛЮЧЕЙ</b>\n"
            "━━━━━━━━━━━━━━━━━━━━━━━━━\n"
            "У тебя пока нет активных подключений.\n\n"
            "Активируй бесплатный тест на 3 дня или выбери тариф 👇"
        ),
        "mykeys_header": "🔑 <b>ТЕРМИНАЛ КЛЮЧЕЙ • АКТИВНЫЕ ДОСТУПЫ</b>\n━━━━━━━━━━━━━━━━━━━━━━━━━\n\n",
        "mykeys_item": (
            "<b>{idx}. {label} 🟢 ONLINE</b>\n"
            "⏳ Осталось: <b>{days} дн.</b> (до <code>{expire}</code>)\n"
            "🔑 <b>Ключ (кликни для копирования):</b>\n"
            "<code>{vless}</code>\n\n"
        ),
        "instruction": (
            "📖 <b>КИБЕР-ИНСТРУКЦИЯ • 1-CLICK ПОДКЛЮЧЕНИЕ</b>\n"
            "━━━━━━━━━━━━━━━━━━━━━━━━━\n"
            "Приложение <b>OutrunVPN</b> создано для подключения за секунды:\n\n"
            "<b>1. 🚀 Скачай приложение</b>\n"
            "Выбери версию для <b>Android, Windows или macOS</b> по кнопкам ниже.\n\n"
            "<b>2. 🔑 Скопируй ключ</b>\n"
            "В разделе <b>«🔑 Мои ключи»</b> нажми на ключ <code>vless://...</code> — он скопируется.\n\n"
            "<b>3. ⚡ 1-Click импорт</b>\n"
            "Открой <b>OutrunVPN</b> и нажми <b>«📋 Вставить из буфера»</b>.\n\n"
            "<b>4. 🟢 Неоновый старт</b>\n"
            "Нажми центральную кнопку <b>⚡ POWER</b> — статус станет <code>CONNECTED</code>!\n\n"
            "━━━━━━━━━━━━━━━━━━━━━━━━━\n"
            "💬 <i>Поддержка:</i> @{support}"
        ),
        "promo_prompt": (
            "🎟 <b>АКТИВАЦИЯ ПРОМОКОДА</b>\n"
            "━━━━━━━━━━━━━━━━━━━━━━━━━\n"
            "Отправь промокод ответным сообщением.\n"
            "<i>Например:</i> <code>OUTRUN3</code>"
        ),
        "promo_not_found": "❌ Промокод <code>{code}</code> не найден или истёк.",
        "promo_already_used": "⚠️ Ты уже активировал промокод <code>{code}</code>.",
        "promo_days_success": (
            "🎉 <b>ПРОМОКОД АКТИВИРОВАН!</b>\n"
            "━━━━━━━━━━━━━━━━━━━━━━━━━\n"
            "🎁 Начислено: <b>+{value} дн.</b> бесплатного VPN!\n"
            "📅 Активен до: <code>{expire} UTC</code>\n\n"
            "🔑 <b>Твой VPN-ключ:</b>\n"
            "<code>{vless}</code>"
        ),
        "promo_discount_success": (
            "🎉 <b>ПРОМОКОД АКТИВИРОВАН!</b>\n"
            "━━━━━━━━━━━━━━━━━━━━━━━━━\n"
            "💎 Скидка <b>-{value}%</b> применена к твоей следующей покупке!\n"
            "Нажми <b>«⚡ Активировать доступ»</b>, чтобы выбрать тариф со скидкой."
        ),
        "referral_text": (
            "👥 <b>РЕФЕРАЛЬНАЯ ПРОГРАММА</b>\n"
            "━━━━━━━━━━━━━━━━━━━━━━━━━\n"
            "Приглашай друзей и получай <b>бесплатные дни VPN</b>!\n\n"
            "🎁 <b>Условия:</b>\n"
            "• Друг получает <b>-15% скидку</b> на первую покупку.\n"
            "• После его первой оплаты ты автоматически получаешь <b>+7 дней</b> подписки!\n\n"
            "📊 <b>Твоя статистика:</b>\n"
            "• Приглашено друзей: <b>{count}</b>\n"
            "• Заработано дней: <b>+{days} дн.</b>\n\n"
            "🔗 <b>Твоя ссылка (нажми для копирования):</b>\n"
            "<code>{link}</code>"
        ),
        "referral_welcome_bonus": "🎁 Ты перешёл по приглашению друга — активирована <b>скидка -15%</b> на первую покупку!\n\n",
        "referral_reward_notify": (
            "🎉 <b>РЕФЕРАЛЬНЫЙ БОНУС!</b>\n"
            "Твой приглашённый друг оплатил подписку!\n"
            "Тебе начислено <b>+7 дней</b> бесплатного VPN! 🚀"
        ),
        "choose_lang": (
            "🌐 <b>ВЫБОР ЯЗЫКА / SELECT LANGUAGE</b>\n"
            "━━━━━━━━━━━━━━━━━━━━━━━━━\n"
            "Выбери удобный язык интерфейса:"
        ),
        "lang_changed": "✅ Язык изменён на: <b>Русский</b> 🇷🇺",
        "xui_error": "⚠️ <b>Ошибка создания ключа!</b> Мы уже уведомили поддержку. Чек: <code>{charge}</code>",
    },

    "en": {
        "welcome": (
            "⚡ <b>Ｏ Ｕ Ｔ Ｒ Ｕ Ｎ   Ｖ Ｐ Ｎ</b> ⚡\n"
            "<i>SYNTHWAVE • CYBER TUNNEL • VLESS</i>\n"
            "━━━━━━━━━━━━━━━━━━━━━━━━━\n"
            "👋 Welcome, <b>{name}</b>!\n\n"
            "Welcome to the next-gen high-speed encrypted cyber tunnel.\n\n"
            "🌐 <b>Network:</b> Premium 10 Gbps nodes (NL, DE, FI, US)\n"
            "🛡 <b>Protocol:</b> VLESS + Reality (xtls-rprx-vision)\n"
            "⚡ <b>Security:</b> Military-grade encryption, strict zero-logs\n"
            "📊 <b>Latency:</b> Ultra-low ping (&lt; 25 ms)\n"
            "{discount_line}"
            "\n<i>Choose an action below:</i>"
        ),
        "discount_line": "\n🎟 <b>Active discount on next order:</b> <code>-{discount}%</code>\n",
        "btn_buy": "⚡ Get Access (Stars ⭐)",
        "btn_trial": "🎁 Free Trial (3 Days)",
        "btn_mykeys": "🔑 My Keys",
        "btn_download": "🚀 Download App",
        "btn_promo": "🎟 Promo Code",
        "btn_referral": "👥 Referrals (+7 Days)",
        "btn_instruction": "📖 Guide",
        "btn_support": "🔮 Support",
        "btn_lang": "🌐 Language: EN",
        "btn_back": "⬅️ Back to Terminal",
        "btn_cancel_invoice": "❌ Cancel / Back to Menu",
        "btn_pay": "⭐ Pay {stars} Stars",
        "btn_all_releases": "📦 All Releases (GitHub)",
        "btn_main_menu": "🏠 Main Menu",
        "download_screen": (
            "🚀 <b>DOWNLOAD OUTRUNVPN</b>\n"
            "━━━━━━━━━━━━━━━━━━━━━━━━━\n"
            "Select your platform to download the latest release:\n\n"
            "• <b>Android:</b> <code>.apk</code> (Universal / arm64-v8a)\n"
            "• <b>Windows:</b> <code>Setup.exe</code> (or Portable on GitHub)\n"
            "• <b>macOS:</b> <code>.zip</code>"
        ),
        "buy_header": (
            "💳 <b>CHOOSE YOUR PLAN</b>\n"
            "━━━━━━━━━━━━━━━━━━━━━━━━━\n"
            "Instant payment via <b>Telegram Stars ⭐</b>.\n"
            "All plans include unlimited 10 Gbps bandwidth.\n"
            "{discount_line}"
            "\n<i>Select duration:</i>"
        ),
        "plan_1m": "⚡ 1 MONTH • STARTER",
        "plan_3m": "⚡ 3 MONTHS • POPULAR 🔥",
        "plan_6m": "⚡ 6 MONTHS • PRO 💎",
        "plan_12m": "⚡ 12 MONTHS • INFINITY 👑",
        "invoice_title": "Outrun VPN — {label}",
        "invoice_desc": "⚡ Outrun VPN subscription for {label}. High-speed VLESS + Reality tunnel.",
        "invoice_cancelled": "Payment cancelled",
        "payment_success": (
            "🎉 <b>ACCESS ACTIVATED! STATUS: ONLINE 🟢</b>\n"
            "━━━━━━━━━━━━━━━━━━━━━━━━━\n"
            "📦 Plan: <b>{label}</b>\n"
            "📅 Valid until: <code>{expire} UTC</code>\n"
            "⚡ Protocol: <code>VLESS + Reality</code>\n\n"
            "🔑 <b>Your VPN Key (tap to copy):</b>\n"
            "<code>{vless}</code>\n\n"
            "<b>How to connect:</b>\n"
            "1. Copy the key above 👆\n"
            "2. Open <b>OutrunVPN</b> and click <b>«Paste from Clipboard»</b>\n"
            "3. Hit the neon <b>⚡ POWER</b> button!"
        ),
        "trial_already_used": "⚠️ You have already used your free 3-day trial. Choose a plan or invite a friend!",
        "trial_success": (
            "🎁 <b>FREE TRIAL ACTIVATED (3 DAYS)!</b>\n"
            "━━━━━━━━━━━━━━━━━━━━━━━━━\n"
            "📅 Valid until: <code>{expire} UTC</code>\n"
            "⚡ Protocol: <code>VLESS + Reality</code>\n\n"
            "🔑 <b>Your Trial VPN Key:</b>\n"
            "<code>{vless}</code>\n\n"
            "Open <b>OutrunVPN</b> → <b>«Paste from Clipboard»</b> → <b>⚡ POWER</b>!"
        ),
        "mykeys_empty": (
            "🔑 <b>KEY TERMINAL</b>\n"
            "━━━━━━━━━━━━━━━━━━━━━━━━━\n"
            "You have no active subscriptions yet.\n\n"
            "Activate your free 3-day trial or choose a plan below 👇"
        ),
        "mykeys_header": "🔑 <b>KEY TERMINAL • ACTIVE SUBSCRIPTIONS</b>\n━━━━━━━━━━━━━━━━━━━━━━━━━\n\n",
        "mykeys_item": (
            "<b>{idx}. {label} 🟢 ONLINE</b>\n"
            "⏳ Remaining: <b>{days} days</b> (until <code>{expire}</code>)\n"
            "🔑 <b>Key (tap to copy):</b>\n"
            "<code>{vless}</code>\n\n"
        ),
        "instruction": (
            "📖 <b>CYBER GUIDE • 1-CLICK SETUP</b>\n"
            "━━━━━━━━━━━━━━━━━━━━━━━━━\n"
            "<b>OutrunVPN</b> is built for effortless 1-click connection:\n\n"
            "<b>1. 🚀 Download the app</b>\n"
            "Pick your build for <b>Android, Windows, or macOS</b> below.\n\n"
            "<b>2. 🔑 Copy your key</b>\n"
            "Go to <b>«🔑 My Keys»</b> and tap your <code>vless://...</code> key to copy it.\n\n"
            "<b>3. ⚡ 1-Click Import</b>\n"
            "Open <b>OutrunVPN</b> and click <b>«📋 Paste from Clipboard»</b>.\n\n"
            "<b>4. 🟢 Neon Start</b>\n"
            "Tap the central <b>⚡ POWER</b> button — status turns neon green <code>CONNECTED</code>!\n\n"
            "━━━━━━━━━━━━━━━━━━━━━━━━━\n"
            "💬 <i>Support:</i> @{support}"
        ),
        "promo_prompt": (
            "🎟 <b>PROMO CODE ACTIVATION</b>\n"
            "━━━━━━━━━━━━━━━━━━━━━━━━━\n"
            "Reply with your promo code below.\n"
            "<i>Example:</i> <code>OUTRUN3</code>"
        ),
        "promo_not_found": "❌ Promo code <code>{code}</code> is invalid or expired.",
        "promo_already_used": "⚠️ You have already redeemed <code>{code}</code>.",
        "promo_days_success": (
            "🎉 <b>PROMO CODE REDEEMED!</b>\n"
            "━━━━━━━━━━━━━━━━━━━━━━━━━\n"
            "🎁 Bonus: <b>+{value} days</b> of free VPN!\n"
            "📅 Valid until: <code>{expire} UTC</code>\n\n"
            "🔑 <b>Your VPN Key:</b>\n"
            "<code>{vless}</code>"
        ),
        "promo_discount_success": (
            "🎉 <b>PROMO CODE REDEEMED!</b>\n"
            "━━━━━━━━━━━━━━━━━━━━━━━━━\n"
            "💎 A <b>-{value}% discount</b> has been applied to your next purchase!\n"
            "Tap <b>«⚡ Get Access»</b> to pick a discounted plan."
        ),
        "referral_text": (
            "👥 <b>REFERRAL PROGRAM</b>\n"
            "━━━━━━━━━━━━━━━━━━━━━━━━━\n"
            "Invite friends and earn <b>free VPN days</b>!\n\n"
            "🎁 <b>Rewards:</b>\n"
            "• Your friend gets <b>-15% OFF</b> their first purchase.\n"
            "• Once they pay, you automatically receive <b>+7 days</b> of VPN!\n\n"
            "📊 <b>Your Stats:</b>\n"
            "• Friends invited: <b>{count}</b>\n"
            "• Bonus days earned: <b>+{days} days</b>\n\n"
            "🔗 <b>Your Invite Link (tap to copy):</b>\n"
            "<code>{link}</code>"
        ),
        "referral_welcome_bonus": "🎁 Invited by a friend — <b>-15% discount</b> activated for your first purchase!\n\n",
        "referral_reward_notify": (
            "🎉 <b>REFERRAL REWARD!</b>\n"
            "Your invited friend just subscribed!\n"
            "You earned <b>+7 free days</b> of VPN! 🚀"
        ),
        "choose_lang": (
            "🌐 <b>SELECT LANGUAGE</b>\n"
            "━━━━━━━━━━━━━━━━━━━━━━━━━\n"
            "Choose your preferred language:"
        ),
        "lang_changed": "✅ Language set to: <b>English</b> 🇬🇧",
        "xui_error": "⚠️ <b>Key generation error!</b> Support has been notified. Charge ID: <code>{charge}</code>",
    },

    "es": {
        "welcome": (
            "⚡ <b>Ｏ Ｕ Ｔ Ｒ Ｕ Ｎ   Ｖ Ｐ Ｎ</b> ⚡\n"
            "<i>SYNTHWAVE • CYBER TUNNEL • VLESS</i>\n"
            "━━━━━━━━━━━━━━━━━━━━━━━━━\n"
            "👋 ¡Hola, <b>{name}</b>!\n\n"
            "Bienvenido al túnel cibernético cifrado de alta velocidad.\n\n"
            "🌐 <b>Red:</b> Nodos premium 10 Gbps (NL, DE, FI, US)\n"
            "🛡 <b>Protocolo:</b> VLESS + Reality (xtls-rprx-vision)\n"
            "⚡ <b>Seguridad:</b> Cifrado militar, cero registros\n"
            "📊 <b>Latencia:</b> Ping ultrabajo (&lt; 25 ms)\n"
            "{discount_line}"
            "\n<i>Elige una opción abajo:</i>"
        ),
        "discount_line": "\n🎟 <b>Descuento activo:</b> <code>-{discount}%</code>\n",
        "btn_buy": "⚡ Comprar Acceso (Stars ⭐)",
        "btn_trial": "🎁 Prueba Gratis (3 días)",
        "btn_mykeys": "🔑 Mis Claves",
        "btn_download": "🚀 Descargar App",
        "btn_promo": "🎟 Código Promo",
        "btn_referral": "👥 Referidos (+7 días)",
        "btn_instruction": "📖 Guía",
        "btn_support": "🔮 Soporte",
        "btn_lang": "🌐 Idioma: ES",
        "btn_back": "⬅️ Volver al Terminal",
        "btn_cancel_invoice": "❌ Cancelar / Volver",
        "btn_pay": "⭐ Pagar {stars} Stars",
        "btn_all_releases": "📦 Todos los lanzamientos (GitHub)",
        "btn_main_menu": "🏠 Menú Principal",
        "download_screen": (
            "🚀 <b>DESCARGAR OUTRUNVPN</b>\n"
            "━━━━━━━━━━━━━━━━━━━━━━━━━\n"
            "Elige tu plataforma para descargar la última versión:\n\n"
            "• <b>Android:</b> <code>.apk</code> (Universal / arm64-v8a)\n"
            "• <b>Windows:</b> <code>Setup.exe</code> (o Portable en GitHub)\n"
            "• <b>macOS:</b> <code>.zip</code>"
        ),
        "buy_header": (
            "💳 <b>ELIGE TU PLAN</b>\n"
            "━━━━━━━━━━━━━━━━━━━━━━━━━\n"
            "Pago instantáneo con <b>Telegram Stars ⭐</b>.\n"
            "Tráfico ilimitado a 10 Gbps en todos los planes.\n"
            "{discount_line}"
            "\n<i>Selecciona la duración:</i>"
        ),
        "plan_1m": "⚡ 1 MES • STARTER",
        "plan_3m": "⚡ 3 MESES • POPULAR 🔥",
        "plan_6m": "⚡ 6 MESES • PRO 💎",
        "plan_12m": "⚡ 12 MESES • INFINITY 👑",
        "invoice_title": "Outrun VPN — {label}",
        "invoice_desc": "⚡ Suscripción Outrun VPN ({label}). Túnel VLESS + Reality.",
        "invoice_cancelled": "Pago cancelado",
        "payment_success": (
            "🎉 <b>¡ACCESO ACTIVADO! ESTADO: ONLINE 🟢</b>\n"
            "━━━━━━━━━━━━━━━━━━━━━━━━━\n"
            "📦 Plan: <b>{label}</b>\n"
            "📅 Válido hasta: <code>{expire} UTC</code>\n"
            "⚡ Protocolo: <code>VLESS + Reality</code>\n\n"
            "🔑 <b>Tu clave VPN (toca para copiar):</b>\n"
            "<code>{vless}</code>\n\n"
            "<b>Cómo conectar:</b>\n"
            "1. Copia la clave de arriba 👆\n"
            "2. Abre <b>OutrunVPN</b> y pulsa <b>«Pegar del portapapeles»</b>\n"
            "3. ¡Pulsa el botón neón <b>⚡ POWER</b>!"
        ),
        "trial_already_used": "⚠️ Ya usaste tu prueba gratuita de 3 días. ¡Elige un plan o invita a un amigo!",
        "trial_success": (
            "🎁 <b>¡PRUEBA GRATIS ACTIVADA (3 DÍAS)!</b>\n"
            "━━━━━━━━━━━━━━━━━━━━━━━━━\n"
            "📅 Válido hasta: <code>{expire} UTC</code>\n\n"
            "🔑 <b>Tu clave de prueba:</b>\n"
            "<code>{vless}</code>"
        ),
        "mykeys_empty": (
            "🔑 <b>TERMINAL DE CLAVES</b>\n"
            "━━━━━━━━━━━━━━━━━━━━━━━━━\n"
            "Aún no tienes suscripciones activas.\n\n"
            "Activa tu prueba gratis de 3 días o elige un plan 👇"
        ),
        "mykeys_header": "🔑 <b>TERMINAL DE CLAVES • ACTIVAS</b>\n━━━━━━━━━━━━━━━━━━━━━━━━━\n\n",
        "mykeys_item": (
            "<b>{idx}. {label} 🟢 ONLINE</b>\n"
            "⏳ Restante: <b>{days} días</b> (hasta <code>{expire}</code>)\n"
            "🔑 <b>Clave:</b>\n<code>{vless}</code>\n\n"
        ),
        "instruction": (
            "📖 <b>GUÍA 1-CLICK</b>\n"
            "━━━━━━━━━━━━━━━━━━━━━━━━━\n"
            "1. Descarga la app <b>OutrunVPN</b> abajo.\n"
            "2. Copia tu clave <code>vless://...</code> en <b>«🔑 Mis Claves»</b>.\n"
            "3. En la app pulsa <b>«Pegar»</b> y luego <b>⚡ POWER</b>.\n\n"
            "💬 <i>Soporte:</i> @{support}"
        ),
        "promo_prompt": "🎟 <b>CANJEAR CÓDIGO</b>\n━━━━━━━━━━━━━━━━━━━━━━━━━\nEnvía tu código promocional aquí:",
        "promo_not_found": "❌ El código <code>{code}</code> no es válido o expiró.",
        "promo_already_used": "⚠️ Ya usaste el código <code>{code}</code>.",
        "promo_days_success": (
            "🎉 <b>¡CÓDIGO CANJEADO!</b>\n"
            "🎁 Has recibido <b>+{value} días</b> gratis!\n"
            "📅 Válido hasta: <code>{expire} UTC</code>\n\n"
            "🔑 <b>Tu clave VPN:</b>\n<code>{vless}</code>"
        ),
        "promo_discount_success": "🎉 <b>¡CÓDIGO CANJEADO!</b>\n💎 Descuento de <b>-{value}%</b> aplicado a tu próxima compra.",
        "referral_text": (
            "👥 <b>PROGRAMA DE REFERIDOS</b>\n"
            "━━━━━━━━━━━━━━━━━━━━━━━━━\n"
            "• Tu amigo recibe <b>-15%</b> en su primera compra.\n"
            "• ¡Tú ganas <b>+7 días gratis</b> cuando pague!\n\n"
            "📊 Invitados: <b>{count}</b> | Días ganados: <b>+{days}</b>\n\n"
            "🔗 <b>Tu enlace:</b>\n<code>{link}</code>"
        ),
        "referral_welcome_bonus": "🎁 ¡Invitado por un amigo — <b>-15% de descuento</b> en tu primera compra!\n\n",
        "referral_reward_notify": "🎉 <b>¡RECOMPENSA!</b>\nTu amigo se suscribió y ganaste <b>+7 días gratis</b>! 🚀",
        "choose_lang": "🌐 <b>SELECCIONA TU IDIOMA</b>\n━━━━━━━━━━━━━━━━━━━━━━━━━",
        "lang_changed": "✅ Idioma cambiado a: <b>Español</b> 🇪🇸",
        "xui_error": "⚠️ Error al generar clave. ID: <code>{charge}</code>",
    },

    "zh": {
        "welcome": (
            "⚡ <b>Ｏ Ｕ Ｔ Ｒ Ｕ Ｎ   Ｖ Ｐ Ｎ</b> ⚡\n"
            "<i>SYNTHWAVE • 极速加密隧道 • VLESS</i>\n"
            "━━━━━━━━━━━━━━━━━━━━━━━━━\n"
            "👋 你好，<b>{name}</b>！\n\n"
            "欢迎使用新一代高速加密 VPN 服务。\n\n"
            "🌐 <b>节点网络：</b> 10 Gbps 高速节点 (NL, DE, FI, US)\n"
            "🛡 <b>核心协议：</b> VLESS + Reality (xtls-rprx-vision)\n"
            "⚡ <b>隐私安全：</b> 军工级加密，零日志策略\n"
            "📊 <b>超低延迟：</b> 极速直连 (&lt; 25 ms)\n"
            "{discount_line}"
            "\n<i>请选择下方操作：</i>"
        ),
        "discount_line": "\n🎟 <b>当前可用折扣：</b> <code>-{discount}%</code>\n",
        "btn_buy": "⚡ 购买订阅 (Stars ⭐)",
        "btn_trial": "🎁 免费试用 (3天)",
        "btn_mykeys": "🔑 我的密钥",
        "btn_download": "🚀 下载客户端",
        "btn_promo": "🎟 兑换优惠码",
        "btn_referral": "👥 邀请好友 (+7天)",
        "btn_instruction": "📖 使用教程",
        "btn_support": "🔮 在线客服",
        "btn_lang": "🌐 语言: 中文",
        "btn_back": "⬅️ 返回主菜单",
        "btn_cancel_invoice": "❌ 取消支付 / 返回",
        "btn_pay": "⭐ 支付 {stars} Stars",
        "btn_all_releases": "📦 所有版本 (GitHub)",
        "btn_main_menu": "🏠 主菜单",
        "download_screen": (
            "🚀 <b>下载 OUTRUNVPN</b>\n"
            "━━━━━━━━━━━━━━━━━━━━━━━━━\n"
            "请选择您的设备平台：\n\n"
            "• <b>Android：</b> <code>.apk</code> (Universal / arm64-v8a)\n"
            "• <b>Windows：</b> <code>Setup.exe</code> (或 GitHub 便携版)\n"
            "• <b>macOS：</b> <code>.zip</code>"
        ),
        "buy_header": (
            "💳 <b>选择订阅套餐</b>\n"
            "━━━━━━━━━━━━━━━━━━━━━━━━━\n"
            "支持 <b>Telegram Stars ⭐</b> 秒级自动发货。\n"
            "所有套餐均享 10 Gbps 无限流量。\n"
            "{discount_line}"
            "\n<i>请选择订阅时长：</i>"
        ),
        "plan_1m": "⚡ 1 个月 • 基础版",
        "plan_3m": "⚡ 3 个月 • 热门 🔥",
        "plan_6m": "⚡ 6 个月 • 专业版 💎",
        "plan_12m": "⚡ 12 个月 • 尊享版 👑",
        "invoice_title": "Outrun VPN — {label}",
        "invoice_desc": "⚡ Outrun VPN {label} 订阅。VLESS + Reality 极速隧道。",
        "invoice_cancelled": "支付已取消",
        "payment_success": (
            "🎉 <b>订阅已激活！状态：ONLINE 🟢</b>\n"
            "━━━━━━━━━━━━━━━━━━━━━━━━━\n"
            "📦 套餐：<b>{label}</b>\n"
            "📅 有效期至：<code>{expire} UTC</code>\n"
            "⚡ 协议：<code>VLESS + Reality</code>\n\n"
            "🔑 <b>您的专属密钥（点击复制）：</b>\n"
            "<code>{vless}</code>\n\n"
            "<b>连接步骤：</b>\n"
            "1. 点击上方复制密钥 👆\n"
            "2. 打开 <b>OutrunVPN</b> 点击 <b>«从剪贴板导入»</b>\n"
            "3. 点击中央霓虹 <b>⚡ POWER</b> 按钮！"
        ),
        "trial_already_used": "⚠️ 您已使用过 3 天免费试用。请选择套餐或邀请好友获取奖励！",
        "trial_success": (
            "🎁 <b>3 天免费试用已激活！</b>\n"
            "━━━━━━━━━━━━━━━━━━━━━━━━━\n"
            "📅 有效期至：<code>{expire} UTC</code>\n\n"
            "🔑 <b>试用密钥：</b>\n<code>{vless}</code>"
        ),
        "mykeys_empty": (
            "🔑 <b>密钥终端</b>\n"
            "━━━━━━━━━━━━━━━━━━━━━━━━━\n"
            "暂无有效订阅。\n\n"
            "点击免费试用 3 天或直接购买套餐 👇"
        ),
        "mykeys_header": "🔑 <b>密钥终端 • 有效订阅</b>\n━━━━━━━━━━━━━━━━━━━━━━━━━\n\n",
        "mykeys_item": (
            "<b>{idx}. {label} 🟢 ONLINE</b>\n"
            "⏳ 剩余：<b>{days} 天</b> (到期 <code>{expire}</code>)\n"
            "🔑 <b>密钥：</b>\n<code>{vless}</code>\n\n"
        ),
        "instruction": (
            "📖 <b>一键连接教程</b>\n"
            "━━━━━━━━━━━━━━━━━━━━━━━━━\n"
            "1. 点击下方下载 <b>OutrunVPN</b> 客户端。\n"
            "2. 在 <b>«🔑 我的密钥»</b> 复制 <code>vless://...</code> 链接。\n"
            "3. 打开客户端点击 <b>«导入»</b> 并开启 <b>⚡ POWER</b>。\n\n"
            "💬 <i>客服支持：</i> @{support}"
        ),
        "promo_prompt": "🎟 <b>兑换优惠码</b>\n━━━━━━━━━━━━━━━━━━━━━━━━━\n请发送您的优惠码：",
        "promo_not_found": "❌ 优惠码 <code>{code}</code> 无效或已过期。",
        "promo_already_used": "⚠️ 您已使用过优惠码 <code>{code}</code>。",
        "promo_days_success": (
            "🎉 <b>兑换成功！</b>\n"
            "🎁 获得 <b>+{value} 天</b> 免费时长！\n"
            "📅 有效期至：<code>{expire} UTC</code>\n\n"
            "🔑 <b>密钥：</b>\n<code>{vless}</code>"
        ),
        "promo_discount_success": "🎉 <b>兑换成功！</b>\n💎 下次购买可享 <b>-{value}% 折扣</b>！",
        "referral_text": (
            "👥 <b>好友邀请计划</b>\n"
            "━━━━━━━━━━━━━━━━━━━━━━━━━\n"
            "• 好友首单立享 <b>85折 (-15%)</b>。\n"
            "• 好友付款后，您自动获得 <b>+7 天免费时长</b>！\n\n"
            "📊 已邀请：<b>{count}</b> 人 | 已获奖励：<b>+{days} 天</b>\n\n"
            "🔗 <b>专属邀请链接：</b>\n<code>{link}</code>"
        ),
        "referral_welcome_bonus": "🎁 好友邀请福利 — 首单享 <b>-15% 折扣</b>！\n\n",
        "referral_reward_notify": "🎉 <b>邀请奖励到账！</b>\n您的好友已完成订阅，已为您增加 <b>+7 天</b> VPN 时长！🚀",
        "choose_lang": "🌐 <b>选择语言 / SELECT LANGUAGE</b>\n━━━━━━━━━━━━━━━━━━━━━━━━━",
        "lang_changed": "✅ 语言已切换为：<b>中文</b> 🇨🇳",
        "xui_error": "⚠️ 生成密钥失败，已通知客服。订单号：<code>{charge}</code>",
    },

    "ar": {
        "welcome": (
            "⚡ <b>Ｏ Ｕ Ｔ Ｒ Ｕ Ｎ   Ｖ Ｐ Ｎ</b> ⚡\n"
            "<i>SYNTHWAVE • نفق مشفر سريع • VLESS</i>\n"
            "━━━━━━━━━━━━━━━━━━━━━━━━━\n"
            "👋 أهلاً بك، <b>{name}</b>!\n\n"
            "مرحباً بك في شبكة VPN فائقة السرعة ومشفرة بالكامل.\n\n"
            "🌐 <b>الشبكة:</b> خوادم بسرعة 10 Gbps (أوروبا وأمريكا)\n"
            "🛡 <b>البروتوكول:</b> VLESS + Reality (xtls-rprx-vision)\n"
            "⚡ <b>الأمان:</b> تشفير عسكري بدون أي سجلات\n"
            "📊 <b>الاستجابة:</b> بنج منخفض جداً (&lt; 25 ms)\n"
            "{discount_line}"
            "\n<i>اختر من القائمة أدناه:</i>"
        ),
        "discount_line": "\n🎟 <b>خصم فعّال لطلبك القادم:</b> <code>-{discount}%</code>\n",
        "btn_buy": "⚡ تفعيل الاشتراك (Stars ⭐)",
        "btn_trial": "🎁 تجربة مجانية (3 أيام)",
        "btn_mykeys": "🔑 مفاتيحي",
        "btn_download": "🚀 تحميل التطبيق",
        "btn_promo": "🎟 كود خصم",
        "btn_referral": "👥 دعوة الأصدقاء (+7 أيام)",
        "btn_instruction": "📖 التعليمات",
        "btn_support": "🔮 الدعم الفني",
        "btn_lang": "🌐 اللغة: AR",
        "btn_back": "⬅️ رجوع",
        "btn_cancel_invoice": "❌ إلغاء / رجوع",
        "btn_pay": "⭐ ادفع {stars} نجمة",
        "btn_all_releases": "📦 جميع الإصدارات (GitHub)",
        "btn_main_menu": "🏠 القائمة الرئيسية",
        "download_screen": (
            "🚀 <b>تحميل OUTRUNVPN</b>\n"
            "━━━━━━━━━━━━━━━━━━━━━━━━━\n"
            "اختر نظام جهازك لتحميل أحدث إصدار:\n\n"
            "• <b>Android:</b> <code>.apk</code> (Universal / arm64-v8a)\n"
            "• <b>Windows:</b> <code>Setup.exe</code> (أو Portable على GitHub)\n"
            "• <b>macOS:</b> <code>.zip</code>"
        ),
        "buy_header": (
            "💳 <b>اختر الباقة المناسبة</b>\n"
            "━━━━━━━━━━━━━━━━━━━━━━━━━\n"
            "دفع فوري عبر <b>نجوم تيليجرام ⭐</b>.\n"
            "بيانات غير محدودة بسرعة 10 Gbps.\n"
            "{discount_line}"
            "\n<i>اختر المدة:</i>"
        ),
        "plan_1m": "⚡ شهر واحد • STARTER",
        "plan_3m": "⚡ 3 أشهر • POPULAR 🔥",
        "plan_6m": "⚡ 6 أشهر • PRO 💎",
        "plan_12m": "⚡ 12 شهراً • INFINITY 👑",
        "invoice_title": "Outrun VPN — {label}",
        "invoice_desc": "⚡ اشتراك Outrun VPN لمدة {label}.",
        "invoice_cancelled": "تم إلغاء الدفع",
        "payment_success": (
            "🎉 <b>تم تفعيل الاشتراك! الحالة: متصل 🟢</b>\n"
            "━━━━━━━━━━━━━━━━━━━━━━━━━\n"
            "📦 الباقة: <b>{label}</b>\n"
            "📅 صالح حتى: <code>{expire} UTC</code>\n\n"
            "🔑 <b>مفتاح VPN الخاص بك (اضغط للنسخ):</b>\n"
            "<code>{vless}</code>"
        ),
        "trial_already_used": "⚠️ لقد استخدمت الفترة التجريبية المجانية بالفعل!",
        "trial_success": (
            "🎁 <b>تم تفعيل التجربة المجانية (3 أيام)!</b>\n"
            "━━━━━━━━━━━━━━━━━━━━━━━━━\n"
            "📅 صالح حتى: <code>{expire} UTC</code>\n\n"
            "🔑 <b>مفتاحك التجريبي:</b>\n<code>{vless}</code>"
        ),
        "mykeys_empty": (
            "🔑 <b>مفاتيحي</b>\n"
            "━━━━━━━━━━━━━━━━━━━━━━━━━\n"
            "ليس لديك اشتراكات نشطة حالياً.\nجرب الباقة المجانية أو اشترك الآن 👇"
        ),
        "mykeys_header": "🔑 <b>الاشتراكات النشطة</b>\n━━━━━━━━━━━━━━━━━━━━━━━━━\n\n",
        "mykeys_item": (
            "<b>{idx}. {label} 🟢 ONLINE</b>\n"
            "⏳ المتبقي: <b>{days} يوم</b> (حتى <code>{expire}</code>)\n"
            "🔑 <b>المفتاح:</b>\n<code>{vless}</code>\n\n"
        ),
        "instruction": (
            "📖 <b>طريقة الاتصال بضغطة واحدة</b>\n"
            "━━━━━━━━━━━━━━━━━━━━━━━━━\n"
            "1. حمّل تطبيق <b>OutrunVPN</b> من الزر بالأسفل.\n"
            "2. انسخ المفتاح من <b>«🔑 مفاتيحي»</b>.\n"
            "3. الصقه في التطبيق واضغط <b>⚡ POWER</b>.\n\n"
            "💬 <i>الدعم:</i> @{support}"
        ),
        "promo_prompt": "🎟 <b>تفعيل كود خصم</b>\n━━━━━━━━━━━━━━━━━━━━━━━━━\nأرسل الكود الآن:",
        "promo_not_found": "❌ الكود <code>{code}</code> غير صالح أو منتهي.",
        "promo_already_used": "⚠️ لقد استخدمت الكود <code>{code}</code> مسبقاً.",
        "promo_days_success": (
            "🎉 <b>تم تفعيل الكود!</b>\n"
            "🎁 حصلت على <b>+{value} أيام</b> مجاناً!\n"
            "🔑 <b>المفتاح:</b>\n<code>{vless}</code>"
        ),
        "promo_discount_success": "🎉 <b>تم تفعيل الكود!</b>\n💎 تم تطبيق خصم <b>-{value}%</b> على طلبك القادم.",
        "referral_text": (
            "👥 <b>برنامج الإحالة</b>\n"
            "━━━━━━━━━━━━━━━━━━━━━━━━━\n"
            "• يحصل صديقك على خصم <b>-15%</b> في أول طلب.\n"
            "• تحصل أنت على <b>+7 أيام مجاناً</b> فور دفعه!\n\n"
            "📊 المدعوون: <b>{count}</b> | الأيام المكتسبة: <b>+{days}</b>\n\n"
            "🔗 <b>رابط الدعوة الخاص بك:</b>\n<code>{link}</code>"
        ),
        "referral_welcome_bonus": "🎁 تمت دعوتك عبر صديق — حصلت على <b>خصم -15%</b> على طلبك الأول!\n\n",
        "referral_reward_notify": "🎉 <b>مكافأة إحالة!</b>\nاشترك صديقك الآن وحصلت على <b>+7 أيام مجانية</b>! 🚀",
        "choose_lang": "🌐 <b>اختر اللغة / SELECT LANGUAGE</b>\n━━━━━━━━━━━━━━━━━━━━━━━━━",
        "lang_changed": "✅ تم تغيير اللغة إلى: <b>العربية</b> 🇸🇦",
        "xui_error": "⚠️ حدث خطأ! رقم العملية: <code>{charge}</code>",
    },
}


def t(lang: str, key: str, **kwargs) -> str:
    """Возвращает переведённую строку с подстановкой параметров."""
    table = TRANSLATIONS.get(lang) or TRANSLATIONS[DEFAULT_LANG]
    template = table.get(key) or TRANSLATIONS[DEFAULT_LANG].get(key, key)
    if kwargs:
        try:
            return template.format(**kwargs)
        except Exception:
            return template
    return template

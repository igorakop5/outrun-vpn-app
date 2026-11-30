#!/bin/bash
set -e

echo "=========================================="
echo "  Outrun VPN Bot — Установка на Ubuntu VPS"
echo "=========================================="

# 1. Создаём swap 1 ГБ, если его ещё нет (защита от нехватки RAM)
if [ ! -f /swapfile ] && [ "$(swapon --show | wc -l)" -eq 0 ]; then
    echo "[*] Создание swap 1GB..."
    fallocate -l 1G /swapfile || dd if=/dev/zero of=/swapfile bs=1M count=1024
    chmod 600 /swapfile
    mkswap /swapfile
    swapon /swapfile
    echo '/swapfile none swap sw 0 0' >> /etc/fstab
fi

# 2. Обновление и установка Python 3
echo "[*] Установка Python и зависимостей..."
apt-get update -qq
apt-get install -y -qq python3 python3-venv python3-pip

# 3. Проверка директории проекта
APP_DIR="/opt/outrun-vpn-bot"
cd "$APP_DIR"

if [ ! -f ".env" ]; then
    cp .env.example .env
    echo "[!] Файл .env создан из .env.example — заполните его перед запуском!"
fi

# 4. Виртуальное окружение и библиотеки
echo "[*] Настройка venv и pip пакетов..."
python3 -m venv venv
./venv/bin/pip install --upgrade pip -q
./venv/bin/pip install -r requirements.txt -q

# 5. Установка systemd-сервиса для работы 24/7
echo "[*] Настройка автозапуска systemd..."
cp deploy/outrun-bot.service /etc/systemd/system/outrun-bot.service
systemctl daemon-reload
systemctl enable outrun-bot
systemctl restart outrun-bot

echo "=========================================="
echo "  Готово! Бот запущен в фоне 24/7!"
echo "  Проверить статус: systemctl status outrun-bot"
echo "  Смотреть логи:    journalctl -u outrun-bot -f"
echo "=========================================="

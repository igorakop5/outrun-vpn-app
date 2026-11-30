FROM python:3.12-slim

WORKDIR /app

# Зависимости
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Код
COPY . .

# Создаём папку для логов
RUN mkdir -p /app/logs

CMD ["python", "-m", "bot.main"]

# Файл: config.py
import os
from dotenv import load_dotenv

# Завантажуємо .env лише якщо він існує локально (на комп'ютері)
# На Render файл .env відсутній, тому load_dotenv() там не потрібен
if os.path.exists(".env"):
    load_dotenv()

# Беремо токен прямо із системи (Render Environment).
# Якщо його там немає — повертаємо None, щоб спрацювала перевірка нижче.
BOT_TOKEN: str = os.getenv("BOT_TOKEN")

if not BOT_TOKEN:
    raise ValueError("BOT_TOKEN не знайдено! Створіть .env файл з BOT_TOKEN=ваш_токен")

# Налаштування гри
MIN_PLAYERS: int = 3
MAX_PLAYERS: int = 12

# ТАЙМЕР: Час раунду в секундах.
# Для тесту можна поставити 30 або 60 секунд. Для реальної гри — 300 (5 хвилин)
ROUND_DURATION_SECONDS: int = 300
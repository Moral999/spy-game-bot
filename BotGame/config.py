import os
from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN: str = os.getenv("BOT_TOKEN", "")

if not BOT_TOKEN:
    raise ValueError("BOT_TOKEN не знайдено! Створіть .env файл з BOT_TOKEN=ваш_токен")

# Налаштування гри
MIN_PLAYERS: int = 3
MAX_PLAYERS: int = 12

# ТАЙМЕР: Час раунду в секундах.
# Для тесту можна поставити 30 або 60 секунд. Для реальної гри — 300 (5 хвилин)
ROUND_DURATION_SECONDS: int = 300
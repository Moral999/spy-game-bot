"""
config.py — конфігурація бота.
Зчитує токен з .env файлу або змінної середовища.
"""
import os
from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN: str = os.getenv("BOT_TOKEN", "")

if not BOT_TOKEN:
    raise ValueError("BOT_TOKEN не знайдено! Створіть .env файл з BOT_TOKEN=ваш_токен")

# Налаштування гри
MIN_PLAYERS: int = 3
MAX_PLAYERS: int = 12
VOTE_DURATION_SECONDS: int = 60
ROUND_DURATION_SECONDS: int = 480  # 8 хвилин
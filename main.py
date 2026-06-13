# Файл: D:\BotGame\main.py
import os
import sys

# 🔥 КРИТИЧНИЙ ФІКС ШЛЯХІВ: Насильно вказуємо Python корінь проєкту
# Це має стояти на самому початку, до будь-яких імпортів наших папок!
PROJECT_ROOT = os.path.abspath(os.path.dirname(__file__))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

import asyncio
import logging
from aiogram import Bot, Dispatcher
from aiogram.types import BotCommand, BotCommandScopeAllGroupChats, BotCommandScopeAllPrivateChats
# Імпортуємо клас сесії для налаштування проксі
from aiogram.client.session.aiohttp import AiohttpSession

# Тепер ці імпорти виконаються без помилок, бо Python вже знає правильні шляхи
from config import BOT_TOKEN
from handlers import commands, callbacks
from admin import admin_router
from json_manager import init_json

# Ініціалізація логування
logging.basicConfig(level=logging.INFO)


async def set_bot_commands(bot: Bot) -> None:
    """Реєстрація команд у меню Telegram."""
    private_commands = [
        BotCommand(command="start", description="🚀 Запустити бота"),
        BotCommand(command="help", description="📖 Правила гри та допомога"),
        BotCommand(command="admin", description="⚙️ Admin-панель (тільки для admінів)")
    ]

    group_commands = [
        BotCommand(command="newgame", description="🎮 Створити нове лобі"),
        BotCommand(command="join", description="📥 Приєднатись до лобі"),
        BotCommand(command="players", description="👥 Список гравців у лобі"),
        BotCommand(command="vote", description="🗳️ Почати голосування"),
        BotCommand(command="cancel", description="❌ Скасувати поточну гру"),
        BotCommand(command="help", description="📖 Правила гри")
    ]

    await bot.set_my_commands(commands=private_commands, scope=BotCommandScopeAllPrivateChats())
    await bot.set_my_commands(commands=group_commands, scope=BotCommandScopeAllGroupChats())
    logging.info("Список команд успішно завантажено в Telegram!")


async def main():
    # Перевіряємо та створюємо структуру user_data.json, якщо файлу немає
    init_json()

    # Автоматично підтягуємо внутрішній або системний проксі Hugging Face для обходу блокувань Telegram API
    hf_proxy = os.getenv("http_proxy") or os.getenv("HTTP_PROXY") or "http://proxy.server:3128"
    logging.info(f"Використовується проксі для Telegram: {hf_proxy}")

    # Створюємо сесію з динамічним проксі
    session = AiohttpSession(proxy=hf_proxy)

    # Створюємо екземпляр бота з підтримкою проксі та диспетчер
    bot = Bot(token=BOT_TOKEN, session=session)
    dp = Dispatcher()

    # ПІДКЛЮЧАЄМО РОУТЕРИ
    dp.include_router(admin_router)
    dp.include_router(commands.router)
    dp.include_router(callbacks.router)

    # Встановлюємо меню команд у клієнті Telegram
    await set_bot_commands(bot)

    logging.info("Бот готовий до роботи. Запуск polling...")
    await dp.start_polling(bot)


if __name__ == "__main__":
    if sys.platform == 'win32':
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    asyncio.run(main())
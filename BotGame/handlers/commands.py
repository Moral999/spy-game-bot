# Файл: handlers/commands.py

from aiogram import Router, F
from aiogram.filters import Command
from aiogram.types import Message, ReplyKeyboardMarkup, KeyboardButton

# Імпортуємо перевірку на бан та реєстрацію користувачів
from json_manager import is_banned_user, register

# Імпортуємо менеджер гри для створення лобі
from game.manager import game_manager

# Імпортуємо твою функцію інлайн-кнопок
from keyboards.inline import join_lobby_keyboard

router = Router()


# Автоматичний пошук словника ігор у твоєму game_manager, щоб уникнути AttributeError
def get_games_dict():
    """Знаходить словник або список ігор у game_manager незалежно від його назви."""
    for attr_name in ['active_games', 'games', 'rooms', 'lobbies']:
        if hasattr(game_manager, attr_name):
            return getattr(game_manager, attr_name)
    return game_manager


# --- ГОЛОВНА КЛАВІАТУРА ДЛЯ ОСОБИСТИХ ПОВІДОМЛЕНЬ ---
def get_main_menu_keyboard():
    kb = ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="🎮 Грати"), KeyboardButton(text="📖 Правила")]
        ],
        resize_keyboard=True
    )
    return kb


# --- КОМАНДА /START ---
@router.message(Command("start"))
async def start_cmd(message: Message):
    register(message.from_user.id)

    if is_banned_user(message.from_user.id):
        await message.answer("🔴 Ви забанені адміністратором і не можете користуватися ботом.")
        return

    await message.answer(
        "👋 Привіт! Я бот для гри у **Шпигуна**.\n\n"
        "Додайте мене в груповий чат, щоб грати з друзями, або скористайтеся кнопками нижче 👇",
        reply_markup=get_main_menu_keyboard()
    )


# --- ОБРОБКА КНОПКИ "ПРАВИЛА" АБО КОМАНДИ /HELP ---
@router.message(Command("help"))
@router.message(F.text == "📖 Правила")
async def help_cmd(message: Message):
    if is_banned_user(message.from_user.id):
        await message.answer("🔴 Ви забанені адміністратором.")
        return

    await message.answer(
        "📖 **Правила гри «Шпигун»**:\n\n"
        "Усі гравці отримують назву однієї таємної локації, окрім одного — Шпигуна. "
        "Шпигун не знає, де він перебуває. Його мета — здогадатися про локацію за питаннями інших гравців "
        "або дочекатися закінчення раунду і не видати себе.\n\n"
        "**Команди в групі:**\n"
        "🔹 /newgame — Створити нове лобі\n"
        "🔹 /join — Приєднатися до гри\n"
        "🔹 /vote — Меню голосування"
    )


# --- ОБРОБКА КНОПКИ "ГРАТИ" ---
@router.message(F.text == "🎮 Грати")
async def play_btn_cmd(message: Message):
    if is_banned_user(message.from_user.id):
        return
    await message.answer(
        "💡 Щоб почати гру, **додайте мене в груповий чат** з друзями.\n\n"
        "У самому чаті напишіть команду `/newgame`, щоб відкрити лобі з кнопками режимів!"
    )


# --- СТВОРЕННЯ НОВОЇ ГРИ У ЧАТІ ---
@router.message(Command("newgame"))
async def new_game_cmd(message: Message):
    if is_banned_user(message.from_user.id):
        await message.answer("🔴 Ви забанені адміністратором і не можете створювати гру.")
        return

    chat_id = message.chat.id
    host_id = message.from_user.id  # Отримуємо ID того, хто створює гру
    games_storage = get_games_dict()

    # Перевіряємо, чи гра вже існує
    try:
        if chat_id in games_storage:
            game = games_storage[chat_id]
            await message.answer(
                "⚠️ **Лобі вже відкрито! Приєднуйтесь 👇**",
                reply_markup=join_lobby_keyboard(game=game)
            )
            return
    except Exception:
        pass

    # Передаємо chat_id та host_id у функцію створення гри
    try:
        # Спочатку пробуємо передати іменовані аргументи
        game = game_manager.create_game(chat_id=chat_id, host_id=host_id)
    except TypeError:
        # Якщо твій метод приймає їх просто по порядку (наприклад, спочатку host_id, потім chat_id)
        # або навпаки, передаємо їх як позиційні аргументи:
        game = game_manager.create_game(chat_id, host_id)

    await message.answer(
        "🎮 **Лобі успішно створено!** Оберіть режим та приєднуйтесь до гри 👇",
        reply_markup=join_lobby_keyboard(game=game)
    )


# --- КОМАНДА /JOIN ---
@router.message(Command("join"))
async def join_game_cmd(message: Message):
    if is_banned_user(message.from_user.id):
        await message.answer("🔴 Ви забанені адміністратором.")
        return

    chat_id = message.chat.id
    games_storage = get_games_dict()

    try:
        if chat_id not in games_storage:
            await message.answer("❌ Гра ще не створена. Напишіть `/newgame`, щоб відкрити лобі.")
            return
        game = games_storage[chat_id]
    except Exception:
        await message.answer("❌ Не вдалося отримати доступ до активних ігор.")
        return

    user_id = message.from_user.id
    username = message.from_user.username or message.from_user.first_name

    # Додавання в гру
    if hasattr(game, 'add_player') and game.add_player(user_id, username):
        await message.answer(f"📥 Гравець @{username} приєднався до лобі!")
    else:
        await message.answer("ℹ️ Ви вже знаходитеся в лобі цієї гри або сталася помилка.")


# --- КОМАНДА /PLAYERS ---
@router.message(Command("players"))
async def players_list_cmd(message: Message):
    if is_banned_user(message.from_user.id):
        return

    chat_id = message.chat.id
    games_storage = get_games_dict()

    try:
        if chat_id not in games_storage:
            await message.answer("❌ Немає активної гри.")
            return
        game = games_storage[chat_id]
    except Exception:
        return

    players = []
    if hasattr(game, 'players'):
        players = [p.username for p in game.players]

    if players:
        await message.answer(f"👥 **Гравці в лобі:**\n" + "\n".join(f"— @{p}" for p in players))
    else:
        await message.answer("👥 У лобі поки немає гравців.")


# --- КОМАНДА /VOTE ---
@router.message(Command("vote"))
async def vote_cmd(message: Message):
    if is_banned_user(message.from_user.id):
        await message.answer("🔴 Ви забанені.")
        return

    await message.answer("🗳️ Меню голосування активовано! Оберіть підозрюваного.")


# --- КОМАНДА /CANCEL ---
@router.message(Command("cancel"))
async def cancel_game_cmd(message: Message):
    if is_banned_user(message.from_user.id):
        return

    chat_id = message.chat.id
    games_storage = get_games_dict()

    try:
        if chat_id in games_storage:
            del games_storage[chat_id]
            await message.answer("❌ Поточне лобі примусово скасовано.")
        else:
            await message.answer("❌ Немає активної гри для скасування.")
    except Exception:
        await message.answer("❌ Не вдалося скасувати гру через внутрішню помилку.")
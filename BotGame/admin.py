# Файл: admin.py
from aiogram import Router, Bot, F
from aiogram.filters import Command, Filter
from aiogram.types import Message
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import StatesGroup, State

# Імпортуємо функції роботи з JSON
from json_manager import load_json, ban_user_by_id, is_admin_user

admin_router = Router()


# Стани FSM для розсилки та бану
class AdminStates(StatesGroup):
    waiting_for_broadcast = State()
    waiting_for_ban_id = State()


# Фільтр для перевірки прав адміністратора
class IsAdmin(Filter):
    async def __call__(self, message: Message) -> bool:
        return is_admin_user(message.from_user.id)


# Меню адміна за командою /admin
@admin_router.message(Command("admin"), IsAdmin())
async def admin_menu(message: Message):
    await message.answer(
        "⚙️ **Адмін-панель керування ботом:**\n\n"
        "📊 `/admin_stats` — Повна статистика\n"
        "📢 `/broadcast` — Зробити розсилку усім\n"
        "🔨 `/ban` — Забанити гравця за ID\n"
        "🛑 `/stop_round` — Примусово скинути поточні ігри"
    )


# 1. СТАТИСТИКА
@admin_router.message(Command("admin_stats"), IsAdmin())
async def show_stats(message: Message):
    data = load_json()
    total_users = len(data.get("users", []))
    total_admins = len(data.get("admins", []))
    total_banned = len(data.get("banned", []))

    stats_text = (
        "📊 **Актуальна статистика системи:**\n\n"
        f"👥 Гравців у базі: `{total_users}`\n"
        f"👑 Адміністраторів: `{total_admins}`\n"
        f"🚫 Забанених користувачів: `{total_banned}`"
    )
    await message.answer(stats_text, parse_mode="Markdown")


# 2. РОЗСИЛКА (Початок)
@admin_router.message(Command("broadcast"), IsAdmin())
async def start_broadcast(message: Message, state: FSMContext):
    await message.answer("📢 Напишіть повідомлення (текст, фото або стікер), яке отримають усі гравці:")
    await state.set_state(AdminStates.waiting_for_broadcast)


# 2. РОЗСИЛКА (Виконання)
@admin_router.message(AdminStates.waiting_for_broadcast, IsAdmin())
async def do_broadcast(message: Message, state: FSMContext, bot: Bot):
    await message.answer("🔄 Розсилка запущена, зачекайте...")
    data = load_json()

    # Об'єднуємо користувачів та адмінів (без забанених), щоб писати всім активним
    all_users = list(set(data.get("users", []) + data.get("admins", [])))

    success = 0
    failed = 0

    for u_id in all_users:
        try:
            await message.copy_to(chat_id=u_id)
            success += 1
        except Exception:
            failed += 1

    await message.answer(f"✅ **Розсилку завершено!**\n\n📥 Доставлено: `{success}`\n❌ Блокували бота: `{failed}`")
    await state.clear()


# 3. БАН КОРИСТУВАЧА
@admin_router.message(Command("ban"), IsAdmin())
async def ask_ban_id(message: Message, state: FSMContext):
    await message.answer("🔨 Введіть Telegram ID користувача для блокування:")
    await state.set_state(AdminStates.waiting_for_ban_id)


@admin_router.message(AdminStates.waiting_for_ban_id, IsAdmin())
async def process_ban(message: Message, state: FSMContext):
    target_id = message.text.strip()
    if not target_id.isdigit():
        await message.answer("❌ ID повинен складатися лише з цифр.")
        await state.clear()
        return

    was_banned = ban_user_by_id(int(target_id))
    if was_banned:
        await message.answer(f"🚫 Користувача `{target_id}` успішно забанено в боті.")
    else:
        await message.answer(f"ℹ️ Користувач `{target_id}` вже знаходиться у списку забанених.")
    await state.clear()


# 4. ПРИМУСОВА ЗУПИНКА ІГОР
@admin_router.message(Command("stop_round"), IsAdmin())
async def force_stop_round(message: Message):
    # Імпортуємо твій менеджер гри локально, щоб уникнути циклічних імпортів
    try:
        from game.manager import game_manager
        # Скидаємо словник активних ігор у твоєму менеджері
        if hasattr(game_manager, 'active_games') and isinstance(game_manager.active_games, dict):
            game_manager.active_games.clear()
        elif isinstance(game_manager, dict):
            game_manager.clear()

        await message.answer("🛑 **Усі активні раунди та сесії ігор примусово завершено адміністратором!**")
    except Exception as e:
        await message.answer(f"❌ Не вдалося очистити ігри автоматично. Помилка: {e}\n\n"
                             f"Перевір структуру збереження сесій у `game/manager.py`.")
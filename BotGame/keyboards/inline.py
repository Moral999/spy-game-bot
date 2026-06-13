from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from game.models import Game


def join_lobby_keyboard(game: Game) -> InlineKeyboardMarkup:
    """Оригінальне лобі з циклічним перемиканням режимів"""
    if game.mode == "games":
        mode_text = "🎮 Режим: ВІДЕОІГРИ 👾"
    elif game.mode == "anime":
        mode_text = "⛩️ Режим: ANIME WORLD 🌸"
    elif game.mode == "movies":
        mode_text = "🎬 Режим: MOVIES WORLD 🍿"
    else:
        mode_text = "🌍 Режим: РЕАЛЬНІСТЬ 🛒"

    buttons = [
        [InlineKeyboardButton(text="🙋 Приєднатись", callback_data="player_join")],
        [InlineKeyboardButton(text=mode_text, callback_data="toggle_mode")],
        [
            InlineKeyboardButton(text="🚀 Старт", callback_data="game_start"),
            InlineKeyboardButton(text="❌ Скасувати", callback_data="game_cancel")
        ]
    ]
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def group_game_keyboard() -> InlineKeyboardMarkup:
    """Лаконічний інтерфейс для загального чату групи"""
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🗳️ Перейти до голосування", callback_data="begin_voting")]
    ])


def private_game_keyboard(game: Game, is_spy: bool, page: int = 0) -> InlineKeyboardMarkup:
    """
    ПЕРСОНАЛЬНИЙ ПУЛЬТ В ЛС:
    Магазин підказок + Вгадування локацій з надійною прив'язкою до chat_id групи.
    """
    buttons = [
        [InlineKeyboardButton(text="🛒 Категорія НЕ... (1 бал)", callback_data=f"buy:category:{game.chat_id}")],
        [InlineKeyboardButton(text="📐 Пул з 3 locations (2 бали)", callback_data=f"buy:narrow:{game.chat_id}")],
        [InlineKeyboardButton(text="👤 Перевірити гравця (2 бали)", callback_data=f"buy:role_check:{game.chat_id}")],
    ]

    if is_spy:
        buttons.append([InlineKeyboardButton(text="━━━ ВГАДАТИ ЛОКАЦІЮ КАТЕГОРІЇ ━━━", callback_data="void")])

        # Визначаємо точний пул локацій на основі режиму гри
        from game.locations import REAL_LOCATIONS, GAME_LOCATIONS, ANIME_LOCATIONS, MOVIE_LOCATIONS
        if game.mode == "games":
            pool = GAME_LOCATIONS
        elif game.mode == "anime":
            pool = ANIME_LOCATIONS
        elif game.mode == "movies":
            pool = MOVIE_LOCATIONS
        else:
            pool = REAL_LOCATIONS

        items_per_page = 10
        total_pages = (len(pool) + items_per_page - 1) // items_per_page

        if page < 0: page = 0
        if page >= total_pages: page = total_pages - 1

        start_idx = page * items_per_page
        page_items = pool[start_idx: start_idx + items_per_page]

        row = []
        for loc in page_items:
            # Спеціальний callback_data, щоб шпигун міг спробувати вгадати локацію прямо з ЛС
            row.append(InlineKeyboardButton(text=f"{loc.emoji} {loc.name}",
                                            callback_data=f"guess:{loc.name[:15]}:{game.chat_id}"))
            if len(row) == 2:
                buttons.append(row)
                row = []
        if row:
            buttons.append(row)

        # Панель перемикання сторінок з жорсткою прив'язкою до ID чату групи
        nav_buttons = []
        if page > 0:
            nav_buttons.append(
                InlineKeyboardButton(text="⬅️ Назад", callback_data=f"spy_page:{page - 1}:{game.chat_id}"))

        nav_buttons.append(InlineKeyboardButton(text=f"📄 {page + 1}/{total_pages}", callback_data="void"))

        if page < total_pages - 1:
            nav_buttons.append(
                InlineKeyboardButton(text="Вперед ➡️", callback_data=f"spy_page:{page + 1}:{game.chat_id}"))

        buttons.append(nav_buttons)

    return InlineKeyboardMarkup(inline_keyboard=buttons)


def vote_keyboard(game: Game) -> InlineKeyboardMarkup:
    """Клавіатура вибору підозрюваного в чаті групи"""
    buttons = []
    for player in game.players.values():
        buttons.append([InlineKeyboardButton(text=f"👤 {player.full_name}", callback_data=f"vote:{player.user_id}")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def next_round_keyboard() -> InlineKeyboardMarkup:
    """Кнопка кроку вперед після підбиття підсумків голосування"""
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="⏭️ Наступний раунд / Фінал", callback_data="next_round")]
    ])
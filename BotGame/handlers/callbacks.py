import random
import logging
from aiogram import Router, F
from aiogram.types import CallbackQuery
from aiogram.exceptions import TelegramBadRequest

from game.manager import game_manager
from keyboards.inline import (
    join_lobby_keyboard,
    group_game_keyboard,
    private_game_keyboard,
    vote_keyboard,
    next_round_keyboard
)

router = Router()


# =====================================================================
# 👥 1. ПРИЄДНАННЯ ДО ЛОБІ
# =====================================================================
@router.callback_query(F.data == "player_join")
async def handle_player_join(callback: CallbackQuery):
    chat_id = callback.message.chat.id
    user = callback.from_user

    success, message = game_manager.add_player(
        chat_id=chat_id,
        user_id=user.id,
        username=user.username or user.first_name,
        full_name=user.full_name
    )

    if not success:
        return await callback.answer(message, show_alert=True)

    game = game_manager.get_game(chat_id)
    if not game:
        return await callback.answer("❌ Лобі не знайдено.", show_alert=True)

    players_text = "\n".join(
        [f"• 👑 {p.full_name}" if p.user_id == game.host_id else f"• {p.full_name}" for p in game.players.values()])

    try:
        await callback.message.edit_text(
            text=f"🏢 **Лобі відкрито! Раунд {game.current_round}/{game.max_rounds}**\n\n"
                 f"👥 Гравців: {game.player_count} / 12\n\nУчасники:\n{players_text}",
            reply_markup=join_lobby_keyboard(game)
        )
    except TelegramBadRequest:
        pass
    await callback.answer("✅ Ти в грі!")


# =====================================================================
# ⚙️ 2. ПЕРЕМИКАННЯ РЕЖИМІВ
# =====================================================================
@router.callback_query(F.data == "toggle_mode")
async def handle_toggle_mode(callback: CallbackQuery):
    chat_id = callback.message.chat.id
    game = game_manager.get_game(chat_id)

    if not game:
        return await callback.answer("❌ Активного лобі не знайдено.", show_alert=True)
    if callback.from_user.id != game.host_id:
        return await callback.answer("👑 Змінювати режим може тільки Хост!", show_alert=True)

    modes = ["real", "games", "anime", "movies"]
    current_idx = modes.index(game.mode) if game.mode in modes else 0
    game.mode = modes[(current_idx + 1) % len(modes)]

    players_text = "\n".join(
        [f"• 👑 {p.full_name}" if p.user_id == game.host_id else f"• {p.full_name}" for p in game.players.values()])

    try:
        await callback.message.edit_text(
            text=f"🏢 **Лобі відкрито! Раунд {game.current_round}/{game.max_rounds}**\n\n"
                 f"👥 Гравців: {game.player_count} / 12\n\nУчасники:\n{players_text}",
            reply_markup=join_lobby_keyboard(game)
        )
    except TelegramBadRequest:
        pass

    mode_names = {"real": "РЕАЛЬНІСТЬ", "games": "ВІДЕОІГРИ", "anime": "ANIME WORLD", "movies": "MOVIES WORLD"}
    await callback.answer(f"🔄 Режим змінено на: {mode_names.get(game.mode, game.mode.upper())}")


# =====================================================================
# 🚀 3. СТАРТ ГРИ (КОРЕКТНИЙ ВИБІР З MOVIE_LOCATIONS)
# =====================================================================
@router.callback_query(F.data == "game_start")
async def handle_game_start(callback: CallbackQuery):
    chat_id = callback.message.chat.id

    success, error_msg = game_manager.start_game(chat_id, callback.from_user.id)
    if not success:
        return await callback.answer(error_msg, show_alert=True)

    game = game_manager.get_game(chat_id)

    # Скидаємо/ініціалізуємо словник голосувань для поточного раунду
    game.votes = {}

    await callback.message.edit_text(
        text=f"🎉 **Раунд {game.current_round}/{game.max_rounds} розпочато!**\n\n"
             f"🎭 Картки та Магазин підказок надіслано кожному в ЛС.\n"
             f"⏱ Час пішов! Обговорюйте та ставте питання в цьому чаті.",
        reply_markup=group_game_keyboard()
    )

    for p_id, role in game.roles.items():
        is_spy = (p_id == game.spy_id)
        if is_spy:
            msg_text = f"🕵️‍♂️ **ТИ ШПИГУН!**\n\nКатегорія раунду: **{game.mode.upper()}**\nВгадай локацію на кнопках нижче, або потягни час!"
        else:
            msg_text = f"🌍 **ТАЄМНА ЛОКАЦІЯ:** {game.location.emoji} *{game.location.name}*\n🎭 **ТВОЯ РОЛЬ:** *{role}*\n\nℹ️ Категорія: **{game.mode.upper()}**"

        try:
            await callback.bot.send_message(
                chat_id=p_id,
                text=msg_text + "\n\n🛒 **Твій персональний магазин та пульт:**",
                reply_markup=private_game_keyboard(game, is_spy=is_spy, page=0)
            )
        except Exception:
            logging.error(f"Не вдалося надіслати картку в ЛС: {p_id}")

    await callback.answer()


# =====================================================================
# 🔄 4. СТАБІЛЬНЕ ГОРТАННЯ СТОРІНОК В ЛС ШПИГУНА
# =====================================================================
@router.callback_query(F.data.startswith("spy_page:"))
async def handle_spy_page_swap(callback: CallbackQuery):
    data_parts = callback.data.split(":")
    page = int(data_parts[1])
    group_chat_id = int(data_parts[2])  # Безпомилково дістаємо ID групи з дата-пакету кнопки

    game = game_manager.get_game(group_chat_id)
    if not game:
        return await callback.answer("❌ Гра завершена або не знайдена.", show_alert=True)

    is_spy = (callback.from_user.id == game.spy_id)

    try:
        await callback.message.edit_reply_markup(
            reply_markup=private_game_keyboard(game, is_spy=is_spy, page=page)
        )
    except TelegramBadRequest:
        pass
    await callback.answer()


# =====================================================================
# 🗳️ 5. ВІДКРИТТЯ ГОЛОСУВАННЯ
# =====================================================================
@router.callback_query(F.data == "begin_voting")
async def handle_begin_voting(callback: CallbackQuery):
    chat_id = callback.message.chat.id
    game = game_manager.get_game(chat_id)
    if not game:
        return await callback.answer("❌ Активну гру не знайдено.", show_alert=True)

    await callback.message.edit_text(
        text="🗳️ **ГОЛОСУВАННЯ ВІДКРИТО!**\n\nНатисніть на ім'я гравця, якого ви вважаєте шпигуном:",
        reply_markup=vote_keyboard(game)
    )
    await callback.answer()


# =====================================================================
# 🎯 6. ОБРОБКА КЛІКУ ГОЛОСУВАННЯ ТА НАРАХУВАННЯ БАЛІВ ЗА РЕЗУЛЬТАТАМИ
# =====================================================================
@router.callback_query(F.data.startswith("vote:"))
async def handle_vote_cast(callback: CallbackQuery):
    chat_id = callback.message.chat.id
    target_id = int(callback.data.split(":")[1])
    voter_id = callback.from_user.id

    game = game_manager.get_game(chat_id)
    if not game:
        return await callback.answer("❌ Гра вже закінчилась.")

    if voter_id not in game.players:
        return await callback.answer("❌ Ви не берете участі в цій грі!", show_alert=True)

    # Записуємо голос (один гравець — один голос)
    game.votes[voter_id] = target_id

    # Якщо проголосували ще не всі, просто оновлюємо статус або сповіщаємо
    current_votes_count = len(game.votes)
    total_players_count = len(game.players)

    if current_votes_count < total_players_count:
        await callback.answer(f"Твій голос враховано! ({current_votes_count}/{total_players_count})")
        return

    # --- ВСІ ПРОГОЛОСУВАЛИ: ПІДБИВАЄМО РЕЗУЛЬТАТИ РАУНДУ ---
    vote_counts = {}
    for t_id in game.votes.values():
        vote_counts[t_id] = vote_counts.get(t_id, 0) + 1

    # Знаходимо лідера голосування
    eliminated_id = max(vote_counts, key=vote_counts.get)
    eliminated_player = game.players.get(eliminated_id)
    eliminated_name = eliminated_player.full_name if eliminated_player else "Невідомий"

    # Статистика голосування текстом
    stats_lines = []
    for p_id, count in vote_counts.items():
        p_obj = game.players.get(p_id)
        name = p_obj.full_name if p_obj else "Гравець"
        stats_lines.append(f"• {name}: отримав {count} голос(ів)")
    stats_text = "\n".join(stats_lines)

    # Перевіряємо, чи є у об'єкта game глобальна таблиця балів game.scores
    if not hasattr(game, 'scores') or not game.scores:
        game.scores = {uid: 0 for uid in game.players.keys()}

    # Логіка визначення переможців та нарахування балів
    result_summary = ""
    if eliminated_id == game.spy_id:
        # Мирні вгадали шпигуна!
        result_summary = f"🎉 **Мирні перемогли!** Вони успішно викрили шпигуна **{eliminated_name}**.\n➕ Усім мирним нараховано по **+1 балу**!"
        for uid in game.players.keys():
            if uid != game.spy_id:
                game.scores[uid] = game.scores.get(uid, 0) + 1
    else:
        # Мирні помилилися і вигнали свого
        spy_obj = game.players.get(game.spy_id)
        spy_name = spy_obj.full_name if spy_obj else "Шпигун"
        result_summary = f"😈 **Шпигун переміг!** Ви вигнали мирного жителя ({eliminated_name}).\n" \
                         f"Справжнім шпигуном був: **{spy_name}**.\n" \
                         f"Таємна локація була: {game.location.emoji} **{game.location.name}**\n" \
                         f"➕ Шпигун отримує **+2 бали**!"
        game.scores[game.spy_id] = game.scores.get(game.spy_id, 0) + 2

    # Виводимо підсумки голосування на екран
    final_report = (
        f"📊 **РЕЗУЛЬТАТИ ГОЛОСУВАННЯ РАУНДУ:**\n\n"
        f"{stats_text}\n\n"
        f"💀 Більшість проголосувала проти: **{eliminated_name}**\n\n"
        f"{result_summary}\n\n"
        f"Переходьте до наступного раунду або дивіться фінал матчу!"
    )

    try:
        await callback.message.edit_text(text=final_report, reply_markup=next_round_keyboard())
    except TelegramBadRequest:
        pass
    await callback.answer("Голосування завершено!")


# =====================================================================
# ⏭️ 7. НАСТУПНИЙ РАУНД / ФІНАЛЬНИЙ ТОП
# =====================================================================
@router.callback_query(F.data == "next_round")
async def handle_next_round(callback: CallbackQuery):
    chat_id = callback.message.chat.id
    game = game_manager.get_game(chat_id)

    if not game:
        return await callback.answer("❌ Сесію гри не знайдено.")

    if game_manager.next_round(chat_id):
        players_text = "\n".join(
            [f"• 👑 {p.full_name}" if p.user_id == game.host_id else f"• {p.full_name}" for p in game.players.values()])
        try:
            await callback.message.edit_text(
                text=f"🏢 **Лобі відкрито! Раунд {game.current_round}/{game.max_rounds}**\n\n"
                     f"👥 Гравців: {game.player_count} / 12\n\nУчасники:\n{players_text}",
                reply_markup=join_lobby_keyboard(game)
            )
        except TelegramBadRequest:
            pass
    else:
        # Гра завершилась повністю — виводимо фінальні бали
        if hasattr(game, 'scores') and game.scores:
            sorted_scores = sorted(game.scores.items(), key=lambda item: item[1], reverse=True)

            score_board = ""
            for idx, (uid, score) in enumerate(sorted_scores, start=1):
                p_obj = game.players.get(uid)
                p_name = p_obj.full_name if p_obj else "Учасник"
                medal = "👑" if idx == 1 else "🥈" if idx == 2 else "🥉" if idx == 3 else "✨"
                score_board += f"{medal} {idx}. **{p_name}** — {score} балів\n"

            winner_id = sorted_scores[0][0]
            winner_name = game.players.get(winner_id).full_name if game.players.get(winner_id) else "Гравець"

            final_text = (
                f"🏆 **МАТЧ ПОВНІСТЮ ЗАВЕРШЕНО!** 🏆\n\n"
                f"📊 **ПІДСУМКОВА ТАБЛИЦЯ ВСІХ РАУНДІВ:**\n{score_board}\n"
                f"👑 Абсолютний лідер гри: **{winner_name}**! Вітаємо!\n\n"
                f"Щоб розпочати новий матч, пропишіть команду `/newgame`."
            )
        else:
            final_text = "🏆 **МАТЧ ЗАВЕРШЕНО!**\n\nМаксимальна кількість раундів вичерпана. Створіть нову гру через `/newgame`."

        await callback.message.edit_text(text=final_text)
        game_manager.delete_game(chat_id)

    await callback.answer()


# =====================================================================
# ❌ 8. СКАСУВАННЯ ГРИ ХОСТОМ
# =====================================================================
@router.callback_query(F.data == "game_cancel")
async def handle_game_cancel(callback: CallbackQuery):
    chat_id = callback.message.chat.id
    game = game_manager.get_game(chat_id)

    if game and callback.from_user.id != game.host_id:
        return await callback.answer("👑 Тільки хост має право скасувати гру!", show_alert=True)

    game_manager.delete_game(chat_id)
    await callback.message.edit_text(
        text="🛑 **Гру примусово скасовано хостом.**\n\nСесію повністю видалено з оперативної пам'яті бота. Почати заново: `/newgame`."
    )
    await callback.answer("🚨 Сесію видалено.")
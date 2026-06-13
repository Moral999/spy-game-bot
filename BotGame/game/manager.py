import random
from typing import Optional
from game.locations import REAL_LOCATIONS, GAME_LOCATIONS
from game.models import Game, GameState, Player, Location


class GameManager:
    def __init__(self) -> None:
        self._games: dict[int, Game] = {}

    def get_game(self, chat_id: int) -> Optional[Game]:
        return self._games.get(chat_id)

    def create_game(self, chat_id: int, host_id: int) -> Game:
        if chat_id in self._games:
            raise ValueError("Гра вже існує у цьому чаті.")
        game = Game(chat_id=chat_id, host_id=host_id)
        self._games[chat_id] = game
        return game

    def delete_game(self, chat_id: int) -> None:
        self._games.pop(chat_id, None)

    def add_player(self, chat_id: int, user_id: int, username: str, full_name: str) -> tuple[bool, str]:
        game = self.get_game(chat_id)
        if not game:
            return False, "Немає активного лобі."
        if game.state != GameState.WAITING:
            return False, "Гра вже розпочалась!"
        if user_id in game.players:
            return False, "Ти вже в грі! 😄"
        if game.player_count >= 12:
            return False, "Максимальна кількість гравців — 12."

        player = Player(user_id=user_id, username=username, full_name=full_name)
        game.players[user_id] = player

        # Ініціалізуємо нуль балів для новачка
        if user_id not in game.scores:
            game.scores[user_id] = 0

        return True, f"✅ {full_name} приєднався до гри!"

    def start_game(self, chat_id: int, requesting_user_id: int) -> tuple[bool, str]:
        game = self.get_game(chat_id)
        if not game:
            return False, "Немає активної гри."
        if requesting_user_id != game.host_id:
            return False, "Тільки хост може почати гру! 👑"
        if game.state != GameState.WAITING:
            return False, "Гра вже запущена."
        if game.player_count < 3:
            return False, f"Потрібно мінімум 3 гравці. Зараз: {game.player_count}."

        if game.mode == "games":
            location_pool = GAME_LOCATIONS
        else:
            location_pool = REAL_LOCATIONS

        location = random.choice(location_pool)
        game.location = location
        game.purchased_hints.clear()

        spy: Player = random.choice(list(game.players.values()))
        spy.is_spy = True
        game.spy_id = spy.user_id

        available_roles = location.roles.copy()
        random.shuffle(available_roles)

        for player in game.players.values():
            if player.is_spy:
                game.roles[player.user_id] = "🕵️ Шпигун"
                continue

            if available_roles:
                role = available_roles.pop(0)
            else:
                role = random.choice(location.roles)

            game.roles[player.user_id] = role

        game.state = GameState.ACTIVE
        return True, ""

    def next_round(self, chat_id: int) -> bool:
        """Переводить гру в режим очікування нового раунду, скидаючи параметри."""
        game = self.get_game(chat_id)
        if not game or game.current_round >= game.max_rounds:
            return False

        game.current_round += 1
        game.state = GameState.WAITING
        game.location = None
        game.spy_id = None
        game.roles.clear()

        for player in game.players.values():
            player.is_spy = False
            player.is_eliminated = False
            player.vote_for = None

        return True

    def start_voting(self, chat_id: int, requesting_user_id: int) -> tuple[bool, str]:
        game = self.get_game(chat_id)
        if not game:
            return False, "Немає активної гри."
        if game.state != GameState.ACTIVE:
            return False, "Голосування можливе лише під час активної гри."

        game.state = GameState.VOTING
        for player in game.players.values():
            player.vote_for = None

        return True, ""

    def cast_vote(self, chat_id: int, voter_id: int, target_id: int) -> tuple[bool, str]:
        game = self.get_game(chat_id)
        if not game or game.state != GameState.VOTING:
            return False, "Зараз не фаза голосування."
        if voter_id == target_id:
            return False, "Не можна голосувати за себе! ❌"

        voter = game.players.get(voter_id)
        if not voter or voter.is_eliminated:
            return False, "Ти не можеш голосувати."
        if voter.vote_for is not None:
            return False, "Ти вже віддав свій голос! 🗳️"

        voter.vote_for = target_id
        return True, "Твій голос враховано таємно! 🤫"

    def count_votes(self, chat_id: int) -> dict[int, int]:
        game = self.get_game(chat_id)
        if not game:
            return {}
        votes: dict[int, int] = {uid: 0 for uid in game.players if not game.players[uid].is_eliminated}
        for player in game.players.values():
            if player.vote_for and player.vote_for in votes:
                votes[player.vote_for] += 1
        return votes

    def resolve_vote(self, chat_id: int) -> dict:
        game = self.get_game(chat_id)
        if not game:
            return {}

        votes = self.count_votes(chat_id)
        max_votes = max(votes.values(), default=0)

        eliminated_id: Optional[int] = None
        was_spy = False
        spy_wins = True

        if max_votes > 0:
            candidates = [uid for uid, v in votes.items() if v == max_votes]
            if len(candidates) == 1:
                eliminated_id = candidates[0]
                game.players[eliminated_id].is_eliminated = True
                was_spy = (eliminated_id == game.spy_id)
                spy_wins = not was_spy

        # НАРАХУВАННЯ БАЛІВ
        if spy_wins:
            if game.spy_id in game.scores:
                game.scores[game.spy_id] += 3
        else:
            for uid, player in game.players.items():
                if uid != game.spy_id and player.vote_for == game.spy_id:
                    game.scores[uid] += 1

        game.state = GameState.FINISHED

        is_match_over = game.current_round >= game.max_rounds
        return {
            "eliminated_id": eliminated_id,
            "was_spy": was_spy,
            "spy_wins": spy_wins,
            "votes": votes,
            "is_match_over": is_match_over
        }

    def spy_guess_location(self, chat_id: int, spy_id: int, guess: str) -> bool:
        game = self.get_game(chat_id)
        if not game or not game.location:
            return False

        correct = game.location.name.lower().strip() == guess.lower().strip()

        # Нарахування балів при миттєвому вгадуванні шпигуном
        if correct:
            game.scores[spy_id] += 3

        game.state = GameState.FINISHED
        return correct


game_manager = GameManager()
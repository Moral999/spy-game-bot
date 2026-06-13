from enum import Enum
from typing import Optional


class GameState(Enum):
    WAITING = "waiting"
    ACTIVE = "active"
    VOTING = "voting"
    FINISHED = "finished"


class Location:
    def __init__(self, name: str, emoji: str, category: str, roles: list[str]):
        self.name: str = name
        self.emoji: str = emoji
        self.category: str = category
        self.roles: list[str] = roles


class Player:
    def __init__(self, user_id: int, username: str, full_name: str):
        self.user_id: int = user_id
        self.username: str = username
        self.full_name: str = full_name
        self.is_spy: bool = False
        self.is_eliminated: bool = False
        self.vote_for: Optional[int] = None

    @property
    def display_name(self) -> str:
        if self.username:
            return f"@{self.username}"
        return self.full_name

    @property
    def mention(self) -> str:
        return f'<a href="tg://user?id={self.user_id}">{self.full_name}</a>'


class Game:
    def __init__(self, chat_id: int, host_id: int):
        self.chat_id: int = chat_id
        self.host_id: int = host_id
        self.players: dict[int, Player] = {}
        self.state: GameState = GameState.WAITING
        self.location: Optional[Location] = None
        self.spy_id: Optional[int] = None
        self.roles: dict[int, str] = {}
        self.mode: str = "real"  # "real" або "games"

        # --- НОВА СИСТЕМА МАТЧІВ ТА БАЛІВ ---
        self.current_round: int = 1
        self.max_rounds: int = 3
        self.scores: dict[int, int] = {}  # user_id -> бали
        self.purchased_hints: set[str] = set()  # Підказки, куплені в цьому раунді

    @property
    def player_count(self) -> int:
        return len(self.players)

    @property
    def active_players(self) -> list[Player]:
        return [p for p in self.players.values() if not p.is_eliminated]
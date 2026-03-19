import random
import string
import logging
from typing import Optional
from backend.game.engine import GameEngine

logger = logging.getLogger(__name__)


def _generate_code(length: int = 6) -> str:
    return "".join(random.choices(string.ascii_uppercase + string.digits, k=length))


def _generate_token(length: int = 24) -> str:
    return "".join(random.choices(string.ascii_letters + string.digits, k=length))


class GameManager:
    """In-memory registry of active GameEngine instances."""

    def __init__(self):
        self._games: dict[str, GameEngine] = {}
        self._admin_tokens: dict[str, str] = {}  # game_code → admin_token

    def create_game(self, num_rounds: int = 10) -> tuple[str, str]:
        """Returns (game_code, admin_token)."""
        # ensure unique code
        while True:
            code = _generate_code()
            if code not in self._games:
                break
        token = _generate_token()
        self._games[code] = GameEngine(game_code=code, num_rounds=num_rounds)
        self._admin_tokens[code] = token
        logger.info(f"Game created: {code}")
        return code, token

    def get_game(self, code: str) -> Optional[GameEngine]:
        return self._games.get(code.upper())

    def verify_admin(self, code: str, token: str) -> bool:
        return self._admin_tokens.get(code.upper()) == token

    def remove_game(self, code: str) -> None:
        self._games.pop(code.upper(), None)
        self._admin_tokens.pop(code.upper(), None)
        logger.info(f"Game removed: {code}")


# singleton shared across the app
game_manager = GameManager()

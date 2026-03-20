import logging
import random
from typing import Dict, List, Optional
from backend.game.player import Player
from backend.game.market import Market
from backend.game.config import MarketConfig

NUM_ROUNDS = 10
POSSIBLE_ACTIONS = [-1, -2, 1, 2, 0]


def display_action(action: int) -> str:
    if action == 0:
        return "PASS"
    elif action == 1:
        return "BUY Stock 1"
    elif action == 2:
        return "BUY Stock 2"
    elif action == -1:
        return "SELL ALL Stock 1"
    elif action == -2:
        return "SELL ALL Stock 2"
    return str(action)


def is_valid_action(action: int) -> bool:
    return action in POSSIBLE_ACTIONS


class GameStatus:
    WAITING = "waiting"
    ACTIVE = "active"
    FINISHED = "finished"


class GameEngine:
    def __init__(self, game_code: str, num_rounds: int = NUM_ROUNDS):
        self.game_code = game_code
        self.num_rounds = num_rounds
        self.status: str = GameStatus.WAITING

        rng = random.Random()  # each game has its own RNG — no shared global seed
        self.market = Market(MarketConfig(), rng)

        self.players: Dict[str, Player] = {}
        # player_name → socket session id (for active connection tracking)
        self.connections: Dict[str, str] = {}
        self.actions: Dict[str, int] = {}
        self.round_id: int = 1

    # ---- lobby ----

    def can_join(self, player_name: str) -> tuple[bool, str]:
        if self.status == GameStatus.FINISHED:
            return False, "Game has already finished."
        if self.status == GameStatus.ACTIVE and player_name not in self.players:
            return False, "Game has already started."
        if player_name in self.connections:
            return False, "Name already taken by a connected player."
        return True, ""

    def player_connects(self, player_name: str, sid: str) -> bool:
        ok, _ = self.can_join(player_name)
        if not ok:
            return False
        self.connections[player_name] = sid
        return True

    def player_disconnects(self, player_name: str) -> None:
        self.connections.pop(player_name, None)

    def sid_for(self, player_name: str) -> Optional[str]:
        return self.connections.get(player_name)

    # ---- game flow ----

    def start(self) -> bool:
        if not self.connections:
            logging.warning("Need at least 1 player to start.")
            return False
        if self.status != GameStatus.WAITING:
            return False
        self.status = GameStatus.ACTIVE
        for name in list(self.connections.keys()):
            self.players[name] = Player(username=name)
        self.round_id = 1
        self.actions = {}
        return True

    def player_acts(self, player_name: str, sid: str, action: int) -> tuple[bool, str]:
        if self.status != GameStatus.ACTIVE:
            return False, "Game is not active."
        if player_name not in self.players:
            return False, "Player not in game."
        if self.connections.get(player_name) != sid:
            return False, "Session mismatch."
        if not is_valid_action(action):
            return False, "Invalid action."
        if player_name in self.actions:
            return False, "Already acted this round."
        self.actions[player_name] = action
        return True, ""

    def all_players_acted(self) -> bool:
        return all(p in self.actions for p in self.players)

    def end_round(self) -> None:
        # default missing players to PASS
        for name in self.players:
            if name not in self.actions:
                self.actions[name] = 0
                logging.warning(f"Player {name} did not act — defaulting to PASS")

        # update players (execute their trades at current prices)
        current_prices = self.market.prices[-1]
        for name, player in self.players.items():
            player.update1(self.actions[name], current_prices)

        # update market prices based on new holdings
        self.market.update(list(self.players.values()))

        # revalue portfolios at new prices
        new_prices = self.market.prices[-1]
        for player in self.players.values():
            player.update2(new_prices)

        self.round_id += 1
        self.actions = {}

        if self.round_id > self.num_rounds:
            self.status = GameStatus.FINISHED
            logging.info(f"Game {self.game_code} finished.")

    def reset(self) -> None:
        rng = random.Random()
        self.market = Market(MarketConfig(), rng)
        self.players = {}
        self.connections = {}
        self.actions = {}
        self.round_id = 1
        self.status = GameStatus.WAITING

    # ---- data preparation ----

    def state_for_player(self, player_name: str) -> dict:
        player = self.players.get(player_name)
        has_acted = player_name in self.actions
        return {
            "status": self.status,
            "round": self.round_id,
            "num_rounds": self.num_rounds,
            "price1": int(round(self.market.prices[-1][0])),
            "price2": int(round(self.market.prices[-1][1])),
            "has_acted": has_acted,
            "actions": [] if has_acted else [
                {"value": a, "label": display_action(a)} for a in POSSIBLE_ACTIONS
            ],
            "stock1": player.number_stock1 if player else 0,
            "stock2": player.number_stock2 if player else 0,
            "cash": int(round(player.actual_money)) if player else 0,
            "value": int(round(player.current_value)) if player else 0,
        }

    def state_for_admin(self) -> dict:
        players_status = []
        if self.status == GameStatus.ACTIVE:
            for name, player in self.players.items():
                players_status.append({
                    "name": name,
                    "acted": name in self.actions,
                    "value": int(round(player.current_value)),
                    "stock1": player.number_stock1,
                    "stock2": player.number_stock2,
                })
        else:
            for name in self.connections:
                players_status.append({"name": name, "acted": False, "value": 0, "stock1": 0, "stock2": 0})

        return {
            "status": self.status,
            "round": self.round_id,
            "num_rounds": self.num_rounds,
            "price1": int(round(self.market.prices[-1][0])),
            "price2": int(round(self.market.prices[-1][1])),
            "price_history1": [int(round(p[0])) for p in self.market.prices],
            "price_history2": [int(round(p[1])) for p in self.market.prices],
            "players": players_status,
            "all_acted": self.all_players_acted(),
            "connected_count": len(self.connections),
        }

    def state_for_results(self) -> dict:
        ranking = sorted(
            [{"name": p.username, "value": int(round(p.current_value))} for p in self.players.values()],
            key=lambda x: x["value"],
            reverse=True,
        )
        return {
            "status": self.status,
            "round": self.round_id,
            "num_rounds": self.num_rounds,
            "price_history1": [p[0] for p in self.market.prices],
            "price_history2": [p[1] for p in self.market.prices],
            "ranking": ranking,
        }

    def get_actions_for_persistence(self) -> List[dict]:
        return [
            {"player": name, "action": action, "round": self.round_id}
            for name, action in self.actions.items()
        ]

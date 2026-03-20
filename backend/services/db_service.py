import logging
from datetime import datetime
from sqlalchemy import select
from backend.database import AsyncSessionLocal
from backend.models.db import GameSession, PlayerRecord, RoundRecord, ActionRecord

logger = logging.getLogger(__name__)


async def save_game(code: str, token: str, num_rounds: int) -> None:
    async with AsyncSessionLocal() as session:
        session.add(GameSession(code=code, admin_token=token, num_rounds=num_rounds))
        await session.commit()
    logger.info(f"DB: saved game {code}")


async def save_round(code: str, round_number: int, price1: float, price2: float, actions: dict) -> None:
    async with AsyncSessionLocal() as session:
        result = await session.execute(select(GameSession).where(GameSession.code == code))
        game = result.scalar_one_or_none()
        if not game:
            return
        session.add(RoundRecord(game_id=game.id, round_number=round_number, price1=price1, price2=price2))
        for player_name, action in actions.items():
            session.add(ActionRecord(
                game_id=game.id,
                round_number=round_number,
                player_username=player_name,
                action=action,
            ))
        await session.commit()
    logger.info(f"DB: saved round {round_number} for game {code}")


async def save_final_results(code: str, ranking: list) -> None:
    async with AsyncSessionLocal() as session:
        result = await session.execute(select(GameSession).where(GameSession.code == code))
        game = result.scalar_one_or_none()
        if not game:
            return
        game.status = "finished"
        game.finished_at = datetime.utcnow()
        for rank, entry in enumerate(ranking, start=1):
            session.add(PlayerRecord(
                game_id=game.id,
                username=entry["name"],
                final_value=entry["value"],
                final_rank=rank,
            ))
        await session.commit()
    logger.info(f"DB: saved final results for game {code}")

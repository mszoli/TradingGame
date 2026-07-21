import io
import qrcode
from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from sqlalchemy import select
from backend.services.game_manager import game_manager
from backend.services.db_service import save_game
from backend.database import AsyncSessionLocal
from backend.models.db import GameSession, PlayerRecord
from backend.config import settings

router = APIRouter(prefix="/api")


class CreateGameRequest(BaseModel):
    num_rounds: int = 10


class CreateGameResponse(BaseModel):
    code: str
    admin_token: str
    player_url: str
    admin_url: str
    qr_url: str


@router.post("/games", response_model=CreateGameResponse)
async def create_game(body: CreateGameRequest):
    if body.num_rounds < 1 or body.num_rounds > 1000:
        raise HTTPException(status_code=400, detail="num_rounds must be between 1 and 1000")
    code, token = game_manager.create_game(num_rounds=body.num_rounds)
    await save_game(code, token, body.num_rounds)
    base = settings.public_base_url.rstrip("/")
    return CreateGameResponse(
        code=code,
        admin_token=token,
        player_url=f"{base}/game/{code}/play",
        admin_url=f"{base}/game/{code}/admin?token={token}",
        qr_url=f"{base}/api/games/{code}/qr",
    )


@router.get("/games/{code}/qr")
async def game_qr(code: str):
    game = game_manager.get_game(code)
    if not game:
        raise HTTPException(status_code=404, detail="Game not found")
    player_url = f"{settings.public_base_url.rstrip('/')}/game/{code}/play"
    img = qrcode.make(player_url)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    buf.seek(0)
    return StreamingResponse(buf, media_type="image/png")


@router.get("/games")
async def list_games():
    async with AsyncSessionLocal() as session:
        result = await session.execute(
            select(GameSession).order_by(GameSession.created_at.desc())
        )
        games = result.scalars().all()
    return [
        {
            "code": g.code,
            "status": g.status,
            "num_rounds": g.num_rounds,
            "created_at": g.created_at.isoformat() if g.created_at else None,
            "finished_at": g.finished_at.isoformat() if g.finished_at else None,
        }
        for g in games
    ]


@router.get("/games/{code}/results")
async def game_results(code: str):
    async with AsyncSessionLocal() as session:
        result = await session.execute(select(GameSession).where(GameSession.code == code.upper()))
        game = result.scalar_one_or_none()
        if not game:
            raise HTTPException(status_code=404, detail="Game not found")
        players_result = await session.execute(
            select(PlayerRecord)
            .where(PlayerRecord.game_id == game.id)
            .order_by(PlayerRecord.final_rank)
        )
        players = players_result.scalars().all()
    return {
        "code": game.code,
        "status": game.status,
        "num_rounds": game.num_rounds,
        "created_at": game.created_at.isoformat() if game.created_at else None,
        "finished_at": game.finished_at.isoformat() if game.finished_at else None,
        "ranking": [
            {"rank": p.final_rank, "name": p.username, "value": int(round(p.final_value))}
            for p in players
        ],
    }


@router.get("/games/{code}/status")
async def game_status(code: str):
    game = game_manager.get_game(code)
    if not game:
        raise HTTPException(status_code=404, detail="Game not found")
    return {
        "code": code,
        "status": game.status,
        "round": game.round_id,
        "num_rounds": game.num_rounds,
        "connected": game.state_for_admin()["connected_count"],
    }

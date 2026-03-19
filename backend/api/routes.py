import io
import qrcode
from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from backend.services.game_manager import game_manager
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
    if body.num_rounds < 1 or body.num_rounds > 50:
        raise HTTPException(status_code=400, detail="num_rounds must be between 1 and 50")
    code, token = game_manager.create_game(num_rounds=body.num_rounds)
    base = settings.public_base_url.rstrip("/")
    return CreateGameResponse(
        code=code,
        admin_token=token,
        player_url=f"{base}/game/{code}",
        admin_url=f"{base}/game/{code}/admin?token={token}",
        qr_url=f"{base}/api/games/{code}/qr",
    )


@router.get("/games/{code}/qr")
async def game_qr(code: str):
    game = game_manager.get_game(code)
    if not game:
        raise HTTPException(status_code=404, detail="Game not found")
    player_url = f"{settings.public_base_url.rstrip('/')}/game/{code}"
    img = qrcode.make(player_url)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    buf.seek(0)
    return StreamingResponse(buf, media_type="image/png")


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

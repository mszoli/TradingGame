import logging
from contextlib import asynccontextmanager
from pathlib import Path

import socketio
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

from backend.config import settings
from backend.database import init_db
from backend.api.routes import router
from backend.api.sockets import make_sio, register_handlers

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

FRONTEND_DIR = Path(__file__).parent.parent / "frontend" / "dist"


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    logger.info("Database initialized.")
    yield


app = FastAPI(title="Trading Game", lifespan=lifespan)
app.include_router(router)

# Socket.IO
sio = make_sio(settings.redis_url)
register_handlers(sio)
sio_app = socketio.ASGIApp(sio, other_asgi_app=app)

# Serve built Svelte frontend
if FRONTEND_DIR.exists():
    app.mount("/assets", StaticFiles(directory=FRONTEND_DIR / "assets"), name="assets")

    @app.get("/{full_path:path}")
    async def serve_spa(full_path: str):
        # API routes are handled before this catch-all
        index = FRONTEND_DIR / "index.html"
        return FileResponse(index)
else:
    logger.warning(f"Frontend build not found at {FRONTEND_DIR}. Run `npm run build` in /frontend.")


# Entry point for uvicorn — use the sio_app wrapper so Socket.IO works
def get_app():
    return sio_app

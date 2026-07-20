import logging
import socketio
from backend.services.game_manager import game_manager
from backend.services.db_service import save_round, save_final_results
from backend.game.engine import GameStatus

logger = logging.getLogger(__name__)

# ping_interval: how often the server pings each client.
# ping_timeout: how long the server waits for a pong before declaring the
# connection dead. Kept generous (worst case ~70s to detect a truly dead
# client) so a flaky classroom wifi with 50 phones on one AP doesn't get
# players falsely disconnected during a brief dead spot. This only affects
# how fast a dead connection is noticed — game state is still pushed
# immediately on every change, so it doesn't hurt the real-time feel.
PING_INTERVAL = 25
PING_TIMEOUT = 45


def make_sio() -> socketio.AsyncServer:
    # No Redis message queue: game_manager is a single in-memory registry
    # (one GameEngine per process), so this only ever runs as one process —
    # a Redis pub/sub layer would add an external dependency with no benefit.
    # Load-tested with a flaky local Redis wired in and it measurably dropped
    # broadcasts during brief pub/sub reconnects; the plain in-memory manager
    # has no such failure mode since delivery never leaves the process.
    return socketio.AsyncServer(
        async_mode="asgi",
        cors_allowed_origins="*",
        ping_timeout=PING_TIMEOUT,
        ping_interval=PING_INTERVAL,
    )


# sid → (game_code, player_name, role)  role: "player" | "admin" | "results"
_sessions: dict[str, tuple[str, str, str]] = {}


def register_handlers(sio: socketio.AsyncServer):

    # ------------------------------------------------------------------ helpers

    async def _push_player(sio, game, player_name: str):
        sid = game.sid_for(player_name)
        if sid:
            await sio.emit("game_state", game.state_for_player(player_name), to=sid)

    async def _push_all_players(sio, game):
        for name in game.players:
            await _push_player(sio, game, name)

    async def _push_admin(sio, game):
        await sio.emit("admin_state", game.state_for_admin(), room=f"{game.game_code}_admin")

    async def _push_results(sio, game):
        await sio.emit("results_state", game.state_for_results(), room=f"{game.game_code}_results")

    async def _push_all(sio, game):
        await _push_all_players(sio, game)
        await _push_admin(sio, game)
        await _push_results(sio, game)

    # ------------------------------------------------------------------ connect / disconnect

    @sio.on("connect")
    async def on_connect(sid, environ, auth):
        logger.debug(f"connect: {sid}")

    @sio.on("disconnect")
    async def on_disconnect(sid):
        session = _sessions.pop(sid, None)
        if not session:
            return
        game_code, player_name, role = session
        game = game_manager.get_game(game_code)
        if not game:
            return

        if role == "player":
            game.player_disconnects(player_name, sid)
            # If a newer sid already reclaimed this player's slot (fast
            # reconnect racing ahead of this stale disconnect event), leave
            # them marked as connected — don't announce a disconnect that no
            # longer reflects reality.
            if game.sid_for(player_name) is None:
                logger.info(f"Player {player_name} disconnected from game {game_code}")
                await _push_admin(sio, game)

    # ------------------------------------------------------------------ player join

    @sio.on("join_game")
    async def on_join_game(sid, data):
        game_code = (data.get("game_code") or "").strip().upper()
        player_name = (data.get("player_name") or "").strip()
        client_id = (data.get("client_id") or "").strip()

        if not game_code or not player_name or not client_id:
            await sio.emit("error", {"message": "game_code, player_name and client_id are required."}, to=sid)
            return

        game = game_manager.get_game(game_code)
        if not game:
            await sio.emit("error", {"message": "Game not found."}, to=sid)
            return

        # can_join + player_connects both key off (player_name, client_id), so
        # a reconnect from the same browser (same client_id) always succeeds
        # and reclaims the slot with the new sid — regardless of game status —
        # while a genuinely different client using the same name is rejected.
        ok, reason = game.can_join(player_name, client_id)
        if not ok:
            await sio.emit("error", {"message": reason}, to=sid)
            return

        success = game.player_connects(player_name, sid, client_id)
        if not success:
            await sio.emit("error", {"message": "Could not join game."}, to=sid)
            return

        _sessions[sid] = (game_code, player_name, "player")
        await sio.enter_room(sid, game_code)

        logger.info(f"Player {player_name} joined game {game_code}")

        await sio.emit("joined", {"player_name": player_name, "game_code": game_code}, to=sid)
        await sio.emit("game_state", game.state_for_player(player_name), to=sid)
        await _push_admin(sio, game)

    # ------------------------------------------------------------------ admin join

    @sio.on("join_admin")
    async def on_join_admin(sid, data):
        game_code = (data.get("game_code") or "").strip().upper()
        token = (data.get("token") or "").strip()

        game = game_manager.get_game(game_code)
        if not game:
            await sio.emit("error", {"message": "Game not found."}, to=sid)
            return

        if not game_manager.verify_admin(game_code, token):
            await sio.emit("error", {"message": "Invalid admin token."}, to=sid)
            return

        _sessions[sid] = (game_code, "admin", "admin")
        await sio.enter_room(sid, f"{game_code}_admin")
        await sio.enter_room(sid, game_code)

        await sio.emit("admin_state", game.state_for_admin(), to=sid)
        logger.info(f"Admin joined game {game_code}")

    # ------------------------------------------------------------------ results join

    @sio.on("join_results")
    async def on_join_results(sid, data):
        game_code = (data.get("game_code") or "").strip().upper()

        game = game_manager.get_game(game_code)
        if not game:
            await sio.emit("error", {"message": "Game not found."}, to=sid)
            return

        _sessions[sid] = (game_code, "results", "results")
        await sio.enter_room(sid, f"{game_code}_results")

        await sio.emit("results_state", game.state_for_results(), to=sid)

    # ------------------------------------------------------------------ player action

    @sio.on("player_action")
    async def on_player_action(sid, data):
        session = _sessions.get(sid)
        if not session or session[2] != "player":
            await sio.emit("error", {"message": "Not authenticated as player."}, to=sid)
            return

        game_code, player_name, _ = session
        game = game_manager.get_game(game_code)
        if not game:
            return

        try:
            action = int(data.get("action"))
        except (TypeError, ValueError):
            await sio.emit("error", {"message": "Invalid action value."}, to=sid)
            return

        ok, reason = game.player_acts(player_name, sid, action)
        if not ok:
            await sio.emit("error", {"message": reason}, to=sid)
            return

        logger.info(f"Player {player_name} action={action} round={game.round_id}")

        # Confirm to the player (hide action buttons)
        await sio.emit("game_state", game.state_for_player(player_name), to=sid)
        # Update admin with new acted status
        await _push_admin(sio, game)

    # ------------------------------------------------------------------ admin controls

    @sio.on("admin_start_game")
    async def on_admin_start_game(sid, data):
        session = _sessions.get(sid)
        if not session or session[2] != "admin":
            await sio.emit("error", {"message": "Admin only."}, to=sid)
            return

        game_code = session[0]
        game = game_manager.get_game(game_code)
        if not game:
            return

        ok = game.start()
        if not ok:
            await sio.emit("error", {"message": "Cannot start game (already started or no players)."}, to=sid)
            return

        logger.info(f"Game {game_code} started")
        await _push_all(sio, game)

    @sio.on("admin_end_round")
    async def on_admin_end_round(sid, data):
        session = _sessions.get(sid)
        if not session or session[2] != "admin":
            await sio.emit("error", {"message": "Admin only."}, to=sid)
            return

        game_code = session[0]
        game = game_manager.get_game(game_code)
        if not game:
            return

        if game.status != GameStatus.ACTIVE:
            await sio.emit("error", {"message": "Game is not active."}, to=sid)
            return

        round_before = game.round_id
        actions_snapshot = dict(game.actions)
        prices_before = game.market.prices[-1]
        game.end_round()
        logger.info(f"Game {game_code} round ended. Now round {game.round_id}. Status: {game.status}")
        await save_round(game_code, round_before, prices_before[0], prices_before[1], actions_snapshot)
        if game.status == GameStatus.FINISHED:
            await save_final_results(game_code, game.state_for_results()["ranking"])
        await _push_all(sio, game)

    @sio.on("admin_kick_player")
    async def on_admin_kick_player(sid, data):
        session = _sessions.get(sid)
        if not session or session[2] != "admin":
            await sio.emit("error", {"message": "Admin only."}, to=sid)
            return

        game_code = session[0]
        game = game_manager.get_game(game_code)
        if not game:
            return

        player_name = (data.get("player_name") or "").strip()
        if not player_name:
            return

        kicked_sid = game.remove_player(player_name)
        logger.info(f"Player {player_name} kicked from game {game_code}")

        if kicked_sid:
            await sio.emit("kicked", {"message": "You were removed from the game by the host."}, to=kicked_sid)
            await sio.disconnect(kicked_sid)

        await _push_admin(sio, game)

    @sio.on("admin_reset_game")
    async def on_admin_reset_game(sid, data):
        session = _sessions.get(sid)
        if not session or session[2] != "admin":
            await sio.emit("error", {"message": "Admin only."}, to=sid)
            return

        game_code = session[0]
        game = game_manager.get_game(game_code)
        if not game:
            return

        game.reset()
        logger.info(f"Game {game_code} reset")
        await _push_admin(sio, game)
        await _push_results(sio, game)

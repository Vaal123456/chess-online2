import asyncio
import json
import random
import re
import asyncssh
import chess
import websockets

rooms = {}
_server = None
_tunnel_conn = None
_public_host = ""

async def _handler(websocket):
    path = websocket.request.path.strip("/").split("/")
    if len(path) < 3 or path[0] != "ws":
        await websocket.close()
        return

    action, room_code = path[1], path[2]

    if action == "create":
        code = str(random.randint(1000, 9999))
        while code in rooms:
            code = str(random.randint(1000, 9999))
        rooms[code] = {"board": chess.Board(), "players": [websocket]}
        room_code = code
        player_color = "white"
        await websocket.send(json.dumps({
            "type": "created",
            "code": code,
            "invite": f"{_public_host}:{code}" if _public_host else code
        }))

    elif action == "join":
        if room_code not in rooms or len(rooms[room_code]["players"]) >= 2:
            await websocket.send(json.dumps({"type": "error", "message": "Комната не найдена"}))
            await websocket.close()
            return
        rooms[room_code]["players"].append(websocket)
        player_color = "black"
        await websocket.send(json.dumps({"type": "joined", "code": room_code}))
        for p in rooms[room_code]["players"]:
            await p.send(json.dumps({"type": "start", "fen": rooms[room_code]["board"].fen()}))
    else:
        await websocket.close()
        return

    try:
        async for raw in websocket:
            data = json.loads(raw)
            room = rooms.get(room_code)
            if not room:
                break

            if data.get("type") == "move":
                board = room["board"]
                if (board.turn == chess.WHITE and player_color != "white") or (board.turn == chess.BLACK and player_color != "black"):
                    continue
                move = chess.Move.from_uci(data.get("move"))
                if move in board.legal_moves:
                    board.push(move)
                    for p in room["players"]:
                        await p.send(json.dumps({
                            "type": "update",
                            "fen": board.fen(),
                            "last_move": data.get("move"),
                            "comment": data.get("comment", ""),
                            "is_check": board.is_check(),
                        }))

            elif data.get("type") == "chat":
                for p in room["players"]:
                    await p.send(json.dumps({
                        "type": "chat",
                        "sender": "Белые" if player_color == "white" else "Чёрные",
                        "color": player_color,
                        "text": data.get("text", ""),
                    }))
    except Exception:
        pass
    finally:
        if room_code in rooms:
            for p in rooms[room_code]["players"]:
                if p != websocket:
                    try:
                        await p.send(json.dumps({"type": "opponent_left"}))
                    except Exception:
                        pass
            del rooms[room_code]

async def _open_ssh_tunnel() -> str:
    """Открывает бесплатный SSH-туннель (Serveo или Pinggy) и возвращает публичный домен."""
    global _tunnel_conn
    gateways = [
        ("serveo.net", 22, "serveo", 80),
        ("a.pinggy.io", 443, "pinggy", 0),
    ]
    for host, port, user, remote_port in gateways:
        try:
            conn = await asyncio.wait_for(
                asyncssh.connect(host, port=port, username=user, password="", known_hosts=None),
                timeout=12
            )
            listener = await conn.forward_remote_port("", remote_port, "127.0.0.1", 8000)
            # Читаем выданную ссылку из stdout/stderr SSH-сессии
            proc = await conn.create_process()
            for _ in range(15):
                line = await asyncio.wait_for(proc.stdout.readline(), timeout=5)
                if not line:
                    break
                match = re.search(r"https?://([a-zA-Z0-9.-]+)", line)
                if match:
                    _tunnel_conn = conn
                    return match.group(1)
            conn.close()
        except Exception:
            continue
    raise RuntimeError("Не удалось открыть туннель. Проверьте интернет.")

async def ensure_host_server():
    """Запускает локальный сервер и туннель в интернет."""
    global _server, _public_host
    if _server is None:
        _server = await websockets.serve(_handler, "0.0.0.0", 8000)
    if not _public_host:
        _public_host = await _open_ssh_tunnel()

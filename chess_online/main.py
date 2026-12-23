import json
import chess
import flet as ft
import websockets
from menu import build_main_menu
from game_ui import ChessGameView
from embedded_server import ensure_host_server

def main(page: ft.Page):
    page.title = "Шахматы"
    page.bgcolor = "#262421"
    page.padding = 10
    page.horizontal_alignment = ft.CrossAxisAlignment.CENTER
    page.vertical_alignment = ft.MainAxisAlignment.CENTER

    ws = None
    room_input = ft.TextField(hint_text="Код приглашения", width=185, height=48, text_align=ft.TextAlign.CENTER, bgcolor="#33302C", color="white")
    menu_status = ft.Text("", color="#FF6B6B", size=13, text_align=ft.TextAlign.CENTER)

    def open_menu(e=None):
        nonlocal ws
        if ws:
            page.run_task(ws.close)
            ws = None
        build_main_menu(
            page,
            on_local_play=lambda _: (game.show(flip=False), page.update()),
            on_online_create=lambda _: page.run_task(start_as_host),
            on_online_join=lambda _: page.run_task(join_as_guest, room_input.value.strip()),
            room_input=room_input,
            menu_status=menu_status,
        )

    game = ChessGameView(page, open_menu)

    async def send_ws(payload: dict):
        if ws:
            await ws.send(json.dumps(payload))

    def copy_invite(invite_code: str):
        page.set_clipboard(invite_code)
        game.add_chat("Система", "Код скопирован! Отправьте его другу.", "#BACA44")
        page.update()

    async def listen(socket):
        try:
            async for raw in socket:
                data = json.loads(raw)
                t = data.get("type")
                if t == "created":
                    invite = data["invite"]
                    game.show(flip=False, color="white", send_cb=send_ws)
                    game.status_text.value = f"Комната {data['code']}"
                    game.chat_list.controls.append(
                        ft.Row([
                            ft.Text(f"Код: {invite}", size=12, weight=ft.FontWeight.BOLD, color="#BACA44", expand=True),
                            ft.Button(content="Копировать", height=28, bgcolor="#4A6B32", color="white", on_click=lambda _: copy_invite(invite)),
                        ])
                    )
                elif t == "joined":
                    game.show(flip=True, color="black", send_cb=send_ws)
                    game.add_chat("Система", f"Вы вошли в комнату {data['code']}.", "#64B5F6")
                elif t == "start":
                    game.board.set_fen(data["fen"])
                    game.add_chat("Система", "Друг подключился! Игра началась.", "#BACA44")
                    game.update_ui()
                elif t == "update":
                    game.board.set_fen(data["fen"])
                    game.last_move = chess.Move.from_uci(data["last_move"])
                    if game.can_i_move() and data.get("comment"):
                        game.comment_text.value = data["comment"]
                        game.comment_text.color = "#FF8A8A" if data.get("is_check") else "#E8E6E3"
                    game.update_ui()
                elif t == "chat":
                    game.add_chat(data["sender"], data["text"], "#BACA44" if data["color"] == "white" else "#64B5F6")
                elif t == "opponent_left":
                    game.add_chat("Система", "Соперник отключился.", "#FF6B6B")
                elif t == "error":
                    menu_status.value = data["message"]
                page.update()
        except Exception:
            pass

    async def start_as_host():
        nonlocal ws
        menu_status.value = "Поднимаем сервер и туннель..."
        page.update()
        try:
            await ensure_host_server()
            ws = await websockets.connect("ws://127.0.0.1:8000/ws/create/0000")
            page.run_task(listen, ws)
        except Exception as ex:
            menu_status.value = f"Ошибка: {ex}"
            page.update()

    async def join_as_guest(invite_str: str):
        nonlocal ws
        if ":" not in invite_str:
            menu_status.value = "Вставьте полный код приглашения (с двоеточием)"
            page.update()
            return
        host, code = invite_str.rsplit(":", 1)
        menu_status.value = "Подключение к другу..."
        page.update()
        try:
            ws = await websockets.connect(f"wss://{host}/ws/join/{code}", open_timeout=20)
            page.run_task(listen, ws)
        except Exception:
            menu_status.value = "Не удалось подключиться. Проверьте код!"
            ws = None
            page.update()

    open_menu()

ft.run(main, assets_dir="assets")

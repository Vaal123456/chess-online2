import os
import random
import chess
import flet as ft
from comments import COMMENTS, get_move_comment

try:
    import winsound
except ImportError:
    winsound = None

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SOUNDS_DIR = os.path.join(BASE_DIR, "assets", "sounds")

PIECE_FILES = {
    'P': 'pieces/wP.svg', 'N': 'pieces/wN.svg', 'B': 'pieces/wB.svg',
    'R': 'pieces/wR.svg', 'Q': 'pieces/wQ.svg', 'K': 'pieces/wK.svg',
    'p': 'pieces/bP.svg', 'n': 'pieces/bN.svg', 'b': 'pieces/bB.svg',
    'r': 'pieces/bR.svg', 'q': 'pieces/bQ.svg', 'k': 'pieces/bK.svg',
}

def play_sound(filename: str):
    """Воспроизводит короткий WAV-звук без задержки интерфейса."""
    if winsound:
        path = os.path.join(SOUNDS_DIR, filename)
        if os.path.exists(path):
            winsound.PlaySound(path, winsound.SND_FILENAME | winsound.SND_ASYNC)

class ChessGameView:
    def __init__(self, page: ft.Page, on_exit_menu):
        self.page = page
        self.on_exit_menu = on_exit_menu
        self.board = chess.Board()
        self.selected_square = None
        self.last_move = None
        self.cells = {}
        self.my_color = None
        self.send_callback = None
        self.cell_size = 48

        self.comment_text = ft.Text(random.choice(COMMENTS["start"]), size=13, color="#E8E6E3", italic=True)
        self.opponent_bubble = ft.Container(
            content=ft.Row([ft.Icon(ft.Icons.PERSON, color="#BACA44", size=22), ft.Column([ft.Text("Соперник", size=11, weight=ft.FontWeight.BOLD, color="#A09E9B"), self.comment_text], spacing=1, expand=True)], spacing=10),
            bgcolor="#33302C", padding=ft.Padding.symmetric(horizontal=12, vertical=8), border_radius=10, width=384, border=ft.Border.all(1, "#4A4640"),
        )
        self.status_text = ft.Text("Ход белых", size=17, weight=ft.FontWeight.BOLD, color="white")
        self.chat_list = ft.ListView(height=90, spacing=4, auto_scroll=True)
        self.chat_input = ft.TextField(hint_text="Написать сообщение...", height=38, text_size=13, content_padding=ft.Padding.symmetric(horizontal=10, vertical=0), bgcolor="#262421", color="white", border_color="#4A4640", expand=True)
        self.chat_input.on_submit = self._on_chat_submit

        self.chat_box = ft.Container(
            content=ft.Column([self.chat_list, ft.Row([self.chat_input, ft.IconButton(icon=ft.Icons.SEND, icon_color="#BACA44", icon_size=20, on_click=self._on_chat_submit)], spacing=4)], spacing=6),
            bgcolor="#33302C", padding=ft.Padding.all(8), border_radius=10, width=384, border=ft.Border.all(1, "#4A4640"),
        )

    def add_chat(self, sender: str, text: str, color: str = "white"):
        self.chat_list.controls.append(ft.Row([ft.Text(f"{sender}:", size=12, weight=ft.FontWeight.BOLD, color=color), ft.Text(text, size=12, color="#E8E6E3", expand=True)], spacing=6))

    def _on_chat_submit(self, e):
        msg = self.chat_input.value.strip()
        if not msg:
            return
        self.chat_input.value = ""
        if self.send_callback:
            self.page.run_task(self.send_callback, {"type": "chat", "text": msg})
        else:
            sender = "Белые" if self.board.turn == chess.WHITE else "Чёрные"
            self.add_chat(sender, msg, "#BACA44" if self.board.turn == chess.WHITE else "#64B5F6")
        self.page.update()

    def can_i_move(self) -> bool:
        if self.board.is_game_over():
            return False
        if self.my_color == "white":
            return self.board.turn == chess.WHITE
        if self.my_color == "black":
            return self.board.turn == chess.BLACK
        return True

    def try_move(self, from_sq: int, to_sq: int) -> bool:
        if from_sq == to_sq or not self.can_i_move():
            return False
        move = chess.Move(from_sq, to_sq)
        promo = chess.Move(from_sq, to_sq, promotion=chess.QUEEN)
        if promo in self.board.legal_moves:
            move = promo
        if move in self.board.legal_moves:
            was_cap = self.board.is_capture(move)
            cap = self.board.piece_at(move.to_square)
            self.board.push(move)

            if self.board.is_check():
                play_sound("check.wav")
            elif was_cap:
                play_sound("capture.wav")
            else:
                play_sound("move.wav")

            self.last_move = move
            self.selected_square = None
            phrase = get_move_comment(self.board, move, was_cap, cap)
            if self.send_callback:
                self.page.run_task(self.send_callback, {"type": "move", "move": move.uci(), "comment": phrase})
            else:
                self.comment_text.value = phrase
                self.comment_text.color = "#FF8A8A" if self.board.is_check() else "#E8E6E3"
            return True
        return False

    def _on_click(self, e):
        sq = e.control.data
        if self.selected_square is None:
            p = self.board.piece_at(sq)
            if p and p.color == self.board.turn and self.can_i_move():
                self.selected_square = sq
        elif not self.try_move(self.selected_square, sq):
            p = self.board.piece_at(sq)
            self.selected_square = sq if (p and p.color == self.board.turn and self.can_i_move()) else None
        self.update_ui()

    def _on_drag_start(self, e):
        sq = e.control.data
        p = self.board.piece_at(sq)
        if p and p.color == self.board.turn and self.can_i_move():
            self.selected_square = sq
            self.update_ui()

    def _on_drag_accept(self, e):
        from_sq = self.page.get_control(e.src_id).data
        self.try_move(from_sq, e.control.data)
        self.update_ui()

    def update_ui(self):
        if self.board.is_checkmate():
            self.status_text.value = f"Мат! {'Чёрные' if self.board.turn == chess.WHITE else 'Белые'} победили"
            self.status_text.color = "#FF6B6B"
        elif self.board.is_stalemate() or self.board.is_insufficient_material():
            self.status_text.value = "Ничья!"
            self.status_text.color = "#FFD166"
        else:
            turn = "белых" if self.board.turn == chess.WHITE else "чёрных"
            who = " (Ваш ход)" if (self.my_color and self.can_i_move()) else (" (Ход соперника)" if self.my_color else "")
            self.status_text.value = f"Ход {turn}{who}"
            self.status_text.color = "#FF6B6B" if self.board.is_check() else "white"

        legal = {m.to_square for m in self.board.legal_moves if m.from_square == self.selected_square}
        king_sq = self.board.king(self.board.turn) if self.board.is_check() else None
        cs = self.cell_size

        for sq, cell in self.cells.items():
            rank, file = chess.square_rank(sq), chess.square_file(sq)
            piece = self.board.piece_at(sq)
            is_light = (rank + file) % 2 != 0
            bg = "#F0D9B5" if is_light else "#B58863"
            if self.last_move and sq in (self.last_move.from_square, self.last_move.to_square):
                bg = "#CDD26A" if is_light else "#AAA23A"
            if sq == self.selected_square:
                bg = "#829769"
            if sq == king_sq:
                bg = "#E05252"

            cell.bgcolor = bg
            layers = []
            if piece:
                img = PIECE_FILES[piece.symbol()]
                pic = ft.Image(src=img, width=cs * 0.85, height=cs * 0.85)
                if piece.color == self.board.turn and self.can_i_move():
                    layers.append(ft.Draggable(group="piece", data=sq, content=pic, content_when_dragging=ft.Image(src=img, width=cs * 0.85, height=cs * 0.85, opacity=0.35), content_feedback=ft.Image(src=img, width=cs * 1.15, height=cs * 1.15), on_drag_start=self._on_drag_start))
                else:
                    layers.append(pic)
            if sq in legal:
                layers.append(ft.Container(width=cs * 0.9 if piece else cs * 0.3, height=cs * 0.9 if piece else cs * 0.3, border=ft.Border.all(3, "#4A6B32") if piece else None, bgcolor=None if piece else "#4A6B32", border_radius=cs * 0.45, opacity=0.6, ignore_interactions=True))
            cell.content = ft.Stack(controls=layers, alignment=ft.Alignment.CENTER) if layers else None
        self.page.update()

    def show(self, flip: bool = False, color=None, send_cb=None):
        self.my_color = color
        self.send_callback = send_cb
        self.board.reset()
        self.selected_square = None
        self.last_move = None
        self.cells.clear()
        self.chat_list.controls.clear()

        screen_w = self.page.width or 380
        board_w = min(screen_w - 16, 500)
        self.cell_size = board_w / 8

        self.opponent_bubble.width = board_w
        self.chat_box.width = board_w

        board_col = ft.Column(spacing=0)
        for rank in (range(8) if flip else range(7, -1, -1)):
            row = ft.Row(spacing=0)
            for file in (range(7, -1, -1) if flip else range(8)):
                sq = chess.square(file, rank)
                cell = ft.Container(width=self.cell_size, height=self.cell_size, alignment=ft.Alignment.CENTER, data=sq, on_click=self._on_click, animate=ft.Animation(120, ft.AnimationCurve.EASE_OUT))
                self.cells[sq] = cell
                row.controls.append(ft.DragTarget(group="piece", data=sq, content=cell, on_accept=self._on_drag_accept))
            board_col.controls.append(row)

        frame = ft.Container(content=board_col, width=board_w, border_radius=8, clip_behavior=ft.ClipBehavior.HARD_EDGE, shadow=ft.BoxShadow(blur_radius=15, color="#80000000"))
        bar = ft.Row([self.status_text, ft.Button(content="В меню", icon=ft.Icons.EXIT_TO_APP, on_click=self.on_exit_menu, bgcolor="#3C3934", color="white")], alignment=ft.MainAxisAlignment.SPACE_BETWEEN, width=board_w)
        self.page.controls.clear()
        if send_cb is not None:
            self.page.add(self.opponent_bubble, frame, bar, self.chat_box)
        else:
            self.page.add(self.opponent_bubble, frame, bar)
        self.update_ui()

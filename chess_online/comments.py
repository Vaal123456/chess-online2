import random
import chess

COMMENTS = {
    "start": [
        "Я тебя выебу",
        "Посмотрим насколько большая у тебя глотка",
    ],
    "check": [
        "Сосать",
        "Беги",
        "Тебя ебут",
    ],
    "capture_queen": [
        "АХАХХАХ ЛОШАРА",
        "ЕБЕНЬ",
    ],
    "capture": [
        "Доброе утро",
        "Убит",
        "Слепошара",
    ],
    "castle": [
        "Съёбываем",
        "Я в домике",
    ],
    "normal": [
        "Хуйня ход",
        "Тебе думать врач запретил?).",
        "Да ходи уже",
        "Ща ща ща.....",
    ],
    "mate": [
        "Говорил что выебу?)",
        "Опять отсосал)",
    ],
}

def get_move_comment(board: chess.Board, move: chess.Move, was_capture: bool, captured_piece) -> str:
    if board.is_checkmate():
        return random.choice(COMMENTS["mate"])
    if board.is_check():
        return random.choice(COMMENTS["check"])
    if was_capture:
        if captured_piece and captured_piece.piece_type == chess.QUEEN:
            return random.choice(COMMENTS["capture_queen"])
        return random.choice(COMMENTS["capture"])
    if board.is_castling(move):
        return random.choice(COMMENTS["castle"])
    return random.choice(COMMENTS["normal"])

"""Builds chess.json: mates from Stockfish games against itself.

    python tools/social/pools/build_chess.py GAMES   # about 5 games a second on 4 cores; needs `stockfish`

White is always the side that mates; games won by Black are mirrored.
"""
import json
import random
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import chess
import chess.engine

sys.path.insert(0, str(Path(__file__).parents[1]))
import rules  # noqa: E402


def motif(board, line):
    """Why it works, in terms the caption can state without being wrong."""
    first, end = line[0], board.copy()
    for move in line:
        end.push(move)
    last, king = line[-1], end.king(chess.BLACK)
    if len(line) > 1:
        gave_up = board.piece_type_at(first.from_square)
        if line[1].to_square == first.to_square and gave_up in (chess.QUEEN, chess.ROOK):
            return f"{chess.piece_name(gave_up)} sacrifice"
        if first.promotion:
            return "promotion"
    if last.promotion:
        return "promotion"
    if len(end.checkers()) > 1:
        return "double check"
    if last.to_square not in end.checkers():
        return "discovered check"
    piece = end.piece_type_at(last.to_square)
    ring = [sq for sq in chess.SquareSet(chess.BB_KING_ATTACKS[king])]
    if piece == chess.KNIGHT and all(end.color_at(sq) == chess.BLACK for sq in ring):
        return "smothered mate"
    if chess.square_rank(king) == 7 and chess.square_rank(last.to_square) == 7 and piece in (chess.ROOK, chess.QUEEN):
        return "back rank"
    return chess.piece_name(piece)


def even(board):
    """A mate is only interesting while Black still has something to play with."""
    worth = {1: 1, 2: 3, 3: 3, 4: 5, 5: 9, 6: 0}
    white, black = (sum(worth[p.piece_type] for p in board.piece_map().values() if p.color == c) for c in (True, False))
    return black >= 8 and white - black <= 5


def puzzle(board, n):
    if board.turn == chess.BLACK:
        board = board.mirror()
    board = chess.Board(f"{board.board_fen()} w - - 0 1")
    men = len(board.piece_map())
    if not board.is_valid() or board.is_check() or not 9 <= men <= 24:
        return None
    if not even(board):
        return None
    if n == 2 and rules.mates_in(board, 1):
        return None
    first = rules.mates_in(board, n)
    if len(first) != 1:
        return None
    line, end = [first[0]], board.copy()
    end.push(first[0])
    if n == 2:
        # One legal reply, so the printed line is the whole answer.
        replies = list(end.legal_moves)
        if len(replies) != 1:
            return None
        line.append(replies[0])
        end.push(replies[0])
        line.append(rules.mates_in(end, 1)[0])
    sans, walk = [], board.copy()
    for move in line:
        sans.append(walk.san(move))
        walk.push(move)
    return {"mate_in": n, "fen": board.fen(), "line": sans, "motif": motif(board, line)}


def play(seed):
    rng, board, found = random.Random(seed), chess.Board(), []
    for _ in range(rng.choice((4, 5, 6))):
        board.push(rng.choice(list(board.legal_moves)))
        if board.is_game_over():
            return []
    with chess.engine.SimpleEngine.popen_uci("/usr/games/stockfish") as engine:
        engine.configure({"Threads": 1, "Hash": 16})
        strength = {chess.WHITE: rng.randint(2, 12), chess.BLACK: rng.randint(2, 12)}
        while not board.is_game_over() and board.ply() < 140:
            engine.configure({"Skill Level": strength[board.turn]})
            board.push(engine.play(board, chess.engine.Limit(nodes=3000)).move)
    if board.is_checkmate():
        for n in (1, 2):
            before = board.copy()
            for _ in range(2 * n - 1):
                before.pop()
            found.append(puzzle(before, n))
    return [p for p in found if p]


if __name__ == "__main__":
    pool = {}
    with ProcessPoolExecutor() as workers:
        for found in workers.map(play, range(int(sys.argv[1])), chunksize=8):
            for p in found:
                rules.check_chess(p)
                pool.setdefault(p["fen"], p)
    out = Path(__file__).with_name("chess.json")
    out.write_text("[\n" + ",\n".join(json.dumps(p) for p in pool.values()) + "\n]\n")
    print(len(pool), "puzzles")

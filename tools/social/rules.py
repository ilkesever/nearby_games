"""Checks that every published position and answer is correct."""
import chess
from draughts import Board as Draughts

BG_START = {"white": {24: 2, 13: 5, 8: 3, 6: 5}, "black": {1: 2, 12: 5, 17: 3, 19: 5}}


# --- Chess ---------------------------------------------------------------

def mates_in(board, n):
    """First moves that force mate in at most n, whatever Black replies."""
    found = []
    for move in list(board.legal_moves):
        board.push(move)
        if board.is_checkmate():
            forced = True
        elif n == 1 or board.is_game_over():
            forced = False
        else:
            forced = True
            for reply in list(board.legal_moves):
                board.push(reply)
                forced = bool(mates_in(board, n - 1))
                board.pop()
                if not forced:
                    break
        board.pop()
        if forced:
            found.append(move)
    return found


def check_chess(puzzle):
    """The stated line must be legal, end in mate, and start with the only solution."""
    board = chess.Board(puzzle["fen"])
    if not board.is_valid():
        raise ValueError(f"illegal position: {puzzle['fen']}")
    line = [board.push_san(san) for san in puzzle["line"]]
    if not board.is_checkmate():
        raise ValueError("the line does not end in mate")
    start = chess.Board(puzzle["fen"])
    n = (len(line) + 1) // 2
    if mates_in(start, n) != [line[0]]:
        raise ValueError(f"mate in {n} is not unique")
    if n > 1 and mates_in(start, n - 1):
        raise ValueError("a faster mate exists")
    return board, line


# --- Checkers (international, 10x10) ---------------------------------------

def rowcol(sq):
    row, pos = divmod(sq - 1, 5)
    return row, 2 * pos + (row % 2 == 0)


def square(row, col):
    if 0 <= row < 10 and 0 <= col < 10 and (row + col) % 2:
        return row * 5 + col // 2 + 1
    return None


def captures(white, black, start):
    """Every complete capture by the white man on `start`: [(path, taken)]."""
    occupied = (set(white) | set(black)) - {start}

    def extend(path, taken):
        row, col = rowcol(path[-1])
        further = []
        for dr in (-1, 1):
            for dc in (-1, 1):
                over = square(row + dr, col + dc)
                land = square(row + 2 * dr, col + 2 * dc)
                if over in black and over not in taken and land and land not in occupied:
                    further += extend(path + [land], taken + [over])
        return further or ([(path, taken)] if taken else [])

    return extend([start], [])


def check_checkers(puzzle):
    """One legal move only, taking the stated number of men. Men only, White to move."""
    white, black = puzzle["white"], puzzle["black"]
    options = [c for sq in white for c in captures(white, black, sq)]
    most = max(len(taken) for _, taken in options)
    best = [c for c in options if len(c[1]) == most]
    if len(best) != 1 or most != puzzle["takes"]:
        raise ValueError(f"{len(best)} longest captures, taking {most}")
    path, taken = best[0]

    # Second opinion from an independent engine.
    fen = "W:W{}:B{}".format(",".join(map(str, white)), ",".join(map(str, black)))
    legal = list(Draughts(variant="standard", fen=fen).legal_moves())
    if len(legal) != 1:
        raise ValueError(f"the engine finds {len(legal)} legal moves")
    engine = legal[0].pdn_move
    if engine != f"{path[0]}x{path[-1]}":
        raise ValueError(f"the engine plays {engine}, not {path}")
    return path, taken


# --- Backgammon --------------------------------------------------------------

def bg_position(puzzle):
    """The position before the play. JSON turns the point numbers into strings."""
    position = puzzle.get("position", BG_START)
    return {side: {int(p): n for p, n in position[side].items()} for side in ("white", "black")}


def check_backgammon(puzzle):
    """The play must be legal. Whether it is the best one is judged when the pool
    is built (pools/build_backgammon.py), not here."""
    position = bg_position(puzzle)
    white, black = position["white"], position["black"]
    if sum(white.values()) != 15 or sum(black.values()) != 15 or set(white) & set(black):
        raise ValueError("impossible position")
    if sorted(a - b for a, b in puzzle["play"]) != sorted(puzzle["dice"]):
        raise ValueError("the play does not use exactly these dice")
    for a, b in puzzle["play"]:
        if not white.get(a) or black.get(b, 0):
            raise ValueError(f"illegal move {a}/{b}")
        white[a] -= 1
        white[b] = white.get(b, 0) + 1
    return {"white": {p: n for p, n in white.items() if n}, "black": black}

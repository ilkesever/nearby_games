"""Builds backgammon.json: opening rolls and replies, judged by GNU Backgammon.

    python tools/social/pools/build_backgammon.py   # needs `gnubg`

Keeps a roll only if the best play makes a point and is clearly better than the
second best, so every published answer is both explainable and not a close call.
"""
import json
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1]))
import rules  # noqa: E402

MARGIN = 0.04
ROLLS = [(a, b) for a in range(2, 7) for b in range(1, a)]


def ask(positions):
    """Best plays for [(white, black, dice)], White on roll: [[(play, equity)]]."""
    script = ["set evaluation chequerplay evaluation plies 2", "set automatic game off", "set automatic roll off"]
    for white, black, dice in positions:
        points = [white.get(p, 0) - black.get(p, 0) for p in range(1, 25)]
        script += ["new game", "set turn 1", "set board simple 0 " + " ".join(map(str, points)) + " 0",
                   f"set dice {dice[0]} {dice[1]}", "hint 2"]
    script += ["exit", "y"]
    text = subprocess.run(["/usr/games/gnubg", "-t", "-q", "-r"], input="\n".join(script), text=True,
                          capture_output=True, check=False).stdout
    answers = []
    for line in text.splitlines():
        m = re.match(r"\s+(\d)\. Cubeful \d-ply\s+(.+?)\s+Eq\.:\s+([+-][\d.]+)", line)
        if m:
            if m[1] == "1":
                answers.append([])
            answers[-1].append((m[2], float(m[3])))
    if len(answers) != len(positions):
        sys.exit(f"gnubg answered {len(answers)} of {len(positions)}")
    return answers


def steps(play, dice):
    """'8/5 6/5' as [[8, 5], [6, 5]], or None if it hits or moves one checker twice."""
    moves = [m.split("/") for m in play.split()]
    if "*" in play or "(" in play or any(len(m) != 2 or not (m[0] + m[1]).isdigit() for m in moves):
        return None
    moves = [[int(a), int(b)] for a, b in moves]
    return moves if sorted(a - b for a, b in moves) == sorted(dice) else None


def after(white, moves):
    white = dict(white)
    for a, b in moves:
        white[a] -= 1
        white[b] = white.get(b, 0) + 1
    return {p: n for p, n in white.items() if n}


def mirror(side):
    return {25 - p: n for p, n in side.items()}


def main():
    start_w, start_b = rules.BG_START["white"], rules.BG_START["black"]
    openings = ask([(start_w, start_b, roll) for roll in ROLLS])
    cases = [(start_w, start_b, roll, None) for roll in ROLLS]
    for roll, plays in zip(ROLLS, openings):
        moves = steps(plays[0][0], roll)
        if moves:  # Black played this; seen from White's side it is mirrored.
            cases += [(start_w, mirror(after(start_w, moves)), mine, roll) for mine in ROLLS]
    pool = []
    for (white, black, dice, opened), plays in zip(cases, ask([c[:3] for c in cases])):
        moves = steps(plays[0][0], dice)
        margin = plays[0][1] - plays[1][1]
        if not moves or margin < MARGIN:
            continue
        made = [p for p, n in after(white, moves).items() if n >= 2 and white.get(p, 0) < 2]
        if len(made) != 1:
            continue
        entry = {"position": {"white": white, "black": black}, "opened": opened, "dice": list(dice),
                 "play": moves, "makes": made[0], "margin": round(margin, 3)}
        rules.check_backgammon(entry)
        pool.append(entry)
    out = Path(__file__).with_name("backgammon.json")
    out.write_text("[\n" + ",\n".join(json.dumps(p) for p in pool) + "\n]\n")
    print(len(pool), "positions from", len(cases))


main()

"""Plans the next week of content, so that the account never runs dry.

    plan.py pending STATE_DIR                     content files not fully published yet
    plan.py new STATE_DIR DRAFT [--force]         writes a draft if few days are left
    plan.py captions DRAFT ANSWER WEEK_FILE       adds Claude's captions where they pass

Puzzles, headlines and answers come from verified pools and from code. Claude only
rewrites captions, never sees a solution, and a caption that breaks a rule below is
replaced by the built-in one. So a week is always complete, with or without Claude.
"""
import json
import random
import re
import sys
from pathlib import Path

HERE = Path(__file__).parent
DAYS_LEFT = 3
WORDS = {2: "Two", 3: "Three", 4: "Four", 5: "Five", 6: "Six", 7: "Seven"}

# In the order they are shown, one a week. See promo.py.
PROMOS = ["duel_chess", "one_phone_checkers", "flight_chess", "duel_backgammon", "duel_checkers", "one_phone_chess"]

TAGS = {
    "chess": "#chess #chesspuzzle #chesstactics #boardgames",
    "backgammon": "#backgammon #tavla #backgammonstrategy #boardgames",
    "checkers": "#checkers #draughts #dama #boardgames",
    "moment": "#chess #backgammon #checkers #boardgames",
}
ANSWER_TOMORROW = "Answer in tomorrow's story."
FALLBACK = {
    "chess": ["Look at every check before you look at anything else.\n\nWhat do you play?",
              "Set a timer for one minute. No engine, no hints.\n\nWhat's the move?",
              "The mate is already on the board. You just have to see it.\n\nWhere is it?",
              "One move is right and all the others let Black off the hook.\n\nWhich one is it?",
              "Send this to the friend who says they always see it straight away."],
    "backgammon": ["Early in the game, one good point is worth a lot of luck later.\n\nWhat's your move?",
                   "Say your move out loud before you read the comments.\n\nWhat do you play?",
                   "There's a tidy answer here and a few tempting ones.\n\nWhich checkers do you move?"],
    "checkers": ["This is 10×10 international draughts, so count before you jump.\n\nWhich man is it?",
                 "The obvious jump isn't always a legal one.\n\nWhich man moves?",
                 "Follow each jump to the very end before you choose.\n\nWhat do you see?"],
}
MATES = {
    "smothered mate": "Smothered. The king is boxed in by his own pieces.",
    "back rank": "The king is stuck on the back rank with no way out.",
    "double check": "Double check, so only the king could move, and he can't.",
    "discovered check": "The piece that moves isn't the one giving check.",
    "promotion": "The pawn reaches the last rank and ends the game.",
}
POINTS = {
    7: "It makes your bar point and starts a wall in front of Black.",
    5: "It makes your 5-point, a block Black has to deal with all game.",
    4: "It makes your 4-point, a strong start to your home board.",
    3: "It makes a point at home, harder for Black to get past.",
    2: "It makes a point at home, harder for Black to get past.",
}


def load(path):
    return json.loads(Path(path).read_text())


def weeks(state):
    """All content files: the hand-written ones and those planned on the social branch."""
    files = [*(HERE / "content").glob("week*.json"), *(Path(state) / "content").glob("week*.json")]
    return sorted(files, key=lambda f: f.stem)


def days_left(state):
    record = Path(state) / "published.json"
    published = load(record) if record.exists() else {}
    # A day's own story is the last thing it publishes.
    return {f: [d for d in load(f) if "published" not in published.get(f"{f.stem}/day{d['day']:02}_story.jpg", {})]
            for f in weeks(state)}


# --- Puzzles -------------------------------------------------------------------

def identity(entry):
    """What makes two days the same, whatever their captions."""
    if "fen" in entry:
        return entry["fen"]
    if "dice" in entry:
        return json.dumps([entry["dice"], entry.get("opened")])
    return entry["headline"]


def choose(pool, used, rng):
    """A random entry not used before; once all are used, the one used longest ago."""
    fresh = [e for e in pool if identity(e) not in used]
    if fresh:
        return dict(rng.choice(fresh))
    return dict(min(pool, key=lambda e: max(i for i, u in enumerate(used) if u == identity(e))))


def chess_day(entry):
    import chess
    board, n, line = chess.Board(entry["fen"]), entry["mate_in"], entry["line"]
    names = []
    for colour, label in ((True, "White"), (False, "Black")):
        men = [f"{chess.piece_name(t)} {', '.join(chess.square_name(s) for s in board.pieces(t, colour))}"
               for t in range(6, 0, -1) if board.pieces(t, colour)]
        names.append(f"{label}: {'; '.join(men)}.")
    if n == 1:
        answer = f"{line[0].rstrip('#')} mate."
        why = MATES.get(entry["motif"], f"The king has nowhere to go, and nothing can take the {entry['motif']}.")
    else:
        answer = f"{line[0]} {line[1]}, {line[2].rstrip('#')} mate."
        why = (f"White gives up the {entry['motif'].split()[0]}, and Black has to take it."
               if entry["motif"].endswith("sacrifice") else "Black has only one legal reply, and it runs into mate.")
    return {"kind": "chess", "game": "chess", "headline": f"Mate in {n}.", "sub": "White to move.",
            "fen": entry["fen"], "line": line, "answer": answer, "answer_sub": why,
            "alt": f"Chess puzzle. {' '.join(names)} White to move and mate in {n}."}


def backgammon_day(entry):
    roll, opened = "-".join(map(str, entry["dice"])), entry["opened"]
    before = f"Black opened with {opened[0]}-{opened[1]}. " if opened else ""
    return {"kind": "backgammon", "game": "backgammon",
            "headline": f"You roll {roll}." if opened else f"You open with {roll}.",
            "sub": f"{before}White to play. What's your move?",
            "position": entry["position"], "opened": opened, "dice": entry["dice"], "play": entry["play"],
            "answer": ", ".join(f"{a}/{b}" for a, b in entry["play"]) + ".", "answer_sub": POINTS[entry["makes"]],
            "alt": f"Backgammon board early in the game. {before}The dice show {roll}. White to play."}


def checkers_day(rng):
    """Random positions until one has several captures but a single legal one."""
    import rules
    while True:
        squares = rng.sample(range(6, 51), 16)
        black = [s for s in squares if s <= 40][:8]
        white = [s for s in squares if s not in black and s > 20][:7]
        if len(black) < 7 or len(white) < 6:
            continue
        options = [c for s in white for c in rules.captures(white, black, s)]
        most = max((len(taken) for _, taken in options), default=0)
        men = {path[0] for path, _ in options}
        if not 3 <= most <= 5 or not 3 <= len(men) <= 5:
            continue
        day = {"white": sorted(white), "black": sorted(black), "takes": most}
        try:
            rules.check_checkers(day)
        except ValueError:
            continue
        return {"kind": "checkers", "game": "checkers", "headline": "Which man jumps?",
                "sub": f"{WORDS[len(men)]} white men have a capture. Only one is legal.", **day,
                "answer": f"This one takes {WORDS[most].lower()}.",
                "answer_sub": "In international draughts you must play the longest capture.",
                "alt": f"International draughts puzzle on a 10 by 10 board. White men on {', '.join(map(str, sorted(white)))}. "
                       f"Black men on {', '.join(map(str, sorted(black)))}. White to move."}


def new_week(history, rng):
    used = [identity(d) for d in history]
    pool = {name: load(HERE / f"pools/{name}.json") for name in ("chess", "backgammon", "moments", "questions")}
    mates = {n: [p for p in pool["chess"] if p["mate_in"] == n] for n in (1, 2)}
    first, second = chess_day(choose(mates[1], used, rng)), None
    used.append(first["fen"])
    second = chess_day(choose(mates[1], used, rng))
    moment = {"kind": "moment", **choose(pool["moments"], used, rng)}
    question = {"kind": "pick", "game": "backgammon", **choose(pool["questions"], used, rng)}
    plain = lambda d: re.sub("<br>", " ", d["headline"])  # noqa: E731
    moment["alt"] = f"{plain(moment)} {moment['sub']}"
    question["alt"] = f"{plain(question)} {question['sub']} Options: {', '.join(o[0] for o in question['options'])}."
    # A puzzle is answered the day after, so the last day is never a puzzle.
    days = [first, backgammon_day(choose(pool["backgammon"], used, rng)), moment, checkers_day(rng),
            chess_day(choose(mates[2], used, rng)), second, question]
    said = {d["caption"].split("\n\n" + ANSWER_TOMORROW)[0] for d in history[-14:]}
    for number, day in enumerate(days, 1):
        day["day"] = number
        if "answer" in day:
            texts = [t for t in FALLBACK[day["game"]] if t not in said] or FALLBACK[day["game"]]
            day["caption"] = rng.choice(texts)
            said.add(day["caption"])
        finish(day, day["caption"])
    # The day after the moment has no puzzle to solve in its reel.
    shown = [d["promo"] for d in history if "promo" in d]
    days[3]["promo"] = next((p for p in PROMOS if p not in shown),
                            min(PROMOS, key=lambda p: len(shown) - shown[::-1].index(p) if p in shown else 0))
    return days


# --- Captions --------------------------------------------------------------------

def finish(day, body):
    ending = f"\n\n{ANSWER_TOMORROW}" if "answer" in day else ""
    day["caption"] = f"{body}{ending}\n\n{TAGS[day['game'] if 'answer' in day else 'moment']}"


BANNED = re.compile(
    r"[#@<>*_{}\[\]]|https?:|www\.|\.com|\b(free|download|price|cheap|discount|giveaway|prize|win a|guarantee\w*|"
    r"best app|number one|update|launch\w*|new feature|online|internet|bluetooth|wi-?fi|app store|google play|"
    r"rating|review|link in bio|ai|claude)\b", re.I)
# A puzzle caption may not hint at a move: no pieces, squares or numbers.
HINT = re.compile(r"\d|\b(king|queen|rook|bishop|knight|pawn|sacrific\w*|promot\w*|checks?|"
                  r"point|bar|[a-h][1-8])s?\b", re.I)


def acceptable(text, day, said):
    if not isinstance(text, str) or not 40 <= len(text.strip()) <= 320 or text.strip() in said:
        return False
    if BANNED.search(text) or not all(c.isascii() or c in "’‘“”–×é…" for c in text):
        return False
    return "answer" not in day or not HINT.search(text)


def brief(days):
    """What Claude is told. No solutions."""
    return [{"day": d["day"], "type": "puzzle" if "answer" in d else "post", "game": d["game"],
             "headline": d["headline"].replace("<br>", " "), "sub": d["sub"],
             **({} if "answer" in d else {"meaning": d["caption"].split("\n\n#")[0]})} for d in days]


def add_captions(days, answer):
    match = re.search(r"\{.*\}", answer, re.S)
    try:
        texts = json.loads(match[0]) if match else {}
    except ValueError:
        texts = {}
    said, kept = set(), 0
    for day in days:
        text = texts.get(str(day["day"]))
        if acceptable(text, day, said):
            said.add(text.strip())
            finish(day, text.strip())
            kept += 1
    print(f"{kept} of {len(days)} captions by Claude, the rest built in")
    return days


def write(path, data):
    Path(path).write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n")


def main(command, *args):
    force = "--force" in args
    args = [a for a in args if a != "--force"]
    if command == "pending":
        print("\n".join(str(f) for f, days in days_left(args[0]).items() if days))
    elif command == "new":
        left = days_left(args[0])
        count = sum(map(len, left.values()))
        if count > DAYS_LEFT and not force:
            return print(f"{count} days left, nothing to plan")
        name = f"week{int(max(f.stem for f in left)[4:]) + 1:02}"
        days = new_week([d for f in left for d in load(f)], random.SystemRandom())
        Path(args[1]).mkdir(parents=True, exist_ok=True)
        write(Path(args[1]) / f"{name}.json", days)
        write(Path(args[1]) / "brief.json", brief(days))
        print(f"planned {name}")
    elif command == "captions":
        answer = Path(args[1])
        write(args[2], add_captions(load(args[0]), answer.read_text() if answer.exists() else ""))
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main(*sys.argv[1:])

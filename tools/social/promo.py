"""Short videos that show what the apps do, drawn like everything else here.

    python promo.py OUT_DIR [NAME ...]

They are drawings, not screen recordings. Say only what the apps really do.
"""
import json
import os
import sys
from pathlib import Path

import chess

import reel
import rules

PHONE = 0.62  # seconds a move needs to reach the other phone


class Film:
    """Collects animations: at a time, an element goes from one value to another."""

    def __init__(self):
        self.steps, self.length = [], 0

    def add(self, at, target, seconds=reel.SLIDE, knock=False, **change):
        self.steps.append({"at": round(at, 3), "target": target, "for": seconds, "knock": knock, **change})

    def show(self, at, target, until=None):
        self.add(at, target, 0.25, opacity=[0, 1])
        if until:
            self.add(until, target, 0.25, opacity=[1, 0])


SCRIPT = """(() => {
const steps = %s, ease = x => x < 0 ? 0 : x > 1 ? 1 : x * x * (3 - 2 * x), ended = new Set();
window.frame = t => {
  steps.forEach((s, i) => {
    if (t < s.at || ended.has(i)) return;
    const el = document.getElementById(s.target), k = ease((t - s.at) / s.for);
    const mix = p => p[0] + (p[1] - p[0]) * k;
    if (s.move) {
      if (!s.base) { s.base = el.base || [0, 0]; el.parentNode.appendChild(el); }
      const d = [s.base[0] + s.move[0] * k, s.base[1] + s.move[1] * k];
      el.setAttribute('transform', `translate(${d[0]} ${d[1]})`);
      if (k >= 1) el.base = d;
    }
    if (s.opacity) el.style.opacity = mix(s.opacity);
    if (s.turn) el.style.transform = `rotate(${mix(s.turn)}deg)`;
    if (s.left) el.style.left = mix(s.left) + 'px';
    if (s.css) el.classList.toggle(s.css, true);
    if (s.text) el.textContent = s.text;
    if (s.remove && k >= 1) el.remove();
    if (k >= 1) ended.add(i);
  });
  return ended.size;
};
})();"""

CSS = """
<style>
.say{position:absolute;top:0;left:0;opacity:0}#say0{opacity:1}
.promo header{position:absolute;top:150px;left:0;width:1000px}
.ph{position:absolute;background:#fff7f3;border:13px solid #0d0807;border-radius:62px;color:#4e342e;text-align:center;box-shadow:0 26px 60px rgba(0,0,0,.45);overflow:hidden}
.ph em{position:absolute;top:20px;left:50%;width:104px;height:28px;margin-left:-52px;border-radius:20px;background:#0d0807}
.ph b{display:block;font-size:35px;height:46px;line-height:46px}
.dot{position:absolute;width:44px;height:44px;border-radius:50%;background:#4aa3ff;box-shadow:0 0 0 14px rgba(74,163,255,.35);opacity:0}
.roll{position:absolute;top:905px;width:460px;display:flex;gap:18px;justify-content:center;opacity:0;margin-top:300px}.roll.w{left:20px}.roll.b{left:506px}
.roll rect{stroke:#8d6e63;stroke-width:6}
.promo .settings{position:absolute;left:40px;top:560px;width:900px;margin:0}
.promo .settings li{height:200px}
#end{position:absolute;inset:0;opacity:0;background:var(--bg);padding:380px 60px 0;width:1080px;height:1920px}
#end div{display:flex;gap:30px;margin:70px 0 60px}#end img{width:270px;height:270px;border-radius:60px}
</style>"""


def words(film, *lines):
    """Headlines that replace each other: (time, big, small)."""
    out = []
    for n, (at, big, small) in enumerate(lines):
        out.append(f'<div class="say" id="say{n}"><header><h1 style="font-size:122px">{big}</h1><p>{small}</p></header></div>')
        until = lines[n + 1][0] if n + 1 < len(lines) else None
        if n:
            film.show(at, f"say{n}", until)
        elif until:
            film.add(until, "say0", 0.25, opacity=[1, 0])
    return "".join(out)


def ending(film, at, uri, assets):
    icons = "".join(f'<img src="{uri(assets / (n + ".jpg"), "image/jpeg")}">' for n in ("chess", "backgammon", "checkers"))
    film.show(at, "end")
    film.length = at + 3
    return (f'<div id="end"><h1 style="font-size:150px">Nearby<br>Games</h1><div>{icons}</div>'
            '<p style="font-size:56px">Free, with no ads.<br>On the App Store.</p>'
            '<p style="font-size:48px;margin-top:50px;color:var(--accent);font-weight:700">@nearbygames.app</p></div>')


def phone(name, board, box, label):
    left, top, width, height = box
    space = (height - 26 - (width - 26) - 46) / 2
    return (f'<div class="ph" id="{name}" style="left:{left}px;top:{top}px;width:{width}px;height:{height}px">'
            f'<em></em><div style="height:{space:.0f}px"></div>{board}<b id="{name}_turn" style="margin-top:22px">{label}</b></div>')


def named(board, prefix):
    return board.replace('id="p', f'id="{prefix}p').replace('id="marks"', f'id="{prefix}marks"')


def chess_moves(line):
    """[(piece id, moved square, captured id)], checked by python-chess."""
    board, where, out = chess.Board(), {s: f"p{s}" for s in chess.Board().piece_map()}, []
    for san in line:
        move = board.parse_san(san)
        if board.is_castling(move) or board.is_en_passant(move) or move.promotion:
            raise ValueError(f"{san}: not supported")
        piece, gone = where.pop(move.from_square), where.get(move.to_square)
        where[move.to_square] = piece
        out.append((piece, move, gone))
        board.push(move)
    return out, board


def play_chess(film, at, prefix, piece, move, gone, flipped):
    sign = -100 if flipped else 100
    dx = chess.square_file(move.to_square) - chess.square_file(move.from_square)
    dy = chess.square_rank(move.from_square) - chess.square_rank(move.to_square)
    film.add(at, prefix + piece, knock=True, move=[dx * sign, dy * sign])
    if gone:
        film.add(at + reel.SLIDE - 0.1, prefix + gone, 0.1, remove=True)


def chess_game(draw):
    """(boards by side, turns, last words). A turn is [(side, piece, move, captured)], for both phones."""
    moves, board = chess_moves(["e4", "e5", "Qh5", "Nc6", "Bc4", "Nf6", "Qxf7#"])
    if not board.is_checkmate():
        raise ValueError("duel: no mate")
    turns = []
    for piece, move, gone in moves:
        x = 100 * (chess.square_file(move.to_square) - chess.square_file(move.from_square))
        y = 100 * (chess.square_rank(move.from_square) - chess.square_rank(move.to_square))
        turns.append(([{"w": (piece, [x, y], gone), "b": (piece, [-x, -y], gone)}], None))
    start = chess.Board()
    return {"w": draw.chess_board(start), "b": draw.chess_board(start, flipped=True)}, turns, ("Checkmate.", "Rematch?")


def checkers_moves():
    """An opening with two exchanges, checked move by move. [(piece id, move, captured id)]"""
    sides = set(range(31, 51)), set(range(1, 21))
    ids, out = {s: f"p{s}" for s in range(1, 51)}, []
    for n, (a, b, over) in enumerate([(32, 28, None), (19, 23, None), (28, 19, 23), (14, 23, 19)]):
        mine, theirs = sides[n % 2], sides[1 - n % 2]
        (r0, c0), (r1, c1) = rules.rowcol(a), rules.rowcol(b)
        legal = (a in mine and b not in mine | theirs and abs(r1 - r0) == abs(c1 - c0) == (2 if over else 1)
                 and (over or (r1 < r0) == (n % 2 == 0)))
        if not legal or (over and (over not in theirs or rules.rowcol(over) != ((r0 + r1) / 2, (c0 + c1) / 2))):
            raise ValueError(f"{a}-{b} is not a legal move")
        out.append((ids[a], [(c1 - c0) * 100, (r1 - r0) * 100], ids[over] if over else None))
        mine.remove(a)
        mine.add(b)
        theirs.discard(over)
        ids[b] = ids[a]
    return out


def checkers_game(draw):
    # Unlike the other two apps, this one shows both players the same side up.
    turns = [([{"w": m, "b": m}], None) for m in checkers_moves()]
    board = draw.checkers_board(range(31, 51), range(1, 21))
    return {"w": board, "b": board}, turns, ("Your move.", "Bring a friend.")


def backgammon_game(draw):
    """Three opening rolls. The second player's app shows point 24 where the first has point 1."""
    position = rules.bg_position({})
    start = {side: dict(points) for side, points in position.items()}
    ids = {p: [f"{p}_{n}" for n in range(count)] for points in position.values() for p, count in points.items()}
    turns = []
    for n, (dice, play) in enumerate([([3, 1], [(8, 5), (6, 5)]), ([4, 2], [(17, 21), (19, 21)]), ([6, 1], [(13, 7), (8, 7)])]):
        turned = lambda points: {25 - p: c for p, c in points.items()}  # noqa: E731
        view = position if n % 2 == 0 else {"white": turned(position["black"]), "black": turned(position["white"])}
        rules.check_backgammon({"position": view, "dice": dice, "play": play if n % 2 == 0 else [(25 - a, 25 - b) for a, b in play]})
        mine, moves = position["white" if n % 2 == 0 else "black"], []
        for a, b in play:
            name = ids[a].pop()
            (x0, y0), (x1, y1) = draw.bg_centre(a, len(ids[a])), draw.bg_centre(b, len(ids.setdefault(b, [])))
            ids[b].append(name)
            mine[a] -= 1
            mine[b] = mine.get(b, 0) + 1
            point, place = name.split("_")
            moves.append({"w": (f"p{name}", [x1 - x0, y1 - y0], None),
                          "b": (f"p{25 - int(point)}_{place}", [x1 - x0, y0 - y1], None)})
        for side in position:
            position[side] = {p: c for p, c in position[side].items() if c}
        turns.append((moves, dice))
    mirrored = {side: {25 - p: c for p, c in points.items()} for side, points in start.items()}
    return {"w": draw.backgammon_board(start), "b": draw.backgammon_board(mirrored)}, turns, ("One more<br>game?", "There's always one more.")


GAMES = {"chess": chess_game, "checkers": checkers_game, "backgammon": backgammon_game}


def duel(draw, game):
    """Every move made on one phone appears on the other."""
    film = Film()
    boards, turns, last_words = GAMES[game](draw)
    t, pause, dice = 1.6, 1.65 if game == "chess" else 1.9, ""
    for n, (moves, roll) in enumerate(turns):
        here, there = ("w", "b") if n % 2 == 0 else ("b", "w")
        if roll:
            for side in "wb":
                dice += (f'<div id="{side}dice{n}" class="roll {side}">' + "".join(draw.die(d, 84) for d in roll) + "</div>")
                film.show(t - 0.45 if n else 0.5, f"{side}dice{n}", t + pause * len(moves) - 0.75 if n + 1 < len(turns) else None)
        for m, move in enumerate(moves):
            for side, at in ((here, t), (there, t + PHONE)):
                piece, way, gone = move[side]
                film.add(at, side + piece, knock=True, move=way)
                if gone:
                    film.add(at + reel.SLIDE - 0.1, side + gone, 0.1, remove=True)
            film.add(t + 0.25, "dot", 0.1, opacity=[0, 1])
            film.add(t + 0.3, "dot", 0.45, left=[230, 706] if here == "w" else [706, 230])
            film.add(t + PHONE + 0.1, "dot", 0.1, opacity=[1, 0])
            if m == len(moves) - 1:
                for side in "wb":
                    mate = game == "chess" and n == len(turns) - 1
                    turn = "Checkmate" if mate else "Your turn" if side == there else "Their turn"
                    film.add(t + PHONE + 0.3, f"{side}_turn", 0.05, text=turn)
            t += pause
    body = words(film, (0, "Two phones.<br>No internet.", "Every move goes over Bluetooth."), (t - 1.0, *last_words))
    end = ending(film, t + 1.1, draw.uri, draw.ASSETS)
    for side, left, label in (("w", 20, "Your turn"), ("b", 506, "Their turn")):
        body += phone(side, named(boards[side], side), (left, 560, 460, 860), label)
    return game, film, body + dice + '<i class="dot" id="dot" style="left:230px;top:1395px"></i>' + end


def flight(draw, game):
    """Airplane mode on, and the game goes on."""
    film = Film()
    film.add(1.3, "s0", 0.05, css="on", knock=True)
    film.add(2.2, "s1", 0.05, css="off", knock=True)
    film.add(3.1, "s2", 0.05, css="on", knock=True)
    film.add(4.3, "set", 0.3, opacity=[1, 0])
    film.show(4.4, "scene")
    moves, _ = chess_moves(["d4", "d5", "c4", "e6", "Nc3", "Nf6", "Bg5"])
    t = 5.0
    for n, (piece, move, gone) in enumerate(moves):
        play_chess(film, t, "w", piece, move, gone, False)
        film.add(t + 0.3, "w_turn", 0.05, text="Their turn" if n % 2 == 0 else "Your turn")
        t += 0.95
    body = words(film, (0, "Boarding.", "Time to go offline."), (4.4, "Still<br>playing.", "Only Bluetooth is on."))
    rows = "".join(f'<li><span>{name}</span><i id="s{n}" class="{state}"></i></li>'
                   for n, (name, state) in enumerate((("Airplane Mode", ""), ("Wi-Fi", "was"), ("Bluetooth", ""))))
    body += f'<ul class="settings" id="set">{rows}</ul>'
    body += '<style>.settings i.was:not(.off){background:#2e8b57}.settings i.was:not(.off):after{left:85px}</style>'
    body += ('<div id="scene" style="opacity:0">'
             + phone("w", named(draw.chess_board(chess.Board()), "w"), (220, 570, 520, 880), "Your turn") + "</div>")
    return "chess", film, body + ending(film, t + 0.9, draw.uri, draw.ASSETS)


def one_phone(draw, game):
    """Pass and play: the phone is turned around after every move."""
    film = Film()
    boards, turns, _ = GAMES[game](draw)
    t, angle = 1.5, 0
    for [move], _ in turns[:4]:
        piece, way, gone = move["w"]
        film.add(t, "c" + piece, knock=True, move=way)
        if gone:
            film.add(t + reel.SLIDE - 0.1, "c" + gone, 0.1, remove=True)
        film.add(t + 0.75, "c", 0.6, turn=[angle, angle + 180])
        angle += 180
        t += 1.85
    body = words(film, (0, "One phone<br>is enough.", "Play. Turn it around. Play."))
    body += phone("c", named(boards["w"], "c"), (270, 625, 540, 770), "")
    return game, film, body + ending(film, t + 0.2, draw.uri, draw.ASSETS)


# name: (scene, game, caption). plan.py shows them in this order, one a week.
PROMOS = {
    "duel_chess": (duel, "chess", "Your move travels over Bluetooth to the phone across the table. No Wi-Fi, no signal, no accounts."),
    "one_phone_checkers": (one_phone, "checkers", "Only one phone between you? Pass and play. Make your move, turn it around, try not to look worried."),
    "flight_chess": (flight, "chess", "Airplane mode is on and the game goes on. Who gets the window seat, winner or loser?"),
    "duel_backgammon": (duel, "backgammon", "Two phones, one board, and the dice never end up under the sofa. It all runs over Bluetooth."),
    "duel_checkers": (duel, "checkers", "Two phones and Bluetooth. That's the whole list. Who would you play first?"),
    "one_phone_chess": (one_phone, "chess", "One phone, two players, no excuses. Pass and play works anywhere you can sit down."),
}


def film(page, name, target):
    import render as draw
    scene, game, _ = PROMOS[name]
    game, movie, body = scene(draw, game)
    movie.steps.sort(key=lambda s: s["at"])
    page.set_viewport_size({"width": 1080, "height": 1920})
    html = draw.page_html({"game": game, "kind": "promo"}, True, body=CSS + body + f"<script>{SCRIPT % json.dumps(movie.steps)}</script>")
    page.set_content(html.replace('class="story"', 'class="promo"'))
    page.evaluate("document.fonts.ready")
    reel.record(page, movie.steps, round(movie.length, 2), target, ticks=False)


def main(out, *names):
    from playwright.sync_api import sync_playwright
    Path(out).mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=os.environ.get("CHROMIUM_PATH"))
        for name in names or PROMOS:
            film(browser.new_page(), name, Path(out) / f"{name}.mp4")
        browser.close()


if __name__ == "__main__":
    main(*sys.argv[1:])

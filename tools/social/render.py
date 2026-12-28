"""Draws the posts and stories for one content file.

    python tools/social/render.py tools/social/content/week01.json OUT_DIR [--no-reels]

Writes JPEGs (the only image format Instagram's API takes), a reel per puzzle, posts.json with the
captions and alt texts, and preview.html to review everything on one page.
Any wrong puzzle or answer stops the run before anything is drawn.
"""
import base64
import html
import json
import os
import re
import sys
from pathlib import Path

import chess
from playwright.sync_api import sync_playwright

import plan
import promo
import reel
import rules

HERE = Path(__file__).parent
PIECES = HERE.parents[1] / "apps/chess/assets/pieces"
ASSETS = HERE.parents[1] / "docs/assets"
POST, STORY = (1080, 1350), (1080, 1920)

# Board colours are the apps' own.
THEMES = {
    "chess": ("#2b1a17", "#fdf3e4", "#f0b429"),
    "backgammon": ("#bf360c", "#fff4e6", "#ffd9a0"),
    "checkers": ("#efae2e", "#33190a", "#33190a"),
}


def uri(path, mime):
    return f"data:{mime};base64," + base64.b64encode(Path(path).read_bytes()).decode()


def circle(x, y, r, fill, extra=""):
    return f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r:.1f}" fill="{fill}" {extra}/>'


def rect(x, y, w, h, fill):
    return f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" fill="{fill}"/>'


def arrow(points, width, color="#ffd21f"):
    """A polyline with an arrowhead, stopping just short of the last centre."""
    (x0, y0), (x1, y1) = points[-2:]
    length = ((x1 - x0) ** 2 + (y1 - y0) ** 2) ** 0.5
    ux, uy = (x1 - x0) / length, (y1 - y0) / length
    head = width * 2.4
    base = (x1 - ux * head, y1 - uy * head)
    line = " ".join(f"{x:.1f},{y:.1f}" for x, y in [*points[:-1], base])
    tip = " ".join(f"{x:.1f},{y:.1f}" for x, y in [
        (x1, y1), (base[0] - uy * head * .62, base[1] + ux * head * .62),
        (base[0] + uy * head * .62, base[1] - ux * head * .62)])
    return (f'<g opacity=".93"><polyline points="{line}" fill="none" stroke="{color}" stroke-width="{width}"'
            f' stroke-linejoin="round"/><polygon points="{tip}" fill="{color}"/></g>')


def svg(width, height, body, css=""):
    return f'<svg viewBox="0 0 {width} {height}" style="{css}">{body}</svg>'


# --- Boards ------------------------------------------------------------------

def chess_board(board, moves=(), flipped=False):
    def xy(sq):
        col, row = chess.square_file(sq), 7 - chess.square_rank(sq)
        return (7 - col, 7 - row) if flipped else (col, row)

    marked = {sq for m in moves for sq in (m.from_square, m.to_square)}
    out = []
    for sq in chess.SQUARES:
        x, y = xy(sq)
        light = (x + y) % 2 == 0
        fill = "#f0d9b5" if light else "#b58863"
        if sq in marked:
            fill = "#f7df72" if light else "#dcb93c"
        out.append(rect(x * 100, y * 100, 100, 100, fill))
        ink = "#94673f" if light else "#f7e6c8"
        if x == 0:
            out.append(f'<text x="5" y="{y * 100 + 21}" font-size="19" font-weight="700" fill="{ink}">{chess.square_rank(sq) + 1}</text>')
        if y == 7:
            out.append(f'<text x="{x * 100 + 95}" y="793" text-anchor="end" font-size="19" font-weight="700" fill="{ink}">{"abcdefgh"[chess.square_file(sq)]}</text>')
    out.append('<g id="marks"></g>')
    for sq, piece in board.piece_map().items():
        x, y = xy(sq)
        name = ("w" if piece.color else "b") + piece.symbol().upper()
        out.append(f'<g id="p{sq}"><image x="{x * 100 + 6}" y="{y * 100 + 6}" width="88" height="88" href="{uri(PIECES / (name + ".svg"), "image/svg+xml")}"/></g>')
    for m in moves:
        ends = [xy(m.from_square), xy(m.to_square)]
        out.append(arrow([(x * 100 + 50, y * 100 + 50) for x, y in ends], 13))
    return svg(800, 800, "".join(out))


def man(x, y, r, white):
    fill, ring = ("#f7f5f2", "#cfc6bd") if white else ("#1c1a19", "#4a4543")
    return (circle(x + r * .06, y + r * .1, r, "rgba(0,0,0,.35)") + circle(x, y, r, fill, f'stroke="#6d5a50" stroke-width="{r * .05:.1f}"')
            + circle(x, y, r * .78, "none", f'stroke="{ring}" stroke-width="{r * .07:.1f}"'))


def checkers_board(white, black, path=(), taken=()):
    def centre(sq):
        row, col = rules.rowcol(sq)
        return col * 100 + 50, row * 100 + 50

    out = [rect(c * 100, r * 100, 100, 100, "#8b4513" if (r + c) % 2 else "#f0d9b5") for r in range(10) for c in range(10)]
    for sq in path:
        x, y = centre(sq)
        out.append(rect(x - 50, y - 50, 100, 100, "#b8720f"))
    out.append('<g id="marks"></g>')
    for sq in black:
        out.append(f'<g id="p{sq}" opacity="{.5 if sq in taken else 1}">{man(*centre(sq), 39, False)}</g>')
    out += [f'<g id="p{sq}">{man(*centre(sq), 39, True)}</g>' for sq in white]
    if path:
        out.append(arrow([centre(sq) for sq in path], 13))
    return svg(1000, 1000, "".join(out))


def bg_centre(point, n=0):
    """Centre of the nth checker on a point of the 1076 x 800 board."""
    i = 12 - point if point <= 12 else point - 13
    y = 43 + n * 67
    return 14 + i * 83 + (52 if i > 5 else 0) + 41.5, (800 - y if point <= 12 else y)


def backgammon_board(position, play=()):
    edge, bar, step, r, centre = 14, 52, 83, 39, bg_centre
    width, height = 2 * edge + bar + 12 * step, 800

    out = [rect(0, 0, width, height, "#5d4037"), rect(edge, 0, 6 * step, height, "#3e2723"),
           rect(edge + 6 * step + bar, 0, 6 * step, height, "#3e2723")]
    for point in range(1, 25):
        x, _ = centre(point)
        base, tip = (height, height - 275) if point <= 12 else (0, 275)
        dark = point % 2 == (1 if point <= 12 else 0)
        # Neighbours alternate all the way round, as on the app's board.
        fill = "#d7ccc8" if (dark if point > 12 else not dark) else "#e2571f"
        out.append(f'<polygon points="{x - step / 2},{base} {x + step / 2},{base} {x},{tip}" fill="{fill}"/>')
    for white in (True, False):
        for point, count in position["white" if white else "black"].items():
            out += [f'<g id="p{point}_{n}">{man(*centre(point, n), r, white)}</g>' for n in range(count)]
    landed = {}
    for a, b in play:
        n = landed.get(b, 0)
        landed[b] = n + 1
        # From where the checker stood to where it now stands.
        out.append(arrow([centre(a, position["white"].get(a, 0)), centre(b, n)], 13))
    return svg(width, height, "".join(out))


def die(value, size=150):
    spots = {1: [(50, 50)], 2: [(26, 26), (74, 74)], 3: [(26, 26), (50, 50), (74, 74)],
             4: [(26, 26), (74, 26), (26, 74), (74, 74)], 5: [(26, 26), (74, 26), (26, 74), (74, 74), (50, 50)],
             6: [(26, y) for y in (24, 50, 76)] + [(74, y) for y in (24, 50, 76)]}[value]
    body = '<rect width="100" height="100" rx="17" fill="#fffaf2"/>' + "".join(circle(x, y, 9.5, "#33190a") for x, y in spots)
    return svg(100, 100, body, f"width:{size}px;height:{size}px")


# --- Layouts -------------------------------------------------------------------

def text(day, answer=False):
    title, sub = (day["answer"], day["answer_sub"]) if answer else (day["headline"], day["sub"])
    longest = max(len(line) for line in title.split("<br>"))
    size = 128 if longest <= 11 else 100 if longest <= 18 else 84 if longest <= 21 else 70
    return f'<header><h1 style="font-size:{size}px">{title}</h1><p>{sub}</p></header>'


def puzzle(day, story, answer):
    """The board bleeds off both sides, so it is as big as the feed allows."""
    kind, dice = day["kind"], ""
    if kind == "chess":
        board, moves = chess.Board(day["fen"]), []
        if answer:
            # The first move is the solution; the rest is in the text.
            moves = [board.parse_san(day["line"][0])]
        art = chess_board(board, moves)
    elif kind == "checkers":
        path, taken = rules.check_checkers(day) if answer else ((), ())
        art = checkers_board(day["white"], day["black"], path, taken)
    else:
        position = rules.check_backgammon(day) if answer else rules.bg_position(day)
        art = backgammon_board(position, day["play"] if answer else ())
        dice = '<div class="dice">' + "".join(die(d) for d in day["dice"]) + "</div>"
    foot = "" if not story else "<footer>Nearby Games</footer>" if answer else "<footer>Answer tomorrow</footer>"
    return text(day, answer) + dice + f'<div class="board">{art}</div>' + foot


def launch(day):
    board = chess.Board()
    for san in ("e4", "e5", "Nf3", "Nc6", "Bc4"):
        board.push_san(san)
    phones = "".join(f'<div class="phone {side}"><i></i>{chess_board(board, flipped=side == "black")}<b>{label}</b></div>'
                     for side, label in (("black", "Your turn"), ("white", "Black's turn")))
    return text(day) + f'<div class="phones">{phones}</div>'


def flight(day):
    rows = "".join(f'<li><span>{name}</span><i class="{"on" if on else ""}"></i></li>'
                   for name, on in (("Airplane Mode", True), ("Wi-Fi", False), ("Bluetooth", True)))
    return text(day) + f'<ul class="settings">{rows}</ul>'


def drawing(name):
    """'piece:wN', 'die:6' or 'man:white'."""
    kind, which = name.split(":")
    if kind == "piece":
        return f'<img src="{uri(PIECES / (which + ".svg"), "image/svg+xml")}">'
    if kind == "die":
        return die(int(which)).replace("<svg", '<svg class="die"')
    return svg(330, 330, man(165, 165, 150, which == "white"))


def pick(day):
    """One coloured band per option."""
    colours = [("#b58863", "#2b1a17"), ("#3e2723", "#fff4e6"), ("#f0d9b5", "#33190a")]
    bands = "".join(f'<div style="background:{bg};color:{ink}"><b>{label}</b>{drawing(art)}</div>'
                    for (label, art), (bg, ink) in zip(day["options"], colours))
    return text(day) + f'<div class="picks">{bands}</div>'


def moment(day):
    """A short thought over one or two very large pieces."""
    return text(day) + f'<div class="scene n{len(day["art"])}">{"".join(drawing(a) for a in day["art"])}</div>'


CSS = """
@font-face{font-family:B;src:url(%s);font-weight:200 800}
*{margin:0;padding:0;box-sizing:border-box}
body{font-family:B;width:1080px;overflow:hidden;background:var(--bg);color:var(--ink);display:flex;flex-direction:column}
svg{display:block;width:100%%}
header{padding:52px 56px 0}
h1{font-weight:800;line-height:.95;letter-spacing:-.025em;font-variant-ligatures:none}
p{font-size:42px;font-weight:500;line-height:1.2;margin-top:18px;text-wrap:balance}
.board{margin-top:auto}
.dice{display:flex;gap:34px;padding:0 56px;margin:auto 0}
.dice svg:first-child{transform:rotate(-7deg)}.dice svg:last-child{transform:rotate(9deg)}
footer{font-size:42px;font-weight:700;color:var(--accent);padding:36px 56px 0}
.story header{padding-top:262px}
.story .board{margin-top:44px}
.story .dice{margin:54px 0 10px}
.phones{position:relative;flex:1;overflow:hidden}
.phone{position:absolute;width:560px;background:#fff7f3;border:15px solid #0d0807;border-radius:74px;padding:118px 0 0;height:1010px;color:#4e342e;text-align:center;box-shadow:0 26px 60px rgba(0,0,0,.45)}
.phone i{position:absolute;top:26px;left:50%%;width:120px;height:32px;margin-left:-60px;border-radius:20px;background:#0d0807}
.phone b{display:block;font-size:38px;padding-top:34px}
.phone.white{left:16px;top:120px;transform:rotate(-7deg)}
.phone.black{right:16px;top:40px;transform:rotate(8deg)}
.settings{list-style:none;margin:auto 56px;background:#fdf3e4;color:#2b1a17;border-radius:52px;padding:14px 54px}
.settings li{display:flex;justify-content:space-between;align-items:center;height:224px;font-size:80px;font-weight:700;letter-spacing:-.02em}
.settings li+li{border-top:3px solid #dcc9ae}
.settings i{width:186px;height:110px;border-radius:60px;background:#c3b39c;position:relative}
.settings i:after{content:"";position:absolute;width:92px;height:92px;border-radius:50%%;background:#fff;top:9px;left:9px}
.settings i.on{background:#2e8b57}.settings i.on:after{left:85px}
.picks{flex:1;margin-top:48px;display:flex;flex-direction:column}
.picks>div{flex:1;display:flex;align-items:center;justify-content:space-between;padding:0 56px;font-size:116px;letter-spacing:-.035em;overflow:hidden}
.picks b{font-weight:800}.picks img,.picks>div>svg{width:260px;height:260px}
.picks .die{width:190px!important;height:190px!important;margin-right:35px;transform:rotate(10deg)}
.scene{flex:1;position:relative;overflow:hidden}
.scene>*{position:absolute!important;width:900px!important;height:900px!important;left:90px;top:60px}
.scene .die{width:640px!important;height:640px!important;left:220px;top:130px;transform:rotate(-8deg)}
.n2>*{width:660px!important;height:660px!important}
.n2>:first-child{left:-40px;top:60px;transform:rotate(-6deg)}.n2>:last-child{left:470px;top:250px;transform:rotate(7deg)}
.n2 .die{width:430px!important;height:430px!important}
.n2 .die:first-child{left:80px;top:120px}.n2 .die:last-child{left:560px;top:320px}
.story .scene{margin-top:60px}
.reel .answer,.reel.solved header:not(.answer header),.reel.solved span.ask{display:none}
.reel.solved .answer{display:block}.reel.solved span.answer{display:inline}
.reel header{position:absolute;top:150px;left:0;width:940px}
.reel .dice{position:absolute;top:500px;margin:0}
.reel .board{position:absolute;top:500px;left:40px;width:900px;margin:0}
.reel .dice+.board{top:690px}
.reel .track{position:absolute;top:1426px;left:40px;width:900px;height:22px;border-radius:11px;background:rgba(0,0,0,.28);overflow:hidden}
.reel #bar{display:block;height:100%%;border-radius:11px;background:var(--ink);transform-origin:left}
.reel footer{position:absolute;top:1442px;left:0;padding-left:40px}
.story .picks{margin-bottom:340px}
.story .settings{margin:110px 56px}
.story .phones .phone{margin-top:60px}
"""


def reel_page(day):
    """Returns (body, steps, length). The board leaves room for Instagram's buttons."""
    if day["kind"] == "chess":
        steps, squares = reel.chess_steps(day), "move"
    elif day["kind"] == "checkers":
        steps, squares = reel.checkers_steps(day), "path"
    else:
        steps, squares = reel.backgammon_steps(day, bg_centre), None
    steps, length = reel.timeline(steps)
    art = {s["becomes"]: uri(PIECES / (s["becomes"] + ".svg"), "image/svg+xml") for s in steps if "becomes" in s}
    body = (f'<div class="ask">{puzzle(day, False, False)}</div>'
            f'<div class="answer">{text(day, True)}</div><div class="track"><i id="bar"></i></div>'
            '<footer><span class="ask">Pause if you need longer</span><span class="answer">@nearbygames.app</span></footer>'
            f'<script>{reel.script(steps, squares, art)}</script>')
    return body, steps, length


def page_html(day, story, answer=False, body=None):
    size = STORY if story else POST
    bg, ink, accent = THEMES[day["game"]]
    layouts = {"launch": launch, "flight": flight, "pick": pick, "moment": moment}
    if body:
        pass
    elif day["kind"] in layouts:
        body = layouts[day["kind"]](day)
    else:
        body = puzzle(day, story, answer)
    shape = "reel" if "id=\"bar\"" in body else "story" if story else ""
    css = CSS % uri(HERE / "fonts/bricolage-grotesque-latin-wght-normal.woff2", "font/woff2")
    return (f'<!doctype html><meta charset="utf-8"><style>{css}</style><body class="{shape}" '
            f'style="--bg:{bg};--ink:{ink};--accent:{accent};height:{size[1]}px">{body}')


def preview(items, out):
    def shown(s):
        if s["file"].endswith(".mp4"):
            return f'<video src="{uri(out / s["file"], "video/mp4")}" controls playsinline preload="metadata"></video>'
        return f'<img src="{uri(out / s["file"], "image/jpeg")}" alt="{html.escape(s["alt"])}">'

    cards = []
    for item in items:
        shots = "".join(f'<figure>{shown(s)}<figcaption>{s["label"]}</figcaption></figure>'
                        for s in item["images"])
        caption = html.escape(item["caption"]).replace("\n", "<br>")
        cards.append(f'<section><h2>{item["day"]}. gün</h2><div class="shots">{shots}</div><p>{caption}</p></section>')
    return ('<!doctype html><html lang="tr"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            '<title>Nearby Games: paylaşım önizlemesi</title><style>:root{color-scheme:light}body{font:16px/1.5 system-ui,sans-serif;'
            'margin:0 auto;max-width:1000px;padding:24px 16px;background:#faf6f1;color:#2b1a17}section{padding:28px 0;border-top:1px solid #dccfc0}'
            'h1,h2{line-height:1.2;margin:0 0 14px}.shots{display:flex;gap:14px;overflow-x:auto;align-items:flex-end}figure{margin:0;flex:0 0 auto}'
            'img,video{display:block;height:min(420px,95vw);border-radius:8px}figcaption{font-size:14px;margin-top:6px;color:#6b554c}p{max-width:60ch}</style>'
            '<h1>7 günlük paylaşım önizlemesi</h1>' + "".join(cards))


def main(source, out, reels=True):
    days = json.loads(Path(source).read_text())
    check = {"chess": rules.check_chess, "checkers": rules.check_checkers, "backgammon": rules.check_backgammon}
    for day in days:
        if day["kind"] in check:
            check[day["kind"]](day)
        if len(re.findall(r"#\w+", day["caption"])) > 5:
            raise ValueError(f"day {day['day']}: more than 5 hashtags")

    for before, day in zip(days, days[1:]):
        if "promo" in day and "answer" in before:
            raise ValueError(f"day {day['day']}: already has the reel of the day before")

    if "answer" in days[-1]:
        raise ValueError("the last day cannot be a puzzle: its answer would never be shown")

    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    items = []
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=os.environ.get("CHROMIUM_PATH"))
        page = browser.new_page()

        def shoot(name, label, day, story, answer=False):
            width, height = STORY if story else POST
            page.set_viewport_size({"width": width, "height": height})
            page.set_content(page_html(day, story, answer))
            page.evaluate("document.fonts.ready")
            if page.evaluate("document.body.scrollHeight > innerHeight || document.body.scrollWidth > innerWidth"):
                raise ValueError(f"{name}: content does not fit")
            page.screenshot(path=out / f"{name}.jpg", type="jpeg", quality=93)
            alt = f"Answer: {day['answer']} {day['answer_sub']}" if answer else day["alt"]
            return {"file": f"{name}.jpg", "label": label, "alt": alt}

        def film(name, day):
            body, steps, length = reel_page(day)
            page.set_viewport_size({"width": STORY[0], "height": STORY[1]})
            page.set_content(page_html(day, True, body=body))
            page.evaluate("document.fonts.ready")
            reel.record(page, steps, length, out / f"{name}.mp4")
            tags = day["caption"].rsplit("\n\n", 1)[1]
            return {"file": f"{name}.mp4", "label": "Reel: dünkü bulmaca", "alt": day["alt"],
                    "caption": f"{day['headline']} {reel.CAPTIONS[day['kind']]}\n\nFollow @nearbygames.app for the next one.\n\n{tags}"}

        previous = None
        for day in days:
            n = f"day{day['day']:02}"
            images = [shoot(f"{n}_post", "Post", day, False)]
            if previous and "answer" in previous:
                images.append(shoot(f"{n}_story_answer", "Story: dünkü cevap", previous, True, True))
                if reels:
                    images.append(film(f"{n}_reel", previous))
            if "promo" in day and reels:
                promo.film(page, day["promo"], out / f"{n}_reel.mp4")
                _, game, words = promo.PROMOS[day["promo"]]
                images.append({"file": f"{n}_reel.mp4", "label": "Reel: tanıtım", "alt": words,
                               "caption": f"{words}\n\nFree on the App Store, link in bio.\n\n{plan.TAGS['moment']}"})
            images.append(shoot(f"{n}_story", "Story", day, True))
            items.append({"day": day["day"], "caption": day["caption"], "images": images})
            previous = day
        browser.close()
    (out / "posts.json").write_text(json.dumps(items, indent=2, ensure_ascii=False))
    (out / "preview.html").write_text(preview(items, out))
    print(f"{sum(len(i['images']) for i in items)} files in {out}")


if __name__ == "__main__":
    main(*[a for a in sys.argv[1:] if a != "--no-reels"], reels="--no-reels" not in sys.argv)

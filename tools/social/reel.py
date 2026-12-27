"""Turns a puzzle into a short vertical video: think for five seconds, then watch
the solution being played. Same boards and same checked answers as the images.
"""
import array
import json
import math
import random
import subprocess
import tempfile
import wave
from pathlib import Path

import chess

import rules

FPS = 30
THINK = (0.8, 5.8)  # seconds in which the bar runs down
START, SLIDE, HOLD = 6.3, 0.45, 3.2
RATE = 44100

CAPTIONS = {
    "chess": "Five seconds on the clock. Did you see it in time?",
    "backgammon": "Five seconds to choose your move. Did you play the same one?",
    "checkers": "Five seconds to find the only legal jump. Did you get it?",
}


def chess_steps(day):
    board, steps = chess.Board(day["fen"]), []
    where = {sq: f"p{sq}" for sq in board.piece_map()}
    for san in day["line"]:
        move = board.parse_san(san)
        step = {"id": where.pop(move.from_square), "gone": where.get(move.to_square),
                "to": [chess.square_file(move.to_square) * 100 + 50, (7 - chess.square_rank(move.to_square)) * 100 + 50],
                "from": [chess.square_file(move.from_square) * 100 + 50, (7 - chess.square_rank(move.from_square)) * 100 + 50],
                "pause": 0.75}
        if move.promotion:
            step["becomes"] = ("w" if board.turn else "b") + chess.piece_symbol(move.promotion).upper()
        where[move.to_square] = step["id"]
        board.push(move)
        steps.append(step)
    return steps


def checkers_steps(day):
    path, taken = rules.check_checkers(day)
    spot = [[c * 100 + 50, r * 100 + 50] for r, c in map(rules.rowcol, path)]
    return [{"id": f"p{path[0]}", "gone": f"p{over}", "from": a, "to": b, "pause": 0.2}
            for a, b, over in zip(spot, spot[1:], taken)]


def backgammon_steps(day, centre):
    white = rules.bg_position(day)["white"]
    steps = []
    for a, b in day["play"]:
        white[a] -= 1
        steps.append({"id": f"p{a}_{white[a]}", "gone": None, "pause": 0.4,
                      "from": centre(a, white[a]), "to": centre(b, white.get(b, 0))})
        white[b] = white.get(b, 0) + 1
    return steps


def timeline(steps):
    """Adds start times. Returns (steps, total length)."""
    t = START
    for step in steps:
        step["at"] = t
        t += SLIDE + step["pause"]
    return steps, round(steps[-1]["at"] + SLIDE + HOLD, 2)


# Everything on screen is a function of the time, so a video is reproducible.
SCRIPT = """(() => {
const steps = %s, slide = %s, think = %s, start = %s, squares = %s, art = %s;
const board = document.querySelector('.board svg'), marks = document.getElementById('marks');
const ease = x => x < 0 ? 0 : x > 1 ? 1 : x * x * (3 - 2 * x);
const place = {}, begun = new Set(), ended = new Set();
window.frame = t => {
  document.getElementById('bar').style.transform =
    `scaleX(${1 - Math.min(1, Math.max(0, (t - think[0]) / (think[1] - think[0])))})`;
  document.body.classList.toggle('solved', t >= start - 0.2);
  steps.forEach((s, i) => {
    if (t < s.at) return;
    const el = document.getElementById(s.id);
    if (!begun.has(i)) {
      begun.add(i);
      place[s.id] = place[s.id] || [0, 0];
      s.base = place[s.id];
      el.parentNode.appendChild(el);
      if (squares) {
        if (squares === 'move') marks.innerHTML = '';
        marks.innerHTML += [s.from, s.to].map(p =>
          `<rect x="${p[0] - 50}" y="${p[1] - 50}" width="100" height="100" fill="#ffd21f" opacity=".55"/>`).join('');
      }
    }
    const k = ease((t - s.at) / slide), dx = s.to[0] - s.from[0], dy = s.to[1] - s.from[1];
    if (!ended.has(i)) el.setAttribute('transform', `translate(${s.base[0] + dx * k} ${s.base[1] + dy * k})`);
    if (k >= 1 && !ended.has(i)) {
      ended.add(i);
      place[s.id] = [s.base[0] + dx, s.base[1] + dy];
      if (s.gone) document.getElementById(s.gone).remove();
      if (s.becomes) el.querySelector('image').setAttribute('href', art[s.becomes]);
    }
  });
  return ended.size;
};
})();"""


def script(steps, squares, art):
    return SCRIPT % (json.dumps(steps), SLIDE, json.dumps(THINK), START, json.dumps(squares), json.dumps(art))


def moving(t, steps):
    return any(s["at"] - 0.05 <= t <= s["at"] + s.get("for", SLIDE) + 0.1 for s in steps)


def sound(steps, length, path, ticks):
    """A soft tick for each second and a wooden knock for each move."""
    out, noise = [0.0] * int(length * RATE), random.Random(0)

    def add(at, seconds, wave_at):
        first = int(at * RATE)
        for i in range(min(int(seconds * RATE), len(out) - first)):
            out[first + i] += wave_at(i / RATE)

    for n in range(5 if ticks else 0):
        add(THINK[0] + n, 0.06, lambda t: 0.16 * math.sin(2 * math.pi * 1250 * t) * math.exp(-t * 90))
    for s in steps:
        if not s.get("knock", True):
            continue
        add(s["at"] + s.get("for", SLIDE), 0.16, lambda t: (0.55 * math.sin(2 * math.pi * 210 * t) * math.exp(-t * 45)
                                              + 0.35 * noise.uniform(-1, 1) * math.exp(-t * 160)))
    with wave.open(str(path), "wb") as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(RATE)
        f.writeframes(array.array("h", (int(max(-1, min(1, v)) * 32000) for v in out)).tobytes())


def record(page, steps, length, target, ticks=True):
    """Takes a picture only when something moves and holds it until the next one."""
    with tempfile.TemporaryDirectory() as temp:
        temp, listing, frame = Path(temp), [], 0
        while frame < length * FPS:
            t = frame / FPS
            step = 1 if moving(t, steps) else 3 if t < THINK[1] + 0.1 else 2
            played = page.evaluate("t => frame(t)", t)
            page.screenshot(path=temp / f"{frame}.jpg", type="jpeg", quality=92)
            listing += [f"file '{temp / f'{frame}.jpg'}'", f"duration {step / FPS:.5f}"]
            frame += step
        if played != len(steps):
            raise ValueError(f"{target}: only {played} of {len(steps)} moves were played")
        (temp / "list.txt").write_text("\n".join([*listing, listing[-2]]))
        sound(steps, length, temp / "sound.wav", ticks)
        # What Instagram asks for: H.264, 4:2:0, AAC, index at the front.
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", temp / "list.txt",
                        "-i", temp / "sound.wav", "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p",
                        "-r", str(FPS), "-c:v", "libx264", "-crf", "22", "-preset", "medium", "-g", "60",
                        "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
                        "-c:a", "aac", "-b:a", "128k", "-ar", "44100", "-t", str(length),
                        "-movflags", "+faststart", target], check=True, stdin=subprocess.DEVNULL)

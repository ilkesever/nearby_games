# Social media posts

Draws Instagram posts (1080×1350), stories and reels (1080×1920) from a content
file.
`publish.py` puts them on Instagram.

```sh
pip install -r tools/social/requirements.txt
playwright install chromium   # or set CHROMIUM_PATH to an existing browser
python tools/social/render.py tools/social/content/week01.json build/social/week01
```

Open `preview.html` in the output folder to review the images and captions.

- `rules.py` stops the run if a chess mate is wrong or not unique, a checkers
  position has more than one legal move, or a backgammon play is illegal.
- The answer to each puzzle becomes a story on the following day, and a reel in
  which the solution is played (`reel.py`, needs `ffmpeg`; `--no-reels` skips it).
- Chess pieces: see `apps/chess/assets/pieces/LICENSE.txt`. Font: Bricolage
  Grotesque, SIL Open Font License, see `fonts/LICENSE.txt`.

- Once a week, on a day without a puzzle reel, a reel shows what the apps do
  (`promo.py`). `"promo": "NAME"` on a day in the content file asks for one.
  They are drawings: they may only show what the real apps do.

## Publishing

`.github/workflows/social-post.yml` publishes one day of content every day at
18:00 Berlin time, in practice often hours later because GitHub starts scheduled runs late, in order, from `content/week*.json` here and on the `social` branch.

- **Switch:** scheduled runs do nothing until the repository variable
  `SOCIAL_ENABLED` is `true`. Any other value pauses them.
- **By hand:** Actions → Instagram post → Run workflow. `check` sends the images
  to Instagram without posting; `publish` posts the next day right away.
- **State:** the `social` branch holds the current day's files, the planned weeks and
  `published.json`. Never delete it: publishing stops without it.
- **Failures** are emailed, including the day the content runs out. The next run
  resumes where the last one stopped.
- **Token:** secret `INSTAGRAM_ACCESS_TOKEN`, a Facebook token for
  graph.facebook.com with `instagram_basic` and `instagram_content_publish`.

## Planning new weeks

`.github/workflows/social-week.yml` looks every morning. With 3 days of content
or fewer left, `plan.py` prepares the next week, saves it on the `social` branch
and emails a preview. Nobody has to approve it. To change a caption, edit the
file on that branch; to get a different week, delete the file.

- **Puzzles** come from `pools/`: chess mates from Stockfish games against
  itself, backgammon plays judged by GNU Backgammon. Checkers positions are
  searched on the spot. All of them pass `rules.py` again before use.
- **Posts without a puzzle** are hand-written in `pools/moments.json` and
  `pools/questions.json`. Nothing repeats until a pool is used up.
- **Captions** are written by Claude, which never sees a solution. One that gives
  a hint or makes a claim about the app is replaced by a built-in caption.

Tests: `cd tools/social && python -m unittest test_publish test_plan`

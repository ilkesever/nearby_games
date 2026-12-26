# Social media posts

Draws Instagram posts (1080×1350) and stories (1080×1920) from a content file.
It does not publish anything.

```sh
pip install -r tools/social/requirements.txt
playwright install chromium   # or set CHROMIUM_PATH to an existing browser
python tools/social/render.py tools/social/content/week01.json build/social/week01
```

Open `preview.html` in the output folder to review the images and captions.

- `rules.py` stops the run if a chess mate is wrong or not unique, a checkers
  position has more than one legal move, or a backgammon play is illegal. It
  cannot judge whether a backgammon play is the best one: review those by hand.
- The answer to each puzzle becomes a story on the following day.
- Chess pieces: see `apps/chess/assets/pieces/LICENSE.txt`. Font: Bricolage
  Grotesque, SIL Open Font License, see `fonts/LICENSE.txt`.

# Social media posts

Draws Instagram posts (1080×1350) and stories (1080×1920) from a content file.
`publish.py` puts them on Instagram.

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

## Publishing

`.github/workflows/social-post.yml` publishes one day of content every day at
18:07 Berlin time, in order, from `content/week*.json`.

- **Switch:** scheduled runs do nothing until the repository variable
  `SOCIAL_ENABLED` is `true`. Any other value pauses them.
- **By hand:** Actions → Instagram post → Run workflow. `check` sends the images
  to Instagram without posting; `publish` posts the next day right away.
- **State:** the `social` branch holds the images and `published.json`. Deleting
  it starts again from day 1.
- **Failures** are emailed, including the day the content runs out. The next run
  resumes where the last one stopped.
- **Token:** secret `INSTAGRAM_ACCESS_TOKEN`, a Facebook token for
  graph.facebook.com with `instagram_basic` and `instagram_content_publish`.

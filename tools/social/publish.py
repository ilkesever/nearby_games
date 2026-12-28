"""Publishes the next day of content to Instagram.

    python tools/social/publish.py RENDERED_DIR STATE_DIR [--check]

RENDERED_DIR has one folder per week, written by render.py. STATE_DIR is a clone
of the `social` branch: it hosts the images, which Instagram downloads from a
public URL, and published.json, which says what has already gone out.

Every image is a container first and a post second. The container's ID is pushed
before it is published, so a run that dies half-way is resumed, never repeated.
--check creates the containers and stops: nothing appears on the account.
"""
import datetime
import json
import os
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from zoneinfo import ZoneInfo

GRAPH = os.environ.get("GRAPH_URL", "https://graph.facebook.com")
ACCOUNT = "17841470626500684"  # nearbygames.app
ZONE, HOUR = ZoneInfo("Europe/Berlin"), 18


def graph(method, path, **params):
    data = urllib.parse.urlencode({**params, "access_token": os.environ["INSTAGRAM_ACCESS_TOKEN"].strip()})
    url = f"{GRAPH}/{path}"
    request = (urllib.request.Request(f"{url}?{data}") if method == "GET"
               else urllib.request.Request(url, data.encode(), method="POST"))
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            return json.load(response)
    except urllib.error.HTTPError as e:
        try:
            error = json.load(e).get("error", {})
        except ValueError:
            error = {}
        sys.exit(f"::error::Instagram refused {method} {path}: HTTP {e.code}, "
                 f"code {error.get('code')}/{error.get('error_subcode')}: {error.get('message')}")


class State:
    def __init__(self, folder):
        self.folder = Path(folder)
        self.file = self.folder / "published.json"
        self.data = json.loads(self.file.read_text()) if self.file.exists() else {}

    def git(self, *args):
        return subprocess.run(["git", "-C", str(self.folder), *args], check=True,
                              capture_output=True, text=True).stdout.strip()

    def push(self, message):
        self.file.write_text(json.dumps(self.data, indent=2) + "\n")
        self.git("add", "-A")
        if self.git("status", "--porcelain"):
            self.git("commit", "-m", message)
        self.git("push", "origin", "HEAD:refs/heads/social")

    def done(self, key):
        return "published" in self.data.get(key, {})


def slot(now):
    """When the current day's post was due: the last 18:00 in Berlin.

    GitHub may start a run many hours late, even after midnight. Such a run still
    belongs to the evening before, so nothing here goes by the calendar day.
    """
    due = now.replace(hour=HOUR, minute=0, second=0, microsecond=0)
    return due if due <= now else due - datetime.timedelta(days=1)


def since(entry, start):
    return "published" in entry and datetime.datetime.fromisoformat(entry["published"]) >= start


def is_due(data, now):
    """False once a day has been published for the current slot, all of it."""
    begun = {key.split("_")[0] for key, e in data.items() if since(e, slot(now))}
    return not begun or any("published" not in e for key, e in data.items() if key.split("_")[0] in begun)


def next_day(rendered, state, start):
    """The first day that is not fully published, as (folder, day).

    A reel that Instagram refuses is retried until the next day is due only, so that it
    cannot hold up the days after it.
    """
    for week in sorted(p for p in Path(rendered).iterdir() if p.is_dir()):
        for day in json.loads((week / "posts.json").read_text()):
            missing = [i for i in day["images"] if not state.done(f"{week.name}/{i['file']}")]
            begun_now = any(since(state.data.get(f"{week.name}/{i['file']}", {}), start) for i in day["images"])
            if any(not i["file"].endswith(".mp4") for i in missing) or (missing and begun_now):
                return week, day
    return None


def wait_until_ready(container):
    for _ in range(100):  # a reel takes Instagram a minute or two
        status = graph("GET", container, fields="status_code")["status_code"]
        if status != "IN_PROGRESS":
            return status
        time.sleep(float(os.environ.get("POLL_SECONDS", 3)))
    return status


def publish(state, key, image, caption, url, check):
    entry = state.data.get(key, {})
    status = wait_until_ready(entry["container"]) if "container" in entry else None

    # EXPIRED and ERROR mean that Instagram never published the container.
    if status in (None, "EXPIRED", "ERROR"):
        if key.endswith(".mp4"):
            params = {"media_type": "REELS", "video_url": url, "caption": image["caption"],
                      "share_to_feed": "true", "thumb_offset": 1000}
        elif "_story" in key:
            params = {"media_type": "STORIES", "image_url": url}
        else:
            params = {"image_url": url, "caption": caption, "alt_text": image["alt"]}
        container = graph("POST", f"{ACCOUNT}/media", **params)["id"]
        if not check:
            state.data[key] = {"container": container}
            state.push(f"prepare {key}")
        status = wait_until_ready(container)
    if status not in ("FINISHED", "PUBLISHED"):
        sys.exit(f"::error::{key}: container is {status}")
    if check:
        return print(f"::notice::{key}: accepted by Instagram, not published by this check")
    if status == "FINISHED":
        graph("POST", f"{ACCOUNT}/media_publish", creation_id=state.data[key]["container"])
    state.data[key]["published"] = datetime.datetime.now(ZONE).isoformat(timespec="seconds")
    state.push(f"publish {key}")
    print(f"::notice::published {key}")


def main(rendered, folder, check=False):
    state, now = State(folder), datetime.datetime.now(ZONE)
    scheduled = os.environ.get("GITHUB_EVENT_NAME") == "schedule"
    found = next_day(rendered, state, slot(now))
    if not found:
        sys.exit("::error::No content left to publish. Run the Instagram week planner.")
    week, day = found
    keys = [f"{week.name}/{i['file']}" for i in day["images"]]
    started = any(k in state.data for k in keys)
    if scheduled and not started and any(since(e, slot(now)) for e in state.data.values()):
        return print("Already published")

    images = sorted(day["images"], key=lambda i: i["file"].endswith(".mp4"))  # reels last
    if check and not any(i["file"].endswith(".mp4") for i in images):
        # Reels come out the day after their puzzle; test the next one as well.
        images += [i for d in json.loads((week / "posts.json").read_text()) for i in d["images"]
                   if i["file"].endswith(".mp4") and not state.done(f"{week.name}/{i['file']}")][:1]
    # Instagram keeps its own copy, so only the current day has to stay online.
    shutil.rmtree(state.folder / "media", ignore_errors=True)
    (state.folder / "media" / week.name).mkdir(parents=True)
    for image in images:
        shutil.copy(week / image["file"], state.folder / "media" / week.name)
    if not check:
        for key in keys:  # so that is_due sees what is still missing
            state.data.setdefault(key, {})
    state.push(f"add images for {week.name} day {day['day']}")
    # Pinned to a commit, so a cached or changed file can never be served.
    base = f"https://raw.githubusercontent.com/{os.environ['GITHUB_REPOSITORY']}/{state.git('rev-parse', 'HEAD')}/media"
    for image in images:
        key = f"{week.name}/{image['file']}"
        if not state.done(key):
            publish(state, key, image, day["caption"], f"{base}/{key}", check)


if __name__ == "__main__":
    if sys.argv[1] == "--due":  # for the workflow: is there anything to do at all?
        record = json.loads(Path(sys.argv[2]).read_text())
        sys.exit(print("true" if is_due(record, datetime.datetime.now(ZONE)) else "false"))
    arguments = [a for a in sys.argv[1:] if a != "--check"]
    main(*arguments, check="--check" in sys.argv)

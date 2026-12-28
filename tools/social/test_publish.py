"""Runs publish.py against a fake Instagram: python -m unittest discover tools/social"""
import datetime
import json
import os
import subprocess
import sys
import tempfile
import threading
import unittest
import urllib.parse
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

SCRIPT = Path(__file__).with_name("publish.py")


class Fake(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def reply(self, code, body):
        self.send_response(code)
        self.end_headers()
        self.wfile.write(json.dumps(body).encode())

    def do_GET(self):
        self.reply(200, {"status_code": self.server.containers[self.path.split("?")[0][1:]]["status"]})

    def do_POST(self):
        s = self.server
        form = dict(urllib.parse.parse_qsl(self.rfile.read(int(self.headers["Content-Length"])).decode()))
        if self.path.endswith("/media"):
            name = f"c{len(s.containers)}"
            s.containers[name] = {"status": "FINISHED", **form}
            return self.reply(200, {"id": name})
        if s.fail == "before":
            return self.reply(500, {"error": {"code": 2, "message": "down"}})
        container = s.containers[form["creation_id"]]
        assert container["status"] == "FINISHED"
        container["status"] = "PUBLISHED"
        s.posts.append((container.get("image_url") or container["video_url"]).rsplit("/", 1)[1])
        if s.fail == "after":  # published, but the answer got lost
            return self.reply(500, {"error": {"code": 2, "message": "lost"}})
        self.reply(200, {"id": "1"})


class PublishTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.dir = Path(temp.name)
        week = self.dir / "rendered/week01"
        week.mkdir(parents=True)
        days = []
        for n in (1, 2):
            files = [f"day{n:02}_post.jpg", *(["day02_reel.mp4"] if n == 2 else []), f"day{n:02}_story.jpg"]
            for f in files:
                (week / f).write_bytes(b"jpeg")
            days.append({"day": n, "caption": f"caption {n}", "images": [{"file": f, "alt": "alt", "caption": "reel caption"} for f in files]})
        (week / "posts.json").write_text(json.dumps(days))
        subprocess.run(["git", "init", "-q", "--bare", self.dir / "remote"], check=True)
        self.server = HTTPServer(("127.0.0.1", 0), Fake)
        self.server.containers, self.server.posts, self.server.fail = {}, [], None
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)
        self.runs = 0

    def run_job(self, *args, event="workflow_dispatch"):
        """Each run starts from a fresh clone, as in GitHub Actions."""
        self.runs += 1
        state = self.dir / f"state{self.runs}"
        subprocess.run(["git", "clone", "-q", "-b", "social", self.dir / "remote", state], capture_output=True)
        if not state.exists():
            subprocess.run(["git", "init", "-q", "-b", "social", state], check=True)
            subprocess.run(["git", "-C", state, "remote", "add", "origin", self.dir / "remote"], check=True)
        env = {**os.environ, "GRAPH_URL": f"http://127.0.0.1:{self.server.server_port}", "POLL_SECONDS": "0",
               "INSTAGRAM_ACCESS_TOKEN": "sekret", "GITHUB_REPOSITORY": "o/r", "GITHUB_EVENT_NAME": event,
               "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t",
               "GIT_COMMITTER_EMAIL": "t@t", "NO_PROXY": "127.0.0.1", "no_proxy": "127.0.0.1"}
        result = subprocess.run([sys.executable, SCRIPT, self.dir / "rendered", state, *args],
                                env=env, capture_output=True, text=True)
        self.assertNotIn("sekret", result.stdout + result.stderr)
        self.assertNotIn("Traceback", result.stderr)
        return result.returncode

    def test_one_day_per_run_then_out_of_content(self):
        self.assertEqual(self.run_job(), 0)
        self.assertEqual(self.server.posts, ["day01_post.jpg", "day01_story.jpg"])
        self.assertEqual(self.run_job(), 0)
        self.assertEqual(self.server.posts[2:], ["day02_post.jpg", "day02_story.jpg", "day02_reel.mp4"])
        self.assertEqual(self.run_job(), 1)
        self.assertEqual(len(self.server.posts), 5)
        reel = self.server.containers["c4"]
        self.assertEqual((reel["media_type"], reel["caption"]), ("REELS", "reel caption"))
        self.assertTrue(reel["video_url"].endswith("/media/week01/day02_reel.mp4"))
        post, story = self.server.containers["c0"], self.server.containers["c1"]
        self.assertEqual((post["caption"], post["alt_text"]), ("caption 1", "alt"))
        self.assertEqual(story["media_type"], "STORIES")
        self.assertRegex(post["image_url"], r"^https://raw\.githubusercontent\.com/o/r/[0-9a-f]{40}/media/week01/day01_post\.jpg$")

    def test_refused_reel_does_not_hold_up_later_days(self):
        sys.path.insert(0, str(Path(SCRIPT).parent))
        import publish
        state = type("S", (), {})()
        state.data = {f"week01/day01_{k}.jpg": {"published": "2026-01-01T18:07:00+01:00"} for k in ("post", "story")}
        state.done = lambda key: "published" in state.data.get(key, {})
        file = self.dir / "rendered/week01/posts.json"
        days = json.loads(file.read_text())
        days[0]["images"].append({"file": "day01_reel.mp4"})
        file.write_text(json.dumps(days))
        for now, expected in (("2026-01-02T03:00:00", 1), ("2026-01-02T18:07:00", 2)):
            start = publish.slot(datetime.datetime.fromisoformat(now).replace(tzinfo=publish.ZONE))
            self.assertEqual(publish.next_day(self.dir / "rendered", state, start)[1]["day"], expected)

    def test_a_late_run_still_posts_for_the_evening_before(self):
        sys.path.insert(0, str(Path(SCRIPT).parent))
        import publish
        post, story = "week01/day02_post.jpg", "week01/day02_story.jpg"
        done = {post: {"published": "2026-12-27T21:14:49+01:00"}, story: {"published": "2026-12-27T21:14:57+01:00"}}
        for now, due in (("2026-12-28T01:57", False), ("2026-12-28T17:59", False), ("2026-12-28T18:07", True),
                         ("2026-12-29T01:57", True), ("2026-12-29T11:00", True)):
            now = datetime.datetime.fromisoformat(now).replace(tzinfo=publish.ZONE)
            self.assertEqual(publish.is_due(done, now), due, now)
        night = datetime.datetime(2026, 12, 28, 1, 57, tzinfo=publish.ZONE)
        self.assertTrue(publish.is_due({**done, "week01/day02_reel.mp4": {}}, night))
        # A reel that was refused days ago is over.
        self.assertFalse(publish.is_due({**done, "week01/day01_reel.mp4": {"container": "1"}}, night))
        self.assertTrue(publish.is_due({}, night))

    def test_scheduled_runs_post_once(self):
        for _ in range(3):
            self.assertEqual(self.run_job(event="schedule"), 0)
        self.assertEqual(self.server.posts, ["day01_post.jpg", "day01_story.jpg"])

    def test_check_never_posts(self):
        self.assertEqual(self.run_job("--check"), 0)
        self.assertEqual((self.server.posts, len(self.server.containers)), ([], 3))  # the day and the next reel

    def test_resumes_without_posting_twice(self):
        for fail in ("before", "after"):
            with self.subTest(fail):
                self.server.fail = fail
                before = len(self.server.posts)
                self.assertEqual(self.run_job(), 1)
                self.server.fail = None
                self.assertEqual(self.run_job(), 0)
                self.assertEqual(len(self.server.posts), 5 if before else 2)
        self.assertEqual(len(set(self.server.posts)), 5)

    def test_check_does_not_publish_a_half_finished_day(self):
        self.server.fail = "before"
        self.run_job()
        self.server.fail = None
        self.assertEqual(self.run_job("--check"), 0)
        self.assertEqual(self.server.posts, [])


if __name__ == "__main__":
    unittest.main()

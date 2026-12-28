"""Plans many weeks in a row. Needs requirements.txt."""
import json
import random
import tempfile
import unittest
from pathlib import Path

import plan
import promo
import reel
import rules


class PlanTest(unittest.TestCase):
    def test_thirty_weeks(self):
        history = [d for f in sorted((plan.HERE / "content").glob("week*.json")) for d in plan.load(f)]
        rng, fens = random.Random(1), []
        check = {"chess": rules.check_chess, "checkers": rules.check_checkers, "backgammon": rules.check_backgammon}
        for _ in range(30):
            week = json.loads(json.dumps(plan.new_week(history, rng)))
            self.assertEqual([d["day"] for d in week], list(range(1, 8)))
            self.assertNotIn("answer", week[-1])
            for day in week:
                if day["kind"] in check:
                    check[day["kind"]](day)
                    self.assertIn(plan.ANSWER_TOMORROW, day["caption"])
                    # The caption and the alt text must not give the answer away.
                    self.assertNotIn(day["answer"], day["caption"] + day["alt"])
                self.assertLessEqual(day["caption"].count("#"), 5)
                self.assertLess(len(day["alt"]), 1000)
            fens += [d["fen"] for d in week if "fen" in d]
            history += week
        self.assertEqual(len(fens), len(set(fens)))
        promos = [d["promo"] for d in history if "promo" in d]
        self.assertEqual(set(plan.PROMOS), set(promo.PROMOS))
        for n in range(len(promos) - 5):  # all six before one comes back
            self.assertEqual(len(set(promos[n:n + 6])), 6)

    def test_every_mate_can_be_filmed(self):
        for entry in plan.load(plan.HERE / "pools/chess.json"):
            steps, length = reel.timeline(reel.chess_steps(entry))
            self.assertEqual(len(steps), len(entry["line"]))
            self.assertTrue(8 < length < 20)

    def test_claude_captions_are_checked(self):
        days = plan.new_week([], random.Random(2))
        built_in = [d["caption"] for d in days]
        good = "Somebody at your table will see it before you do. Try not to let that happen."
        answers = {"1": good, "2": "Make your five point and you will be very happy about it later on.",
                   "3": "Get it for free on the App Store today and play with all your friends.",
                   "4": good, "5": "Give up the queen and the rest of it plays itself, more or less.", "6": 7, "9": good}
        plan.add_captions(days, "Sure!\n" + json.dumps(answers))
        self.assertTrue(days[0]["caption"].startswith(good + "\n\n" + plan.ANSWER_TOMORROW))
        self.assertEqual([d["caption"] for d in days[1:]], built_in[1:])
        for junk in ("", "no json", "{broken"):
            plan.add_captions(days, junk)

    def test_claude_never_sees_a_solution(self):
        for seed in range(20):
            days = plan.new_week([], random.Random(seed))
            for day, told in zip(days, plan.brief(days)):
                if "answer" in day:
                    self.assertEqual(set(told), {"day", "type", "game", "headline", "sub"})
                    self.assertNotIn(day["answer"], json.dumps(told))

    def test_days_left(self):
        with tempfile.TemporaryDirectory() as state:
            everything = sum(map(len, plan.days_left(state).values()))
            Path(state, "published.json").write_text(json.dumps(
                {"week01/day01_story.jpg": {"published": "x"}, "week01/day02_story.jpg": {"container": "1"}}))
            self.assertEqual(sum(map(len, plan.days_left(state).values())), everything - 1)


if __name__ == "__main__":
    unittest.main()

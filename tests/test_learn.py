"""Learning how someone writes: nothing is read before their own press, only their own words are kept,
and they can judge it, correct it and delete it."""
import json
import os
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "library"))
os.environ["NEATCONTENT_SKILL"] = "/nonexistent"

import voice  # noqa: E402
from neatcontent import app, feedback, learn, samples  # noqa: E402
from tests.test_bot import EVENT, FakeSlack  # noqa: E402
from tests.test_feedback import buttons, click, writer  # noqa: E402

HABITS = "1. **Opens with a shout.** In about half.\n2. **Very short lines.** Yes.\n3. **Names the team.** Often.\nTics to use rarely: \"cracked\"."
PASTE = "we shipped replay today\n---\nI broke prod twice. Then I fixed it.\n---\nhiring two engineers, dm me"


def claude(text=HABITS):
    seen = []

    def runner(cmd, cwd, **kw):
        seen.append((cmd, kw))
        return subprocess.CompletedProcess(cmd, 0, stdout=json.dumps({"result": text, "total_cost_usd": 0.02}), stderr="")
    runner.seen = seen
    return runner


def li(n, who="asha", **more):
    return {"content": f"post number {n} about work", "author": {"publicIdentifier": who}, "postedAt": {"date": time.strftime("%Y-%m-%dT00:00:00Z")},
            "engagement": {"likes": n}, "linkedinUrl": f"https://www.linkedin.com/posts/x-activity-{1000 + n}-ab", **more}


class LearnTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.home = Path(self.tmp.name)
        os.environ["NEATCONTENT_ALLOWED_USERS"] = "U1, U2"
        env = mock.patch.dict(os.environ, {"FIRECRAWL_API_KEY": "test-key"})
        env.start()
        self.addCleanup(env.stop)
        self.addCleanup(self.tmp.cleanup)
        self.slack = FakeSlack()
        self.whispers = []
        self.slack.chat_postEphemeral = lambda **kw: self.whispers.append(kw)
        self.runner = claude()
        self.bot = app.Bot(self.slack, self.home, self.runner)
        self.folder = self.home / "personas" / "U1"

    def say(self, text, ts="100.1", **more):
        self.bot.on_mention({**EVENT, "text": "<@UBOT> " + text, "ts": ts, "thread_ts": "100.1", **more})

    def posts(self):
        return [kw for kind, kw in self.slack.calls if kind == "post"]

    def test_the_card_comes_first_and_nothing_is_read_before_the_press(self):
        with mock.patch.object(learn, "fetch") as fetch:
            self.say("learn how I write https://www.linkedin.com/in/asha/ <https://x.com/asha_x>")
            fetch.assert_not_called()
        self.assertEqual(self.bot.queue.qsize(), 0)
        text = json.dumps(self.posts()[-1]["blocks"])
        self.assertIn("LinkedIn: asha", text)
        self.assertIn("@asha_x", text)
        self.assertFalse(self.folder.exists())

    def test_yes_reads_the_pages_files_only_their_words_and_shows_the_habits(self):
        self.say("learn how I write linkedin.com/in/asha")
        rows = [li(i) for i in range(1, 6)] + [li(7, "someone-else"), li(8, content="#only #tags")]
        with mock.patch.object(learn, "ask_provider", return_value={"elements": rows}) as ask:
            self.bot.on_feedback  # the draft buttons are untouched
            learn.on_press(self.bot, click(self.slack, learn.USE))
            result = self.bot.work_one()
        self.assertTrue(result.ok)
        self.assertEqual(ask.call_args.args[3], {"profilePublicIdentifier": "asha"})
        self.assertEqual(len(list((self.folder / "samples" / "linkedin").glob("*.md"))), 5)
        self.assertIn("Opens with a shout", (self.folder / "persona.md").read_text())
        profile = json.loads((self.folder / "profile.json").read_text())
        self.assertIn("given in Slack", profile["consent"])
        self.assertIn("Very short lines", json.dumps(self.posts()[-1]["blocks"]))
        cmd = self.runner.seen[0][0]
        self.assertEqual(cmd[cmd.index("--tools") + 1], "")  # it reads outside text, so it gets no tools
        self.assertNotIn("FIRECRAWL_API_KEY", self.runner.seen[0][1]["env"])
        self.assertIn("post number 5", voice.show(self.folder, "linkedin"))
        learn.on_press(self.bot, click(self.slack, learn.YES))
        self.assertEqual(json.loads((self.folder / "profile.json").read_text())["status"], "confirmed by them")

    def test_nobody_else_can_answer_and_a_teammates_profile_is_refused(self):
        self.say("learn how I write linkedin.com/in/asha")
        learn.on_press(self.bot, click(self.slack, learn.USE, user="U2"))
        self.assertEqual(self.bot.queue.qsize(), 0)
        before = len(self.posts())
        self.say("learn how I write linkedin.com/in/akshayhangloo", ts="100.2")
        self.assertEqual(len(self.posts()), before)
        self.assertEqual(len(self.whispers), 2)

    def test_without_a_key_people_paste_their_posts(self):
        os.environ.pop("FIRECRAWL_API_KEY")
        self.say("set up my voice")
        self.assertEqual(buttons(self.slack), [])
        self.assertIn("Paste 3 or more", json.dumps(self.posts()[-1]["blocks"]))
        self.bot.on_mention({**EVENT, "text": PASTE, "ts": "100.3", "thread_ts": "100.1"}, quiet=True)
        self.assertTrue(self.bot.work_one().ok)
        self.assertEqual(len(list((self.folder / "samples").rglob("*.md"))), 3)

    def test_too_few_posts_says_what_to_do_and_keeps_waiting(self):
        self.say("learn how I write linkedin.com/in/asha")
        with mock.patch.object(learn, "ask_provider", return_value={"elements": [li(1)]}):
            learn.on_press(self.bot, click(self.slack, learn.USE))
            self.assertFalse(self.bot.work_one().ok)
        self.assertIn("I found 1 posts", self.posts()[-1]["text"])
        self.assertTrue(learn.waiting(self.bot, "C1", "100.1", "U1"))
        self.assertFalse(self.folder.exists())

    def test_an_ordinary_request_is_still_a_draft(self):
        for text in ("write a post about how I write evals", "x post about replay", "forget the last line"):
            self.assertFalse(learn.on_message(self.bot, {**EVENT, "text": text}), text)

    def test_forget_asks_first_then_deletes_everything(self):
        learn.save(self.home, "U1", "Asha", learn.from_paste(PASTE), "a test")
        self.bot.store.add_rule("U1", "no emojis", status="active")
        self.say("forget my voice")
        self.assertTrue(self.folder.exists())
        learn.on_press(self.bot, click(self.slack, learn.FORGET))
        self.assertFalse(self.folder.exists())
        self.assertEqual(self.bot.store.rules("U1"), [])

    def test_learning_again_adds_and_never_uncovers_a_held_out_post(self):
        held = self.home / "holdout" / "U1" / "linkedin"
        held.mkdir(parents=True)
        posts = learn.from_linkedin([li(1), li(2), li(3)], "asha")
        (held / f"{posts[0]['date']}-{posts[0]['id']}.md").write_text("held")
        learn.save(self.home, "U1", "Asha", posts, "a test")
        learn.save(self.home, "U1", "Asha", learn.from_paste("a new one"), "a test")
        self.assertEqual(len(list((self.folder / "samples").rglob("*.md"))), 3)
        self.assertNotIn("post number 1 ", voice.show(self.folder, "linkedin", n=9))
        self.assertIn("a new one", voice.show(self.folder, "linkedin", n=9))  # too few here: their X posts help

    def test_old_posts_give_way_to_this_years(self):
        old = [learn.post("x", "2020-01-01", f"old {i}") for i in range(9)]
        new = [learn.post("x", time.strftime("%Y-%m-%d"), f"new {i}") for i in range(8)]
        self.assertEqual({p["text"][:3] for p in learn.keep(old + new)}, {"new"})
        self.assertEqual(len(learn.keep(old + new[:3])), 12)

    def test_the_linkedin_export_is_read(self):
        sheet = 'Date,ShareLink,ShareCommentary,SharedUrl\n2026-12-01 10:00:00,https://l/1,"line one"\n"line two",\n'
        self.assertEqual(learn.from_export('Date,ShareLink,ShareCommentary\n2026-12-01 10:00:00,https://l/1,"we, shipped"\n')[0]["text"], "we, shipped")


class FeedbackBoxTests(unittest.TestCase):
    setUp, say, posts = LearnTests.setUp, LearnTests.say, LearnTests.posts

    def test_like_is_kept_and_the_next_draft_sees_it(self):
        learn.save(self.home, "U1", "Asha", learn.from_paste(PASTE), "a test")
        self.bot.runner = writer(["the angle worked"])
        self.say("x post about replay")
        self.bot.work_one()
        self.assertNotIn("Teach it my voice", buttons(self.slack))
        self.bot.on_feedback(click(self.slack, feedback.LIKE))
        self.assertIn("the angle worked", voice.show(self.folder, "x"))
        update = [kw for kind, kw in self.slack.calls if kind == "update"][-1]
        left = [e["text"]["text"] for b in update["blocks"] if b["type"] == "actions" for e in b["elements"]]
        self.assertEqual(left, ["Approve", "Give feedback"])

    def test_typed_feedback_opens_a_box_shows_in_the_thread_and_starts_a_round(self):
        opened = []
        self.slack.views_open = lambda **kw: opened.append(kw)
        self.bot.runner = writer(["first", "second"])
        self.say("x post about replay")
        self.bot.work_one()
        self.bot.on_feedback({**click(self.slack, feedback.REVISE), "trigger_id": "T"})
        view = opened[0]["view"]
        view["state"] = {"values": {"words": {"words": {"value": "open with the number"}}}}
        self.bot.on_feedback_text("U2", view)  # not their draft
        self.assertEqual(self.bot.queue.qsize(), 0)
        self.bot.on_feedback_text("U1", view)
        self.assertIn("open with the number", self.posts()[-1]["text"])
        self.bot.work_one()
        cmd = self.bot.runner.seen[-1]
        self.assertIn("open with the number", cmd[cmd.index("-p") + 1])
        self.assertEqual([(e["verdict"], e["note"]) for e in self.bot.store.events("C1", "100.1")], [("feedback", "open with the number")])


if __name__ == "__main__":
    unittest.main()

"""Things that must hold whatever a run leaves behind or Slack sends: links out of the folder are
not followed, odd reply files do not break delivery, the bot's token goes to Slack only, and a
request is never lost because Slack hiccuped."""
import json
import os
import subprocess
import sys
import tempfile
import threading
import unittest
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.environ["NEATCONTENT_SKILL"] = "/nonexistent"

from neatcontent import app, choices, jobs, personas  # noqa: E402
from tests.test_bot import EVENT, FakeSlack, fake_claude  # noqa: E402
from tests.test_feedback import buttons, writer  # noqa: E402


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.home = Path(self.tmp.name).resolve()
        os.environ["NEATCONTENT_ALLOWED_USERS"] = "U1, U2"

    def tearDown(self):
        self.tmp.cleanup()


class LinkTests(Base):
    def test_links_out_of_the_folder_are_not_posted_or_read(self):
        secret = self.home / "secret.md"
        secret.write_text("TOP SECRET")
        folder = self.home / "jobs" / "C1-1"
        (folder / "out" / "1").mkdir(parents=True)
        (folder / "work").mkdir()
        (folder / "out" / "1" / "real.md").write_text("a real file")
        (folder / "out" / "1" / "leak.md").symlink_to(secret)
        (folder / "out" / "1" / "dir").symlink_to(self.home)
        (folder / "work" / "x.md").symlink_to(secret)
        (folder / "work" / "linkedin.md").write_text("a real draft")
        self.assertEqual([p.name for p in jobs.collect(folder / "out" / "1")], ["real.md"])
        self.assertEqual(jobs.drafts_since(folder / "work", 0), {"linkedin": "a real draft"})
        (self.home / "reply.json").write_text(json.dumps({"remember": ["planted"]}))
        (folder / "out" / "1" / "reply.json").symlink_to(self.home / "reply.json")
        self.assertEqual(choices.load(folder / "out" / "1"), {})

    def test_a_linked_inputs_folder_is_replaced_before_anything_is_saved(self):
        elsewhere = self.home / "elsewhere"
        elsewhere.mkdir()
        folder = self.home / "jobs" / "C1-100.1"
        folder.mkdir(parents=True)
        (folder / "inputs").symlink_to(elsewhere)
        slack = FakeSlack()
        slack.thread = [{"ts": "100.1", "user": "U1", "text": "hi"}]
        bot = app.Bot(slack, self.home, fake_claude(png=False))
        bot.on_mention(dict(EVENT))
        bot.work_one()
        self.assertFalse((folder / "inputs").is_symlink())
        self.assertTrue((folder / "inputs").is_dir())


class ReplyFileTests(Base):
    def test_odd_shapes_are_dropped_not_guessed(self):
        out = self.home
        for doc in ('{"choices": "abc", "remember": {"a": 1}, "question": ["q"]}', "[1, 2]", "nonsense", '"text"'):
            (out / "reply.json").write_text(doc)
            loaded = choices.load(out)
            self.assertEqual((loaded.get("choices") or [], loaded.get("remember") or []), ([], []), doc)
        (out / "reply.json").write_text(json.dumps({
            "choices": [1, "x", {"label": 5, "then": ["a"]}, {"label": "Real", "then": "Go with Real", "note": 7}],
            "remember": [1, {"x": 2}, "  I never use emojis  ", ""]}))
        loaded = choices.load(out)
        self.assertEqual([(c["label"], c["then"], c["note"]) for c in loaded["choices"]], [("Real", "Go with Real", "")])
        self.assertEqual(loaded["remember"], ["I never use emojis"])
        self.assertNotIn("blocks", loaded)

    def test_a_failed_upload_does_not_swallow_the_rest(self):
        class Slack(FakeSlack):
            def files_upload_v2(self, **kw):
                raise RuntimeError("upload failed")

        def runner(cmd, cwd, **kw):
            run = cmd[cmd.index("-p") + 1].split("./out/")[1].split("/")[0]
            (Path(cwd) / "out" / run / "blog.md").write_text("a long blog")
            (Path(cwd) / "out" / run / "reply.json").write_text(json.dumps({"remember": ["I never use emojis"]}))
            return subprocess.CompletedProcess(cmd, 0, stdout=json.dumps({"result": "The blog.", "session_id": "s"}), stderr="")

        slack = Slack()
        bot = app.Bot(slack, self.home, runner)
        bot.on_mention(dict(EVENT))
        result = bot.work_one()
        self.assertTrue(result.ok)
        self.assertIn("Remember", buttons(slack))  # the question still arrives
        posts = [kw["text"] for kind, kw in slack.calls if kind == "post"]
        self.assertTrue([p for p in posts if "could not attach" in p], posts)
        self.assertFalse([p for p in posts if "Something broke" in p], posts)


class Opener:
    def __init__(self):
        self.seen = []

    def open(self, req, timeout=None):
        self.seen.append(req)

        class Resp:
            def read(self, n=-1):
                return b"png"

            def __enter__(self):
                return self

            def __exit__(self, *a):
                return False

        return Resp()


class DownloadTests(Base):
    FILE = {"id": "F1", "name": "today.png", "mimetype": "image/png", "size": 10}

    def test_the_token_goes_to_slack_only(self):
        bot = app.Bot(FakeSlack(), self.home, fake_claude(), token="xoxb-test")
        bot.opener = Opener()
        for extra in ({"url_private_download": "https://evil.example/x"},
                      {"url_private_download": "http://files.slack.com/x"},
                      {"url_private_download": "https://files.slack.com.evil.example/x"},
                      {"url_private_download": "https://evilslack.com/x"},
                      {"url_private": "https://files.slack.com/x", "is_external": True},
                      {"url_private": "https://files.slack.com/x", "mode": "external"}):
            self.assertIsNone(bot.download({**self.FILE, **extra}, self.home), extra)
        self.assertEqual(bot.opener.seen, [])
        path = bot.download({**self.FILE, "url_private_download": "https://files.slack.com/files-pri/T1-F1/today.png"}, self.home)
        self.assertEqual(path.read_bytes(), b"png")
        self.assertEqual(bot.opener.seen[0].get_header("Authorization"), "Bearer xoxb-test")

    def test_a_redirect_off_slack_is_refused(self):
        req = urllib.request.Request("https://files.slack.com/x", headers={"Authorization": "Bearer xoxb-test"})
        handler = app.SlackOnly()
        with self.assertRaises(Exception):
            handler.redirect_request(req, None, 302, "Found", {}, "https://evil.example/collect")
        self.assertIsNotNone(handler.redirect_request(req, None, 302, "Found", {}, "https://files.slack.com/y"))

    def test_a_download_does_not_write_through_a_link(self):
        bot = app.Bot(FakeSlack(), self.home, fake_claude(), token="xoxb-test")
        bot.opener = Opener()
        target = self.home / "rules.md"
        target.write_text("mine")
        dest = self.home / "inputs"
        dest.mkdir()
        (dest / "F1-today.png").symlink_to(target)
        self.assertIsNone(bot.download({**self.FILE, "url_private_download": "https://files.slack.com/x"}, dest))
        self.assertEqual(target.read_text(), "mine")


class NothingLostTests(Base):
    def test_a_request_is_queued_even_when_slack_refuses_the_note(self):
        class Slack(FakeSlack):
            def chat_postMessage(self, **kw):
                raise RuntimeError("slack is down")

            def api_call(self, method, json=None):
                raise RuntimeError("slack is down")

        bot = app.Bot(Slack(), self.home, fake_claude())
        bot.queue.size = 1
        bot.queue.running.append(jobs.Job(channel="C9", thread="9.9", user="U9", text="x"))  # someone is ahead, so the bot wants to say "Queued"
        bot.on_mention(dict(EVENT))
        self.assertEqual(bot.queue.qsize(), 1)
        self.assertEqual(len(list(bot.pending_dir().glob("*.json"))), 1)

    def test_a_restart_does_not_announce_itself_in_threads_it_only_listens_to(self):
        first = app.Bot(FakeSlack(), self.home, fake_claude())
        first.on_mention({**EVENT, "ts": "100.5", "thread_ts": "100.1"}, quiet=True)
        slack = FakeSlack()
        second = app.Bot(slack, self.home, fake_claude())
        self.assertEqual(second.resume(), 1)
        self.assertEqual([kw for kind, kw in slack.calls if kind == "post"], [])

    def test_following_many_threads_at_once_loses_none(self):
        bot = app.Bot(FakeSlack(), self.home, fake_claude())
        threads = [threading.Thread(target=bot.follow, args=("C1", f"{n}.1")) for n in range(60)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        self.assertEqual(len(bot.following()), 60)
        self.assertEqual(list(self.home.glob("following.json.*")), [])


class RuleReadingTests(unittest.TestCase):
    def ids(self, rule):
        return [c["id"] for c in personas.checks_for([rule])]

    def test_clear_rules_become_checks(self):
        for rule, check in (("I never use emojis", "no-emoji"), ("No hashtags, ever", "no-hashtag"),
                            ("don't use em dashes", "no-em-dash"), ("stop adding exclamation marks", "no-exclamation"),
                            ("never any hashtags on X", "no-hashtag"), ("I do not use smileys", "no-smiley")):
            self.assertEqual(self.ids(rule), [check], rule)

    def test_rules_that_only_mention_the_word_do_not(self):
        for rule in ("Not more than one hashtag", "No more than one hashtag per post", "I don't mind emojis",
                     "No long intros, and emojis are fine", "I never write long posts. Emojis are ok",
                     "Don't be shy with exclamation marks"):
            self.assertEqual(self.ids(rule), [], rule)


if __name__ == "__main__":
    unittest.main()

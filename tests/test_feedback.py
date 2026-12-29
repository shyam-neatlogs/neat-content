"""The feedback loop: buttons on a draft, one follow-up question, rules saved only after the person
confirms, a contrast pair when an approved draft differs from the first, and undo."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "library"))
os.environ["NEATCONTENT_SKILL"] = "/nonexistent"

import lint  # noqa: E402
import voice  # noqa: E402
from neatcontent import app, feedback, jobs  # noqa: E402
from tests.test_bot import EVENT, FakeSlack  # noqa: E402


def writer(drafts, reply="```\npost\n```", remember=None):
    """A fake Claude that writes work/x.md (one text per run) and, when asked, a rule to remember."""
    seen = []

    def runner(cmd, cwd, **kw):
        seen.append(cmd)
        prompt = cmd[cmd.index("-p") + 1]
        run = prompt.split("./out/")[1].split("/")[0]
        text = drafts[min(len(seen), len(drafts)) - 1]
        if text:
            (Path(cwd) / "work" / "x.md").write_text(text)
        if remember:
            (Path(cwd) / "out" / run / "reply.json").write_text(json.dumps({"remember": remember}))
        out = json.dumps({"result": reply, "session_id": "s1", "total_cost_usd": 0.1})
        return subprocess.CompletedProcess(cmd, 0, stdout=out, stderr="")

    runner.seen = seen
    return runner


def click(slack, action_id, user="U1", which=-1, thread="100.1"):
    """The body Slack sends when someone presses a button on the bot's latest message with that button."""
    for kind, kw in reversed(slack.calls):
        for block in kw.get("blocks") or []:
            for el in block.get("elements") or []:
                if el.get("action_id", "").startswith(action_id):
                    return {"actions": [{"action_id": el["action_id"], "value": el.get("value", ""), "text": el["text"],
                                         "action_ts": "200.5"}],
                            "user": {"id": user}, "channel": {"id": "C1"}, "team": {"id": "T1"},
                            "message": {"ts": "998.1", "thread_ts": thread, "blocks": kw["blocks"]}}
    raise AssertionError(f"no button {action_id}")


def buttons(slack):
    out = []
    for kind, kw in slack.calls:
        for block in kw.get("blocks") or []:
            out += [el["text"]["text"] for el in block.get("elements") or [] if el.get("type") == "button"]
    return out


class FeedbackTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.home = Path(self.tmp.name).resolve()
        os.environ["NEATCONTENT_ALLOWED_USERS"] = "U1, U2"
        self.persona = self.home / "personas" / "U1"
        self.persona.mkdir(parents=True)
        (self.persona / "profile.json").write_text('{"name": "Asha", "status": "provisional"}')

    def tearDown(self):
        self.tmp.cleanup()

    def bot(self, runner):
        self.slack = FakeSlack()
        return app.Bot(self.slack, self.home, runner)

    def ask(self, bot, text="<@UBOT> x post about replay", ts="100.1", **more):
        bot.on_mention({**EVENT, "text": text, "ts": ts, "thread_ts": "100.1", **more})
        return bot.work_one()

    def test_a_draft_gets_three_buttons_and_chat_gets_none(self):
        bot = self.bot(writer(["first"]))
        self.ask(bot)
        self.assertEqual(buttons(self.slack), ["Approve", "👍 Like", "👎 Dislike", "Give feedback", "Teach it my voice"])
        bot = self.bot(writer([""], reply="Morning! What are we writing today?"))
        self.ask(bot, ts="300.1", thread_ts="300.1")  # its own thread: no draft of its own
        self.assertEqual(buttons(self.slack), [])

    def test_approve_is_recorded_and_the_buttons_go(self):
        bot = self.bot(writer(["first"]))
        self.ask(bot)
        bot.on_feedback(click(self.slack, feedback.APPROVE))
        events = bot.store.events("C1", "100.1")
        self.assertEqual([(e["user"], e["verdict"]) for e in events], [("U1", "approve")])
        update = [kw for kind, kw in self.slack.calls if kind == "update"][-1]
        self.assertNotIn("actions", [b["type"] for b in update["blocks"]])
        self.assertIn("Approved by Asha", json.dumps(update["blocks"]))
        self.assertEqual(list((self.persona / "contrast").glob("*/*.md")), [])  # nothing changed: nothing to learn

    def approve_rewrite(self):
        bot = self.bot(writer(["We are excited to ship replay!", "replay is out. go break something"]))
        self.ask(bot)
        self.ask(bot, text="<@UBOT> less corporate, i never say excited", ts="100.2")
        bot.on_feedback(click(self.slack, feedback.APPROVE))
        return bot

    @patch.dict(os.environ, NEATCONTENT_ENGINE="1")
    def test_approval_alone_does_not_add_an_edit_to_the_voice(self):
        bot = self.approve_rewrite()
        self.assertEqual(list((self.persona / "contrast").glob("*/*.md")), [])
        self.assertNotIn("replay is out", voice.show(self.persona, "x"))
        self.assertFalse(bot.store.rows("select id from voice_reviews where status='saved'"))

    @patch.dict(os.environ, NEATCONTENT_ENGINE="0")
    def test_approval_after_changes_saves_a_contrast_pair(self):
        self.approve_rewrite()
        pair = list((self.persona / "contrast" / "x").glob("*.md"))
        self.assertEqual(len(pair), 1)
        text = pair[0].read_text()
        for part in ("We are excited to ship replay!", "replay is out. go break something", "i never say excited"):
            self.assertIn(part, text)
        self.assertIn("replay is out", voice.show(self.persona, "x"))  # the next draft sees the difference

    def test_not_right_asks_one_question_and_a_reason_starts_a_new_round(self):
        bot = self.bot(writer(["first", "second"]))
        self.ask(bot)
        bot.on_feedback(click(self.slack, feedback.BAD))
        self.assertEqual(bot.queue.qsize(), 0)  # a question first, no guessing
        self.assertIn("Doesn't sound like me", buttons(self.slack))
        bot.on_feedback(click(self.slack, feedback.WHY))  # the last reason button
        self.assertEqual(bot.queue.qsize(), 1)
        bot.work_one()
        self.assertIn("feedback on the last draft", bot.runner.seen[-1][bot.runner.seen[-1].index("-p") + 1])
        self.assertEqual([e["verdict"] for e in bot.store.events("C1", "100.1")], ["not_right", "why"])

    def test_revise_asks_what_to_change_and_waits_for_the_reply(self):
        bot = self.bot(writer(["first"]))
        self.ask(bot)
        bot.on_feedback(click(self.slack, feedback.REVISE))
        self.assertEqual(bot.queue.qsize(), 0)
        self.assertIn("What should change", [kw["text"] for kind, kw in self.slack.calls if kind == "post"][-1])

    def test_a_stated_rule_is_saved_only_after_the_person_confirms(self):
        bot = self.bot(writer(["first"], remember=["I never use emojis"]))
        self.ask(bot)
        self.assertEqual((self.persona / "rules.md").exists() and (self.persona / "rules.md").read_text().strip(), False)
        self.assertIn("Remember", buttons(self.slack))
        bot.on_feedback(click(self.slack, feedback.RULE_SAVE, user="U2"))  # someone else cannot set my rules
        self.assertEqual(bot.store.rules("U1"), [])
        bot.on_feedback(click(self.slack, feedback.RULE_SAVE))
        self.assertIn("I never use emojis", (self.persona / "rules.md").read_text())
        self.assertIn("I never use emojis", voice.show(self.persona, "x"))
        person = lint.load(self.persona / "lint.json")
        self.assertEqual([f["id"] for f in lint.check("ship it \U0001F680", "x", {}, person)], ["no-emoji"])
        self.assertIn("I never use emojis", (self.persona / "CHANGELOG.md").read_text())

    def test_undo_removes_the_rule_everywhere(self):
        bot = self.bot(writer(["first"], remember=["I never use emojis"]))
        self.ask(bot)
        bot.on_feedback(click(self.slack, feedback.RULE_SAVE))
        bot.on_feedback(click(self.slack, feedback.RULE_UNDO))
        self.assertNotIn("I never use emojis", (self.persona / "rules.md").read_text())
        self.assertEqual(lint.check("ship it \U0001F680", "x", {}, lint.load(self.persona / "lint.json")), [])
        self.assertIn("Removed", (self.persona / "CHANGELOG.md").read_text())
        self.assertEqual(bot.store.rules("U1"), [])

    def test_a_rule_for_someone_without_a_voice_folder_creates_one(self):
        bot = self.bot(writer(["first"], remember=["No hashtags, ever"]))
        self.ask(bot, user="U2")
        bot.on_feedback(click(self.slack, feedback.RULE_SAVE, user="U2"))
        folder = jobs.persona_dir(self.home, "U2")
        self.assertIsNotNone(folder)
        self.assertIn("No hashtags, ever", voice.show(folder, "x"))

    def test_saying_no_saves_nothing(self):
        bot = self.bot(writer(["first"], remember=["I never use emojis"]))
        self.ask(bot)
        bot.on_feedback(click(self.slack, feedback.RULE_SKIP))
        self.assertEqual(bot.store.rules("U1"), [])
        self.assertIn("Not saved", json.dumps([kw for kind, kw in self.slack.calls if kind == "update"][-1]))


if __name__ == "__main__":
    unittest.main()

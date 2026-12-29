"""Private, opt-in discovery through the one bot. No real Slack or network."""

import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from neatcontent import learn
from neatcontent import suggestions as s
from tests.test_feedback import FakeSlack, app, click, writer

NOW = 1798534800  # override local hours in tests
POST = "Share post: https://x.com/owner/status/123?ref=home | Debugging retry failures in a queue"


class Suggestions(unittest.TestCase):
    def setUp(self):
        env = patch.dict(
            os.environ, NEATCONTENT_ENGINE="1", NEATCONTENT_SUGGESTIONS="1", NEATCONTENT_ALLOWED_USERS="U1,U2,U3"
        )
        env.start()
        self.addCleanup(env.stop)
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.slack = FakeSlack()
        self.bot = app.Bot(self.slack, Path(tmp.name), writer(["Does the request ID change?"]))
        # Keep the real recipient policy, caps and routing parser. Only the model is a fixture.
        decision = json.dumps({"action": "reply", "reason": "question"})
        self.bot.router = Mock(return_value=subprocess.CompletedProcess([], 0, json.dumps({"result": decision})))
        self.t = NOW
        clock = patch.object(s, "now", side_effect=lambda: self.t)
        clock.start()
        self.addCleanup(clock.stop)
        self.i = 0

    def send(self, user, text, channel="D1"):
        self.i += 1
        self.bot.on_mention({"channel": channel, "ts": f"100.{self.i}", "user": user, "text": text})

    def press(self, user, aid):
        body = click(self.slack, aid, user=user)
        body["channel"]["id"] = "D1"
        learn.on_press(self.bot, body)
        return body

    def publish(self):
        self.send("U1", POST)
        self.press("U1", s.SHARE)

    def cards(self):
        return [kw for typ, kw in self.slack.calls if typ == "post" and s.DRAFT in str(kw)]

    def test_only_matching_recipient_and_their_own_voice(self):
        self.send("U1", "Follow topics: retry")
        self.send("U2", "Follow topics: retry, evals")
        self.send("U3", "Follow topics: sales")
        self.send("U1", POST)
        s.tick(self.bot, awake=True)
        self.assertFalse(self.cards())
        self.press("U2", s.SHARE)
        s.tick(self.bot, awake=True)
        self.assertFalse(self.cards())
        self.press("U1", s.SHARE)
        for _ in range(3):
            s.tick(self.bot, awake=True)
        self.assertEqual([c["channel"] for c in self.cards()], ["U2"])
        self.assertNotIn("?ref=", str(self.cards()))
        if os.getenv("NEATCONTENT_ROUTER") == "1":
            self.bot.router.assert_called_once()
            self.assertIn("Suggested · Reply", str(self.cards()))
        else:
            self.bot.router.assert_not_called()
        self.assertTrue(self.bot.queue.empty())
        self.press("U3", s.DRAFT)
        self.assertTrue(self.bot.queue.empty())
        action = self.press("U2", s.DRAFT)
        learn.on_press(self.bot, action)
        self.assertEqual(self.bot.queue.qsize(), 1)
        job = self.bot.queue.queue[0]
        self.assertEqual(job.user, "U2")
        self.assertIn("reply", job.text)
        self.assertIn("retry failures", job.text)
        self.assertTrue(self.bot.work_one().ok)

    def test_mute_invalidates_buttons_and_stops_delivery(self):
        self.send("U2", "Follow topics: retry")
        self.publish()
        s.tick(self.bot, awake=True)
        card = click(self.slack, s.DRAFT, user="U2")
        card["channel"]["id"] = "D1"
        self.press("U2", s.MUTE)
        learn.on_press(self.bot, card)
        self.assertTrue(self.bot.queue.empty())
        self.assertFalse(self.bot.store.rows("select * from interests"))
        self.t += 90000
        self.publish()
        s.tick(self.bot, awake=True)
        self.assertEqual(len(self.cards()), 1)

    def test_no_delivery_outside_hours_repeated_or_stale(self):
        self.send("U2", "Follow topics: retry")
        self.publish()
        s.tick(self.bot, awake=False)
        self.assertFalse(self.cards())
        s.tick(self.bot, awake=True)
        self.t += 90000
        self.send("U1", POST.replace("x.com", "twitter.com"))
        self.press("U1", s.SHARE)
        s.tick(self.bot, awake=True)
        self.assertEqual(len(self.cards()), 1)
        self.t += 8 * 86400
        self.press("U2", s.DRAFT)
        self.assertTrue(self.bot.queue.empty())

    def test_untrusted_links_and_channel_text_never_broadcast(self):
        self.send("U2", "Follow topics: retry")
        self.send("U1", POST, "C1")
        self.send("U1", POST.replace("x.com", "x.com.invalid"))
        self.send("U1", POST + " <@U2>")
        s.tick(self.bot, awake=True)
        self.assertNotIn(s.SHARE, str(self.slack.calls))
        self.assertTrue(self.bot.queue.empty())

    def test_only_fresh_high_scoring_scout_stories(self):
        self.send("U2", "Follow topics: caching")
        item = {"id": "hn:556", "title": "Caching for inference", "created": NOW - 300, "heat": 7.1}
        s.ingest(
            self.bot,
            [
                item,
                dict(item, id="hn:557", heat=2),
                dict(item, id="hn:558", created=NOW - 999999),
                dict(item, id="hn:abc"),
                dict(item, id="hn:559", title="<!channel> caching"),
            ],
        )
        self.assertEqual(len(self.bot.store.rows("select * from stories")), 1)
        s.tick(self.bot, awake=True)
        self.assertIn("https://news.ycombinator.com/item?id=556", str(self.cards()))
        self.press("U2", s.DRAFT)
        self.assertIn("Hacker News", self.bot.queue.queue[0].text)

    def test_caps_and_forget(self):
        self.send("U2", "Follow topics: retry")
        for day in range(3):
            for i in range(2):
                self.send("U1", POST.replace("123", str(100 + day * 2 + i)))
                self.press("U1", s.SHARE)
                s.tick(self.bot, awake=True)
            self.t += 86401
        self.assertEqual(len(self.cards()), 2)
        learn.forget(self.bot, "U2")
        self.assertFalse(self.bot.store.rows("select * from interests"))
        self.assertFalse(self.bot.store.rows("select * from suggestions"))

    def test_cancel_invalidates_unopened_draft_and_expiry_discards_text(self):
        self.send("U2", "Follow topics: retry")
        self.publish()
        s.tick(self.bot, awake=True)
        self.send("U1", "Withdraw post: https://x.com/owner/status/123")
        self.press("U2", s.DRAFT)
        self.assertTrue(self.bot.queue.empty())
        self.assertNotIn("Debugging", str(self.bot.store.rows("select title from stories")))
        self.send("U1", POST.replace("123", "456"))
        self.t += 3 * 86400
        s.tick(self.bot, awake=False)
        self.assertNotIn("Debugging", str(self.bot.store.rows("select title from stories")))

    def test_revoke_before_click_and_replacement_interests(self):
        self.send("U2", "Follow topics: retry")
        self.publish()
        s.tick(self.bot, awake=True)
        with patch.dict(os.environ, NEATCONTENT_ALLOWED_USERS="U2"):
            self.press("U2", s.DRAFT)
        self.assertTrue(self.bot.queue.empty())
        self.send("U2", "Follow topics: sales")
        self.press("U2", s.DRAFT)
        self.assertTrue(self.bot.queue.empty())

    def test_ignored_deliveries_are_not_retried_after_restart(self):
        self.send("U2", "Follow topics: retry")
        self.publish()
        with patch.object(self.slack, "chat_postMessage", side_effect=TimeoutError):
            s.tick(self.bot, awake=True)
        restarted = app.Bot(self.slack, self.bot.home)
        s.tick(restarted, awake=True)
        self.assertFalse(self.cards())

    def test_disabled_does_not_offer_suggestions(self):
        self.send("U2", "Follow topics: retry")
        self.publish()
        with patch.dict(os.environ, NEATCONTENT_SUGGESTIONS="0"):
            s.tick(self.bot, awake=True)
        self.assertFalse(self.cards())

from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch

from neatcontent import prepared
from neatcontent.prepared_slack import Thread, action


class PreparedTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        self.client = Mock()
        self.client.chat_postMessage.return_value = {"ts": "1900000000.000002"}
        self.client.files_upload_v2.return_value = {"files": [{"id": "FABC123"}]}
        self.ts = "1900000000.000001"
        self.args = (self.client, self.folder, "C123", self.ts, "U123")
        self.thread = Thread(*self.args)
        self.prompt = "@neat-content We’re launching neatlogs. Show what happens behind the scenes. Make it funny."

    def say(self, n, text, **kw):
        self.thread.accept({"user": "U123", "ts": f"1900000000.{n:06}", "thread_ts": self.ts,
                            "text": text, **kw})

    def test_owner_only_and_no_approval_by_accident(self):
        self.say(1, self.prompt, user="U456")
        self.say(1, self.prompt, bot_id="B01")
        self.say(1, self.prompt, thread_ts="1800000000.000001")
        self.client.chat_postMessage.assert_not_called()
        self.say(1, self.prompt + " *Sent using* <@U456>")
        self.say(2, "Make it")
        self.assertEqual(self.thread.state["stage"], "asked")
        self.assertIsNone(action("planned", "don't make it"))
        self.assertIsNone(action("planned", "make it /tmp/path"))
        self.client.files_upload_v2.assert_not_called()

    @patch("neatcontent.prepared.storyboard")
    @patch("neatcontent.prepared.render")
    def test_both_versions_and_replayed_events(self, render, storyboard):
        render.return_value = self.folder / "video.mp4"
        for n, text in enumerate([self.prompt, "Go inside.", "Make it", "bhai paras ko ab rukne de"], 1):
            self.say(n, text)
            self.thread = Thread(*self.args)
            self.say(n, text)
        self.assertEqual([call.args[1] for call in render.call_args_list], ["running", "break"])
        self.assertEqual(self.client.files_upload_v2.call_count, 3)
        for call in self.client.files_upload_v2.call_args_list:
            self.assertEqual((call.kwargs["channel"], call.kwargs["thread_ts"]), ("C123", self.ts))
        self.assertEqual(self.thread.state["files"], ["FABC123", "FABC123"])

    @patch("neatcontent.prepared.storyboard")
    def test_change_and_duplicate(self, storyboard):
        self.say(1, self.prompt)
        self.say(2, "Go inside")
        self.say(3, "Change")
        self.say(3, "Change")
        self.assertEqual(self.thread.state["ending"], "break")
        self.assertEqual(self.thread.state["stage"], "planned")

    @patch("neatcontent.prepared.render")
    def test_uncertain_upload_does_not_resend(self, render):
        render.return_value = self.folder / "video.mp4"
        self.thread.save(stage="planned")
        self.client.files_upload_v2.side_effect = TimeoutError()
        with self.assertRaises(TimeoutError):
            self.say(4, "Make it")
        with self.assertRaisesRegex(RuntimeError, "interrupted"):
            Thread(*self.args).run(1)
        self.client.files_upload_v2.assert_called_once()

    def test_cuts(self):
        self.assertEqual(prepared.frames("running"), 24*104)
        self.assertEqual(prepared.frames("break"), 24*104+136)
        with self.assertRaises(KeyError):
            prepared.render(self.folder, "../../evil")
        with self.assertRaises(ValueError):
            prepared.render(self.folder, "running")
        cue = "1\nfirst\n\n2\nlast\nStill loading!"
        self.assertEqual(prepared.captions(cue, "running"), cue)
        alt = prepared.captions(cue, "break")
        self.assertIn("Thank you, bhai.", alt)
        self.assertNotIn("Still loading!", alt)

    @patch("neatcontent.prepared_slack.time.sleep")
    @patch("neatcontent.prepared_slack.time.time", return_value=1900000000)
    def test_watch_only_new_top_level_brief_from_owner(self, now, sleep):
        from neatcontent.prepared_slack import watch
        msg = {"user": "U123", "text": self.prompt, "ts": "1900000000.000004"}
        self.client.conversations_history.side_effect = [
            {"messages": [dict(msg, ts=self.ts, user="U456"),
                          dict(msg, ts="1899999999.000001")]},
            {"messages": [dict(msg, ts="1900000000.000005"), msg,
                          dict(msg, ts="1900000000.000003", thread_ts=self.ts),
                          dict(msg, ts="1900000000.000002", bot_id="B01")]}]
        self.assertEqual(watch(self.client, "C123", "U123", 1), msg["ts"])
        self.client.conversations_history.assert_called_with(channel="C123", oldest=self.ts, limit=100)
        self.client.chat_postMessage.assert_not_called()

    def test_wrong_launch_thread(self):
        self.client.conversations_replies.return_value = {
            "messages": [{"ts": self.ts, "user": "U456", "text": self.prompt}]}
        with self.assertRaisesRegex(ValueError, "launch thread"):
            self.thread.run(1)
        self.client.chat_postMessage.assert_not_called()

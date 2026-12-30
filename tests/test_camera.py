"""The Camera: only our steps, only our site, nothing that changes anything; the clip or a plain reason comes back."""
import base64
import importlib.util
import io
import json
import os
import subprocess
import urllib.error
from pathlib import Path
from unittest import TestCase, mock

from neatcontent import app, camera, crew, jobs
from tests.test_film import FilmTests as Base

spec = importlib.util.spec_from_file_location("camera_service", Path(__file__).resolve().parents[1] / "camera" / "camera.py")
service = importlib.util.module_from_spec(spec)
spec.loader.exec_module(service)
ENV = {"NEATCONTENT_CAMERA_URL": "https://cam.example/?a37_token=x", "NEATCONTENT_CAMERA_SECRET": "s" * 40}


class ServiceTests(TestCase):
    def test_a_sleeping_camera_gets_time_to_wake_and_is_asked_once(self):
        calls, answers = [], [TimeoutError("The read operation timed out"), urllib.error.HTTPError("u", 503, "waking", {}, None), urllib.error.HTTPError("u", 404, "no page", {}, None)]
        def opened(req, timeout):
            calls.append(req.full_url)
            if answers:
                raise answers.pop(0)
            return io.BytesIO(b"{}")
        with mock.patch.dict(os.environ, {"NEATCONTENT_CAMERA_URL": "https://cam.example/?pass=1", "NEATCONTENT_CAMERA_SECRET": "s"}), mock.patch.object(camera.time, "sleep"):
            line = camera.Line()
            line.open = opened
            self.assertEqual(line.call("/run", {}), b"{}")
            self.assertEqual(calls, ["https://cam.example/?pass=1"] * 3 + ["https://cam.example/run"])
            line = camera.Line()
            line.open = mock.Mock(side_effect=urllib.error.HTTPError("u", 403, "no", {}, None))
            with self.assertRaises(urllib.error.HTTPError):  # a closed door stays closed
                line.call("/run", {})
            self.assertEqual(line.open.call_count, 1)

    def test_only_our_steps_on_our_site(self):
        good = service.check([{"open": "/alerts"}, {"click": "New alert", "unsure": True}, {"type": "refund", "into": "Search"}, {"pause": 99}, {"click_row": 1}])
        self.assertEqual(good[0]["value"], "https://dev.neatlogs.com/alerts")
        self.assertEqual((good[1]["unsure"], good[3]["value"]), (True, 8))
        for bad in ([{"open": "https://app.neatlogs.com/alerts"}], [{"open": "//evil.example/x"}], [{"open": "http://dev.neatlogs.com/"}], [{"open": "https://dev.neatlogs.com@evil.example/"}],
                    [{"open": "/api/auth/signout"}], [{"open": "javascript:alert(1)"}], [{"eval": "1"}], [{"click": "x", "script": "y"}], [{"click": 3}], [{"press": "Meta+Q"}],
                    [{"click_row": True}], [], "x", [{"pause": 1}] * 99):
            with self.assertRaises(service.Stop, msg=str(bad)):
                service.check(bad)

    def test_words_and_requests_that_change_something_are_refused(self):
        for no in ("Delete", "Invite member", "Send test", "Disconnect Slack", "Upgrade plan", "Start experiment", "Archive", "Sign out", "Save changes"):
            self.assertTrue(service.RISKY.search(no), no)
        for yes in ("New alert", "Continue", "All", "Traces", "Schedules", "Metric threshold", "Create detection", "Suggested", "Paths", "Payload"):
            self.assertFalse(service.RISKY.search(yes), yes)
        for no in ("/api/org/members", "/api/billing/checkout", "/api/invitations", "/api/x/delete", "/api/auth/signout"):
            self.assertTrue(service.NEVER.search(no), no)
        self.assertFalse(service.NEVER.search("/api/traces/search"))


class FakeLine:
    """The camera machine, without one."""
    answers: list = []
    sent: list = []

    def do(self, body, limit=0):
        FakeLine.sent.append(body)
        doc = FakeLine.answers.pop(0) if FakeLine.answers else {"ok": True, "take": "t1", "at": len(body.get("steps") or []), "seconds": 9.0}
        if isinstance(doc, Exception):
            raise doc
        return {"take": "t1", **({"film": "/film/t1"} if body.get("finish") else {}), **doc}

    def call(self, path, body=None, limit=0):
        return b"clip"


def agent(*docs):
    docs = list(docs)
    def runner(cmd, **kw):
        runner.prompts.append(cmd[cmd.index("-p") + 1])
        return subprocess.CompletedProcess(cmd, 0, stdout=json.dumps({"result": json.dumps(docs.pop(0)) if docs else "Hello", "session_id": "s"}), stderr="")
    runner.prompts = []
    return runner


GO = {"steps": [{"open": "/alerts"}, {"pause": 2}], "say": "Every alert that fired."}


@mock.patch.dict(os.environ, ENV)
@mock.patch.object(camera, "Line", FakeLine)
class CameraTests(Base):
    def setUp(self):
        super().setUp()
        FakeLine.answers, FakeLine.sent = [], []

    def say(self, text, *docs, ts="100.1"):
        self.bot = getattr(self, "bot", None) or app.Bot(self.slack, self.home)
        self.bot.runner = agent(*docs)
        self.bot.on_mention({"channel": "C1", "user": "U1", "ts": ts, "thread_ts": "100.1", "text": "<@UBOT> " + text})
        return self.bot.work_one()

    def test_every_recipe_uses_only_steps_and_projects_the_guide_explains(self):
        import re
        guide = (jobs.PACK / "camera.md").read_text()
        rows = guide.split("## The steps")[1].split("\n## ")[0]
        steps = {k for row in re.findall(r"^    (\{[^{}]*\})(?: |$)", rows, re.M) for k in json.loads(row)}
        self.assertIn("project", steps)
        names = []
        for page in (jobs.PACK / "product").glob("*.md"):
            for block in re.findall(r"## Record it.*?```json\n(.*?)\n```", page.read_text(), re.S):
                for r in json.loads(block):
                    names.append(r["name"])
                    for s in r["steps"]:
                        self.assertLessEqual(set(s) - {"unsure", "into"}, steps, r["name"])
                        if "project" in s:
                            self.assertIn(f"`{s['project']}`", guide)
        self.assertGreater(len(names), 30)
        self.assertEqual(len(names), len(set(names)))

    def test_record_it_gives_a_clip_and_no_script(self):
        out = self.say("record how alerts work", GO, {"finish": True, "say": "Every alert that fired, with its reason."})
        self.assertTrue(out.ok)
        self.assertEqual(out.files[0].read_bytes(), b"clip")
        self.assertIn("Every alert that fired, with its reason. 9 seconds.", out.reply)
        self.assertEqual([b.get("finish") for b in FakeLine.sent], [None, "show"])
        self.assertFalse(list(self.home.glob("films/*/plan-*.json")))

    def test_two_recordings_take_turns_and_the_second_says_it_waits(self):
        import threading
        import time
        self.bot = app.Bot(self.slack, self.home, agent(GO, {"finish": True}))
        job, said, got = jobs.Job(channel="C1", thread="100.1", user="U1", text="record alerts"), [], []
        camera.ONE.acquire()  # somebody else is recording
        try:
            second = threading.Thread(target=lambda: got.append(camera.take(self.bot, job, "alerts", self.home / "cam", "show", note=said.append)), daemon=True)
            second.start()
            end = time.time() + 5
            while not said and time.time() < end:
                time.sleep(0.01)
            self.assertEqual(said, ["Wait for the Camera to finish another recording"])
            self.assertEqual(FakeLine.sent, [])
        finally:
            camera.ONE.release()
        second.join(10)
        self.assertEqual(got[0]["file"].read_bytes(), b"clip")
        self.assertFalse(camera.ONE.locked())

    def test_a_wrong_way_is_not_in_the_film(self):
        shot = base64.b64encode(b"jpg").decode()
        FakeLine.answers = [{"ok": False, "why": "I cannot find “New alert”.", "at": 1, "take": "t1", "views": [{"step": {"open": "/alerts"}, "at": 1, "shot": shot}], "page": {"url": "/alerts", "seen": ["button: Create monitor"]}}]
        out = self.say("record how to make an alert", GO, {"restart": True, "steps": [{"open": "/alerts"}, {"click": "Create monitor"}]}, {"finish": True})
        self.assertTrue(out.ok)
        self.assertEqual([bool(b.get("drop")) for b in FakeLine.sent], [False, True, False, False])
        self.assertEqual(FakeLine.sent[2]["take"], "")
        self.assertIn("button: Create monitor", self.bot.runner.prompts[1])
        self.assertIn("turn-1-01.jpg", self.bot.runner.prompts[1])

    def test_what_we_do_not_have_is_said(self):
        out = self.say("record the mobile app", {"stop": "We have no mobile app."})
        self.assertEqual((out.ok, out.reply, out.files), (False, "We have no mobile app.", []))
        self.assertEqual(FakeLine.sent, [])

    def test_signed_out_is_said_once_and_plainly(self):
        FakeLine.answers = [camera.Trouble(camera.SIGNED_OUT)]
        self.assertEqual(self.say("record alerts", GO).reply, camera.SIGNED_OUT)

    def test_a_long_message_ends_with_a_whole_sentence(self):
        self.assertEqual(camera.whole("It shows the list. Then the types. " + "More " * 90 + ".", 260), "It shows the list. Then the types.")
        self.assertEqual(camera.whole("Version 4.2 is here", 260), "Version 4.2 is here")

    def test_who_goes_to_the_camera(self):
        job = lambda t: jobs.Job(channel="C9", thread="9.9", user="U1", text=t)
        for yes in ("record how alerts work", "take a screenshot of incidents", "can you screen record the traces page", "make a recording of the new experiment page", "Record a video of how detections work"):
            self.assertTrue(camera.wanted(self.home, job(yes)), yes)
        for no in ("make a 30 second film about alerts", "write a post about our record week", "record alerts and make a launch reel from it", "make a 20 second walkthrough of alerts, record the real screens", "write an X post", "how do alerts work?"):
            self.assertFalse(camera.wanted(self.home, job(no)), no)
        with mock.patch.dict(os.environ, {"NEATCONTENT_CAMERA_URL": ""}):
            self.assertFalse(camera.wanted(self.home, job("record how alerts work")))

    def test_thanks_in_a_camera_thread_is_answered_as_always(self):
        self.say("record how alerts work", GO, {"finish": True})
        out = self.say("thanks, that is great", {"pass": True}, ts="100.2")
        self.assertEqual(out.files, [])
        self.assertIn("Hello", out.reply)

    def test_the_scout_asks_the_camera_and_the_writer_hears_of_it(self):
        with mock.patch.object(camera.edit, "contact_sheet"), mock.patch.dict(os.environ, {"NEATCONTENT_HOOKS": "0"}):  # as after the pick of an opening
            self.say("make a film about alerts", {"facts": [{"fact": "Alerts go to Slack", "page": "company.md"}], "screens": [], "web": [{"fact": "People skip ads", "link": "https://x.example/a"}, {"fact": "bad", "link": "file:///etc/passwd"}],
                                                   "record": [{"name": "New alert", "goal": "Show the alert types"}]}, GO, {"finish": True, "say": "The five types."})
        folder = jobs.thread_dir(jobs.Job(channel="C1", thread="100.1", user="U1", text=""), self.home)
        self.assertEqual((folder / "inputs" / "camera-new-alert.mp4").read_bytes(), b"clip")
        writer = self.bot.runner.prompts[-1]
        self.assertIn("inputs/camera-new-alert.mp4", writer)
        self.assertIn("People skip ads (https://x.example/a)", writer)
        self.assertNotIn("/etc/passwd", writer)
        self.assertEqual(FakeLine.sent[-1]["finish"], "full")

    def test_a_recording_that_failed_is_tried_again_with_the_next_message(self):
        ask, job = {"name": "New alert", "goal": "Show the alert types"}, jobs.Job(channel="C1", thread="100.1", user="U1", text="")
        self.bot = app.Bot(self.slack, self.home)
        folder = jobs.thread_dir(job, self.home)
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "scout.json").write_text(json.dumps({"facts": [], "record": [ask]}))
        with mock.patch.object(camera, "take", side_effect=camera.Trouble("The camera did not answer.")):
            said = camera.for_film(self.bot, job, crew.recordings(job, self.home), None)
        self.assertIn("Not recorded: Show the alert types", said)
        self.assertIn("tried again", said)
        self.assertEqual(crew.recordings(job, self.home), [ask])
        self.assertEqual(crew.recordings(job, self.home), [])  # once per message, not for ever

    def test_only_the_scout_may_search_the_web(self):
        seen = []
        crew.run("scout", "x", self.home / "box", jobs.Job(channel="C1", thread="1.1", user="U1", text="x"), self.home, 5, runner=lambda cmd, **k: seen.append(cmd), web=True)
        crew.run("judge", "x", self.home / "box", jobs.Job(channel="C1", thread="1.1", user="U1", text="x"), self.home, 5, runner=lambda cmd, **k: seen.append(cmd))
        self.assertIn("--allowedTools=WebSearch", seen[0])
        self.assertFalse([p for p in seen[1] if "WebSearch" in p])
        self.assertNotIn("WebSearch", jobs.TOOLS)


del Base

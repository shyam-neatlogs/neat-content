import json
import os
import subprocess
import time
import sys
import tempfile
import threading
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
os.environ["NEATCONTENT_SKILL"] = "/nonexistent"

from neatcontent import app, choices, jobs  # noqa: E402


class FakeSlack:
    def __init__(self):
        self.calls = []

    def chat_postMessage(self, **kw):
        self.calls.append(("post", kw))

    def reactions_add(self, **kw):
        self.calls.append(("react", kw))

    def files_upload_v2(self, **kw):
        self.calls.append(("upload", kw))

    def reactions_remove(self, **kw):
        self.calls.append(("unreact", kw))

    thread = []
    fail_stream = False

    def api_call(self, method, json=None):
        self.calls.append(("api", {"method": method, **(json or {})}))
        if method.startswith("chat.") and self.fail_stream:
            raise RuntimeError("not_allowed")
        return {"ok": True, "ts": "999.1"}

    def chat_update(self, **kw):
        self.calls.append(("update", kw))

    def chat_postMessage(self, **kw):
        self.calls.append(("post", kw))
        return {"ts": "998.1"}

    def conversations_replies(self, **kw):
        return {"messages": self.thread, "response_metadata": {}}

    def users_info(self, user):
        return {"user": {"profile": {"display_name": {"U1": "Asha", "U2": "Niketan"}.get(user, user)}}}


def fake_claude(png=True, cost=0.42, rc=0, session="sess-1", is_error=False):
    seen = []

    def runner(cmd, cwd, **kw):
        seen.append((cmd, Path(cwd)))
        prompt = cmd[cmd.index("-p") + 1]
        run = prompt.split("./out/")[1].split("/")[0]
        if png:
            (Path(cwd) / "out" / run / "board.png").write_bytes(b"\x89PNG fake")
            (Path(cwd) / "out" / run / "design.facet").write_bytes(b"facet")
        out = json.dumps({"result": "Drew a 2x2 of button states.", "session_id": session,
                          "total_cost_usd": cost, "is_error": is_error})
        return subprocess.CompletedProcess(cmd, rc, stdout="warning line\n" + out, stderr="")

    runner.seen = seen
    return runner


EVENT = {"user": "U1", "channel": "C1", "ts": "100.1", "text": "<@UBOT> draw a 2x2 of button states"}


class BotTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.home = Path(self.tmp.name)
        os.environ["NEATCONTENT_ALLOWED_USERS"] = "U1, U2"

    def tearDown(self):
        self.tmp.cleanup()

    def test_mention_to_png_in_thread(self):
        slack, runner = FakeSlack(), fake_claude()
        bot = app.Bot(slack, self.home, runner)
        bot.on_mention(dict(EVENT))
        result = bot.work_one()
        self.assertTrue(result.ok)
        kinds = [c[0] for c in slack.calls]
        self.assertNotIn("react", kinds)  # no canned reactions when status works
        posts = [c[1] for c in slack.calls if c[0] == "post"]
        self.assertEqual(len(posts), 1)  # just the reply, no "Working on it"
        self.assertEqual(posts[0]["blocks"][0], {"type": "markdown", "text": "Drew a 2x2 of button states."})
        self.assertEqual(posts[0]["blocks"][1]["type"], "actions")
        statuses = [c[1]["status"] for c in slack.calls if c[0] == "api" and c[1]["method"] == "assistant.threads.setStatus"]
        self.assertEqual(statuses[0], "is thinking…")
        self.assertEqual(statuses[-1], "")
        upload = [c[1] for c in slack.calls if c[0] == "upload"][0]
        self.assertEqual(upload["thread_ts"], "100.1")
        self.assertNotIn("initial_comment", upload)
        self.assertEqual([f["filename"] for f in upload["file_uploads"]], ["board.png"])  # never the .facet
        cmd = runner.seen[0][0]
        self.assertIn("draw a 2x2 of button states", cmd[cmd.index("-p") + 1])
        self.assertNotIn("<@UBOT>", cmd[cmd.index("-p") + 1])
        self.assertNotIn("--resume", cmd)
        log = json.loads((self.home / "jobs.jsonl").read_text().splitlines()[0])
        self.assertEqual(log["cost_usd"], 0.42)
        self.assertNotIn("text", log)

    def test_follow_up_resumes_session_and_uploads_only_new_round(self):
        slack, runner = FakeSlack(), fake_claude()
        bot = app.Bot(slack, self.home, runner)
        bot.on_mention(dict(EVENT))
        bot.work_one()
        bot.on_mention({**EVENT, "ts": "100.2", "thread_ts": "100.1", "text": "<@UBOT> darker primary"})
        bot.work_one()
        cmd, cwd = runner.seen[1]
        self.assertEqual(cmd[cmd.index("--resume") + 1], "sess-1")
        self.assertIn("./out/2/", cmd[cmd.index("-p") + 1])
        self.assertEqual(cwd, runner.seen[0][1])
        uploads = [c[1] for c in slack.calls if c[0] == "upload"]
        self.assertEqual(len(uploads[1]["file_uploads"]), 1)
        self.assertIn("/out/2/", uploads[1]["file_uploads"][0]["file"])

    def test_not_allowed_user_gets_refusal_and_no_job(self):
        slack = FakeSlack()
        bot = app.Bot(slack, self.home, fake_claude())
        os.environ["NEATCONTENT_ALLOWED_USERS"] = "U1"
        bot.on_mention({**EVENT, "user": "U9"})
        self.assertEqual(bot.queue.qsize(), 0)
        self.assertEqual(slack.calls[0][1]["text"], app.NOT_ALLOWED)
        os.environ["NEATCONTENT_ALLOWED_USERS"] = "U1, U2"

    def test_second_mention_while_busy_is_queued(self):
        slack = FakeSlack()
        bot = app.Bot(slack, self.home, fake_claude())
        bot.queue.size = 1
        bot.queue.running.append(jobs.Job(channel="C9", thread="9.9", user="U9", text="x"))
        bot.on_mention(dict(EVENT))
        bot.on_mention({**EVENT, "ts": "101.1"})
        posts = [c[1]["text"] for c in slack.calls if c[0] == "post"]
        self.assertEqual(posts, ["Queued. 1 ahead of this one.", "Queued. 2 ahead of this one."])
        self.assertEqual(bot.queue.qsize(), 2)

    def test_chat_reply_without_files_is_fine_and_failure_says_so(self):
        slack = FakeSlack()
        bot = app.Bot(slack, self.home, fake_claude(png=False))
        bot.on_mention({**EVENT, "text": "<@UBOT> hey"})
        result = bot.work_one()
        self.assertTrue(result.ok)
        posts = [c[1] for c in slack.calls if c[0] == "post"]
        self.assertEqual(len(posts), 1)
        self.assertNotIn("No PNG", posts[0]["text"])
        self.assertFalse([c for c in slack.calls if c[0] == "upload"])
        bot = app.Bot(slack, self.home, fake_claude(rc=1, is_error=True))
        bot.on_mention({**EVENT, "ts": "200.1"})
        self.assertFalse(bot.work_one().ok)

    def test_timeout_is_reported(self):
        def slow(cmd, cwd, **kw):
            raise subprocess.TimeoutExpired(cmd, 600)
        slack = FakeSlack()
        bot = app.Bot(slack, self.home, slow)
        bot.on_mention(dict(EVENT))
        result = bot.work_one()
        self.assertIn("longer than 10 minutes", result.reply)

    def test_empty_ask(self):
        slack = FakeSlack()
        bot = app.Bot(slack, self.home, fake_claude())
        bot.on_mention({**EVENT, "text": "<@UBOT>"})
        self.assertIn("Tell me what to write", bot.work_one().reply)

    def test_thread_dir_is_safe(self):
        job = jobs.Job(channel="../C1", thread="1/2", user="U1", text="x")
        self.assertEqual(jobs.thread_dir(job, self.home).parent, self.home / "jobs")


if __name__ == "__main__":
    unittest.main()


class ContextTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.home = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_anyone_by_default_and_star(self):
        for value in ("", "*"):
            os.environ["NEATCONTENT_ALLOWED_USERS"] = value
            self.assertTrue(app.may_ask("U999"))
        os.environ["NEATCONTENT_ALLOWED_USERS"] = "U1"
        self.assertFalse(app.may_ask("U999"))
        os.environ["NEATCONTENT_ALLOWED_USERS"] = ""

    def test_dm_is_a_request_but_bot_and_edits_are_not(self):
        slack = FakeSlack()
        bot = app.Bot(slack, self.home, fake_claude())
        bot.on_message({"channel_type": "im", "user": "U2", "channel": "D1", "ts": "5.1", "text": "draw a card"})
        bot.on_message({"channel_type": "im", "bot_id": "B1", "channel": "D1", "ts": "5.2", "text": "x"})
        bot.on_message({"channel_type": "im", "subtype": "message_changed", "channel": "D1", "ts": "5.3"})
        bot.on_message({"channel_type": "mpim", "user": "U2", "channel": "G1", "ts": "5.4", "text": "chatter"})
        self.assertEqual(bot.queue.qsize(), 1)

    def test_whole_thread_goes_into_the_prompt_with_attachments(self):
        os.environ["NEATCONTENT_ALLOWED_USERS"] = ""
        slack = FakeSlack()
        slack.thread = [
            {"ts": "100.1", "user": "U2", "text": "We need the empty state for experiments",
             "files": [{"id": "F1", "name": "today.png", "mimetype": "image/png", "size": 10,
                        "url_private_download": "https://files.slack.com/x"}]},
            {"ts": "100.2", "user": "U1", "text": "<@UBOT> make it calmer than today's"},
            {"ts": "100.3", "user": "U2", "text": "later message after the request"},
        ]
        runner = fake_claude()
        bot = app.Bot(slack, self.home, runner, token="xoxb-test")
        def fake_download(f, dest):
            path = dest / "F1-today.png"
            path.write_bytes(b"png")
            return path
        bot.download = fake_download
        bot.on_mention({"user": "U1", "channel": "C1", "ts": "100.2", "thread_ts": "100.1",
                        "text": "<@UBOT> make it calmer than today's"})
        bot.work_one()
        prompt = runner.seen[0][0][runner.seen[0][0].index("-p") + 1]
        self.assertIn("Niketan: We need the empty state for experiments", prompt)
        self.assertIn("F1-today.png", prompt)
        self.assertIn("Asha: @UBOT make it calmer", prompt)
        self.assertNotIn("later message", prompt)
        self.assertTrue((runner.seen[0][1] / "inputs" / "F1-today.png").exists())


class StreamTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.home = Path(self.tmp.name)
        os.environ["NEATCONTENT_ALLOWED_USERS"] = ""

    def tearDown(self):
        self.tmp.cleanup()

    def stepping_claude(self):
        def runner(cmd, cwd, env=None, **kw):
            prog = Path(env["NEATCONTENT_PROGRESS"])
            with open(prog, "a") as fh:
                base = {"macro": "Draw button states", "meso": "Build the board", "micro": "Build four cells", "id": 1}
                fh.write(json.dumps({**base, "event": "start", "tool": "facet build"}) + "\n")
                fh.write(json.dumps({**base, "event": "done", "tool": "facet build", "code": 0, "ms": 900,
                                     "note": "every key read"}) + "\n")
            prompt = cmd[cmd.index("-p") + 1]
            run = prompt.split("./out/")[1].split("/")[0]
            (Path(cwd) / "out" / run / "board.png").write_bytes(b"png")
            out = json.dumps({"result": "Drew it.", "session_id": "s", "total_cost_usd": 0.1, "is_error": False})
            return subprocess.CompletedProcess(cmd, 0, stdout=out, stderr="")
        return runner

    def test_native_plan_stream_then_reply_and_feedback(self):
        slack = FakeSlack()
        bot = app.Bot(slack, self.home, self.stepping_claude())
        bot.on_mention({**EVENT, "team": "T1"})
        self.assertTrue(bot.work_one().ok)
        methods = [c[1]["method"] for c in slack.calls if c[0] == "api"]
        self.assertIn("chat.startStream", methods)
        self.assertIn("chat.stopStream", methods)
        start = [c[1] for c in slack.calls if c[0] == "api" and c[1]["method"] == "chat.startStream"][0]
        self.assertEqual(start["task_display_mode"], "plan")
        self.assertEqual(start["recipient_team_id"], "T1")
        self.assertEqual(start["chunks"][0], {"type": "plan_update", "title": "Draw button states"})
        tasks = [ch for c in slack.calls if c[0] == "api" for ch in c[1].get("chunks", []) if ch["type"] == "task_update"]
        self.assertEqual(tasks[-1]["status"], "complete")
        self.assertEqual("".join(t.get("output", "") for t in tasks), "Build four cells\n"); self.assertEqual(tasks[-1]["title"], "Build the board")
        stop = [c[1] for c in slack.calls if c[0] == "api" and c[1]["method"] == "chat.stopStream"][0]
        self.assertEqual([e["text"]["text"] for e in stop["blocks"][0]["elements"]], ["Approve", "👍 Like", "👎 Dislike", "Give feedback", "Teach it my voice"])
        self.assertFalse([c for c in slack.calls if c[0] == "post"])  # reply went into the stream

    def test_falls_back_to_an_updated_message_when_streaming_is_refused(self):
        slack = FakeSlack()
        slack.fail_stream = True
        bot = app.Bot(slack, self.home, self.stepping_claude())
        bot.on_mention({**EVENT, "team": "T1"})
        self.assertTrue(bot.work_one().ok)
        posts = [c[1] for c in slack.calls if c[0] == "post"]
        self.assertIn("Draw button states", json.dumps(posts[0]["blocks"]))  # intent tree message
        self.assertEqual(posts[-1]["blocks"][0]["type"], "markdown")  # then the reply


class ChoiceTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.home = Path(self.tmp.name)
        os.environ["NEATCONTENT_ALLOWED_USERS"] = ""

    def tearDown(self):
        self.tmp.cleanup()

    def test_variants_become_image_cards_with_buttons_and_a_click_continues(self):
        def runner(cmd, cwd, env=None, **kw):
            prompt = cmd[cmd.index("-p") + 1]
            run = prompt.split("./out/")[1].split("/")[0]
            out = Path(cwd) / "out" / run
            (out / "a.png").write_bytes(b"a")
            (out / "b.png").write_bytes(b"b")
            (out / "reply.json").write_text(json.dumps({"question": "Which direction?", "choices": [
                {"label": "A · Quiet", "image": "a.png", "then": "Go with A and build the full screen"},
                {"label": "B · Paper", "image": "b.png", "then": "Go with B and build the full screen"}]}))
            res = json.dumps({"result": "Two directions.", "session_id": "s", "is_error": False})
            return subprocess.CompletedProcess(cmd, 0, stdout=res, stderr="")

        class Slack(FakeSlack):
            def files_upload_v2(self, **kw):
                self.calls.append(("upload", kw))
                return {"files": [{"name": "a.png", "id": "FA"}, {"name": "b.png", "id": "FB"}]}

        slack = Slack()
        bot = app.Bot(slack, self.home, runner)
        bot.on_mention(dict(EVENT))
        bot.work_one()
        upload = [c[1] for c in slack.calls if c[0] == "upload"][0]
        self.assertEqual(sorted(f["filename"] for f in upload["file_uploads"]), ["a.png", "b.png"])  # not reply.json
        decision = [c[1] for c in slack.calls if c[0] == "post"][-1]
        body = json.dumps(decision["blocks"], ensure_ascii=False)
        self.assertIn('"slack_file": {"id": "FA"}', body)
        self.assertIn("Go with B and build the full screen", body)
        # click "B · Paper" on the button row
        slack.calls.clear()
        row = [b for b in decision["blocks"] if b["type"] == "actions"][0]
        bot.on_choice({"user": {"id": "U1"}, "channel": {"id": "C1"}, "team": {"id": "T1"},
                       "message": {"ts": "300.1", "thread_ts": "100.1", "blocks": decision["blocks"]},
                       "actions": [{"action_id": "neatcontent_choice_row_1", "action_ts": "300.2",
                                    "block_id": row["block_id"], "text": {"type": "plain_text", "text": "B · Paper"},
                                    "value": "Go with B and build the full screen"}]})
        update = [c[1] for c in slack.calls if c[0] == "update"][0]
        self.assertIn("picked *B · Paper*", json.dumps(update["blocks"], ensure_ascii=False))
        self.assertNotIn('"actions"', json.dumps(update["blocks"]))
        job = bot.queue.get_nowait()
        self.assertEqual((job.thread, job.user), ("100.1", "U1"))
        self.assertIn("Go with B and build the full screen", job.text)


class RestartTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.home = Path(self.tmp.name)
        os.environ["NEATCONTENT_ALLOWED_USERS"] = ""

    def tearDown(self):
        self.tmp.cleanup()

    def test_a_job_cut_off_by_a_restart_is_picked_up_again(self):
        first = app.Bot(FakeSlack(), self.home, fake_claude())
        first.on_mention({**EVENT, "ts": "100.1"})
        first.on_mention({**EVENT, "ts": "100.2", "thread_ts": "100.1", "text": "<@UBOT> what happened?"})
        # the process dies here; a new one starts
        slack = FakeSlack()
        second = app.Bot(slack, self.home, fake_claude())
        self.assertEqual(second.resume(), 2)
        self.assertEqual(second.queue.get_nowait().ts, "100.1")  # oldest first
        posts = [c[1]["text"] for c in slack.calls if c[0] == "post"]
        self.assertTrue(all("restarted" in p for p in posts))
        second.queue.put(first.queue.get_nowait())
        second.work_one()
        self.assertEqual(second.resume(), 1)  # the finished one is forgotten

    def test_streams_use_our_team_when_the_event_has_none(self):
        slack = FakeSlack()
        bot = app.Bot(slack, self.home, fake_claude())
        bot.team = "TOURS"
        event = {k: v for k, v in EVENT.items() if k != "team"}
        bot.on_mention(event)
        self.assertEqual(bot.queue.queue[0].team, "TOURS")


class FollowTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.home = Path(self.tmp.name)
        os.environ["NEATCONTENT_ALLOWED_USERS"] = ""

    def tearDown(self):
        self.tmp.cleanup()

    def reply(self, text):
        def runner(cmd, cwd, env=None, **kw):
            res = json.dumps({"result": text, "session_id": "s", "is_error": False})
            return subprocess.CompletedProcess(cmd, 0, stdout=res, stderr="")
        return runner

    def test_untagged_reply_in_a_followed_thread_is_handled_quietly(self):
        slack = FakeSlack()
        bot = app.Bot(slack, self.home, self.reply("NOREPLY"))
        bot.me = "UBOT"
        # not followed yet: ignored
        bot.on_message({"channel": "C1", "channel_type": "channel", "ts": "101.1", "thread_ts": "100.1",
                        "user": "U2", "text": "2"})
        self.assertTrue(bot.queue.empty())
        bot.on_mention(dict(EVENT))  # a mention makes the bot follow the thread
        bot.settle(bot.queue.get_nowait())
        bot.queue.task_done()
        slack.calls.clear()
        bot.on_message({"type": "message", "channel": "C1", "channel_type": "channel", "ts": "102.1", "thread_ts": "100.1",
                        "user": "U2", "text": "lunch?"})
        job = bot.queue.queue[0]
        self.assertTrue(job.quiet)
        # a sign of life at once, and no message: it may not be for us
        self.assertEqual([c[1].get("status") or c[1].get("name") for c in slack.calls], ["is thinking…", "eyes"])
        bot.work_one()
        self.assertEqual([c[1]["status"] for c in slack.calls if c[0] == "api"][-1], "")  # nothing is left behind
        self.assertEqual([c[1]["timestamp"] for c in slack.calls if c[0] == "unreact"], ["102.1"])
        self.assertFalse([c for c in slack.calls if c[0] == "post"])  # NOREPLY: silence
        # a tagged reply is left to app_mention, top-level messages are ignored
        bot.on_message({"channel": "C1", "channel_type": "channel", "ts": "103.1", "thread_ts": "100.1",
                        "user": "U2", "text": "<@UBOT> 2"})
        bot.on_message({"channel": "C1", "channel_type": "channel", "ts": "104.1", "user": "U2", "text": "hi"})
        self.assertTrue(bot.queue.empty())

    def test_quiet_prompt_explains_noreply(self):
        self.assertIn("NOREPLY", jobs.build_prompt("2", 1, "", quiet=True))
        self.assertNotIn("NOREPLY", jobs.build_prompt("2", 1, ""))

    def test_choice_message_is_numbered_and_short(self):
        doc = {"choices": [{"label": "A · Stacked", "image": "a.png", "note": "long words", "then": "x"},
                           {"label": "B · Table", "image": "b.png", "note": "", "then": "y"}]}
        text, blocks = choices.message(doc, {"a.png": "FA", "b.png": "FB"})
        self.assertEqual([b["type"] for b in blocks], ["image", "image", "actions", "context"])
        self.assertEqual(blocks[0]["title"]["text"], "1 · Stacked")
        self.assertEqual([e["text"]["text"] for e in blocks[2]["elements"]], ["1 · Stacked", "2 · Table"])
        self.assertNotIn("long words", json.dumps(blocks))


class WaitingTests(unittest.TestCase):
    """Nobody waits in front of a silent thread."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.home = Path(self.tmp.name)
        os.environ["NEATCONTENT_ALLOWED_USERS"] = ""
        self.slack = FakeSlack()
        self.bot = app.Bot(self.slack, self.home, fake_claude(png=False))
        self.bot.queue.size = 1  # a full house, unless a test says otherwise

    def tearDown(self):
        self.tmp.cleanup()

    def statuses(self, thread):
        return [c[1]["status"] for c in self.slack.calls if c[0] == "api" and c[1].get("thread_ts") == thread and "status" in c[1]]

    def test_an_untagged_reply_behind_another_request_says_so_and_moves_up(self):
        self.bot.on_mention(dict(EVENT))
        self.bot.on_mention({**EVENT, "ts": "300.2", "thread_ts": "300.1"})
        self.bot.on_mention({**EVENT, "ts": "200.2", "thread_ts": "200.1"}, quiet=True)
        self.assertEqual(self.statuses("200.1"), ["has 2 requests to finish before yours…"])
        self.bot.work_one()
        self.assertEqual(self.statuses("200.1")[-1], "is finishing another request, yours is next…")
        self.bot.work_one()
        self.bot.work_one()
        self.assertEqual(self.statuses("200.1")[-1], "")
        self.assertFalse(self.bot.active)

    def test_different_threads_run_side_by_side_and_one_thread_keeps_its_order(self):
        inside, both, order, lock = [], threading.Barrier(2, timeout=10), [], threading.Lock()

        def runner(cmd, cwd, **kw):
            thread = Path(cwd).name
            with lock:
                self.assertNotIn(thread, inside)  # never two in one thread
                inside.append(thread)
                order.append(thread)
                first = order.count(thread) == 1
            if first:
                both.wait()  # passes only when both threads are being worked on at the same moment
            with lock:
                inside.remove(thread)
            return subprocess.CompletedProcess(cmd, 0, stdout=json.dumps({"result": "ok", "session_id": "s", "is_error": False}), stderr="")

        self.bot.runner, self.bot.queue.size = runner, 4
        for thread, ts in (("100.1", "100.1"), ("100.1", "100.2"), ("200.1", "200.1"), ("200.1", "200.2")):
            self.bot.on_mention({**EVENT, "ts": ts, "thread_ts": thread})
        self.assertEqual(self.statuses("100.1"), ["is thinking…", "is finishing an earlier message first…"])
        self.assertFalse([c for c in self.slack.calls if c[0] == "post"])  # there is room: nobody is told to wait in line
        for _ in range(4):
            threading.Thread(target=self.bot.worker, daemon=True).start()
        end = time.time() + 20
        while self.bot.queue.unfinished_tasks and time.time() < end:
            time.sleep(0.02)
        self.assertEqual(self.bot.queue.unfinished_tasks, 0)
        self.assertEqual(sorted(order), ["C1-100.1"] * 2 + ["C1-200.1"] * 2)
        self.assertFalse(self.bot.queue.running)

    def test_learning_a_voice_waits_for_that_persons_other_requests(self):
        from neatcontent import line
        job = lambda thread, user, kind="": jobs.Job(channel="C1", thread=thread, user=user, text="x", kind=kind)
        q = line.Line(4)
        for j in (job("1", "U1"), job("2", "U1", "learn"), job("3", "U1"), job("4", "U2")):
            q.put(j)
        a, b = q.take(), q.take()
        self.assertEqual((a.thread, b.thread), ("1", "4"))  # 2 waits for 1, and 3 may not overtake 2
        q.done(a)
        c = q.take()
        self.assertEqual(c.thread, "2")
        q.done(c)
        self.assertEqual(q.take().thread, "3")

    def test_a_refresh_keeps_it_alive_and_never_brings_it_back(self):
        self.bot.on_mention(dict(EVENT))
        self.bot.show_all()
        self.assertEqual(self.statuses("100.1"), ["is thinking…"] * 2)
        self.bot.work_one()
        self.slack.calls.clear()
        self.bot.show_all()
        self.assertFalse(self.slack.calls)

    def test_a_failed_job_leaves_no_status_and_no_eyes(self):
        def broken(*a, **kw):
            raise RuntimeError("boom")
        self.bot.runner = broken
        self.bot.on_mention({**EVENT, "type": "app_mention"})
        self.bot.work_one()
        self.assertEqual(self.statuses("100.1")[-1], "")
        self.assertEqual([c[0] for c in self.slack.calls if "react" in c[0]], ["react", "unreact"])
        self.assertFalse(self.bot.active)

    def test_status_lines_fit_slack(self):
        from neatcontent import slackui
        for line in [*slackui.LOADING, "is finishing an earlier message first…", "is finishing another request, yours is next…", "has 99 requests to finish before yours…"]:
            self.assertLessEqual(len(line), 50)


class PlanStreamTests(unittest.TestCase):
    def test_lines_are_sent_once_and_nothing_spins_at_the_end(self):
        from neatcontent import slackui
        slack = FakeSlack()
        job = jobs.Job(channel="C1", thread="100.1", user="U1", text="x", ts="100.1", team="T1")
        ui = slackui.ThreadUI(slack, job, "T1")
        base = {"macro": "Report", "meso": "Polish the report"}
        recs = [{**base, "id": 1, "event": "start", "micro": "Add pin captions"}]
        ui.progress(recs, 1)
        recs += [{**base, "id": 1, "event": "done", "code": 0, "micro": "Add pin captions"},
                 {**base, "id": 2, "event": "start", "micro": "Add page thumbnails"}]  # never ends (killed)
        ui.progress(recs, 2)
        ui.finish(recs, "Done.", True, 3, "k")
        chunks = [ch for c in slack.calls if c[0] == "api" for ch in c[1].get("chunks", [])
                  if ch.get("type") == "task_update"]
        shown = "".join(ch.get("output", "") for ch in chunks)
        self.assertEqual(shown, "Add pin captions\nAdd page thumbnails\n")  # each line once
        self.assertEqual(chunks[-1]["status"], "complete")  # no spinner left after the reply


class StepSignalTests(unittest.TestCase):
    def test_a_killed_step_still_records_its_end(self):
        import signal as sig
        with tempfile.TemporaryDirectory() as tmp:
            prog = Path(tmp) / "p.jsonl"
            env = {**os.environ, "NEATCONTENT_PROGRESS": str(prog)}
            step = Path(__file__).resolve().parent.parent / "library" / "step.py"
            p = subprocess.Popen([sys.executable, str(step), "--macro", "m", "--meso", "s", "--micro", "x",
                                  "--", "sleep", "30"], env=env)
            for _ in range(50):
                if prog.exists() and prog.read_text():
                    break
                time.sleep(0.1)
            p.send_signal(sig.SIGTERM)
            p.wait(timeout=10)
            events = [json.loads(l)["event"] for l in prog.read_text().splitlines()]
            self.assertEqual(events, ["start", "done"])

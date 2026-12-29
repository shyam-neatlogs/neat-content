"""What neat-content changes in the designbot kit: who asked reaches the agent, one session per
thread and person, text files are delivered, the run is locked down, and the worker cannot die."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
os.environ["NEATCONTENT_SKILL"] = "/nonexistent"

from neatcontent import app, jobs, slackui  # noqa: E402
from tests.test_bot import EVENT, FakeSlack  # noqa: E402


def fake_claude(files=("post.md",), session="sess-1"):
    seen = []

    def runner(cmd, cwd, **kw):
        seen.append({"cmd": cmd, "cwd": Path(cwd), "env": kw.get("env") or {}})
        prompt = cmd[cmd.index("-p") + 1]
        run = prompt.split("./out/")[1].split("/")[0]
        for name in files:
            (Path(cwd) / "out" / run / name).write_text("draft")
        out = json.dumps({"result": "Here is the post.", "session_id": f"{session}-{len(seen)}",
                          "total_cost_usd": 0.1, "is_error": False})
        return subprocess.CompletedProcess(cmd, 0, stdout=out, stderr="")

    runner.seen = seen
    return runner


def prompt_of(call):
    return call["cmd"][call["cmd"].index("-p") + 1]


def flag(call, name):
    return call["cmd"][call["cmd"].index(name) + 1]


class ContentTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.home = Path(self.tmp.name).resolve()
        os.environ["NEATCONTENT_ALLOWED_USERS"] = "U1, U2"

    def tearDown(self):
        self.tmp.cleanup()

    def run_one(self, bot, **event):
        bot.on_mention({**EVENT, **event})
        return bot.work_one()

    def test_requester_reaches_the_agent(self):
        runner = fake_claude()
        bot = app.Bot(FakeSlack(), self.home, runner)
        self.run_one(bot, text="<@UBOT> write an X post about replay")
        call = runner.seen[0]
        self.assertIn("Asha", prompt_of(call))  # the name people use
        self.assertIn("U1", prompt_of(call))    # the stable id
        self.assertEqual(call["env"]["NEATCONTENT_USER"], "U1")

    def test_session_is_per_thread_and_person(self):
        runner = fake_claude()
        bot = app.Bot(FakeSlack(), self.home, runner)
        self.run_one(bot)
        self.run_one(bot, user="U2", ts="100.2", thread_ts="100.1", text="<@UBOT> one for me too")
        self.run_one(bot, ts="100.3", thread_ts="100.1", text="<@UBOT> shorter")
        first, other, again = runner.seen
        self.assertNotIn("--resume", other["cmd"])  # another person never resumes my voice
        self.assertEqual(flag(again, "--resume"), "sess-1-1")
        self.assertEqual(first["cwd"], other["cwd"])  # same thread, same folder

    def test_text_files_are_posted(self):
        slack, runner = FakeSlack(), fake_claude(files=("blog.md", "notes.txt", "work.json"))
        bot = app.Bot(slack, self.home, runner)
        self.run_one(bot)
        upload = [c[1] for c in slack.calls if c[0] == "upload"][0]
        self.assertEqual(sorted(f["filename"] for f in upload["file_uploads"]), ["blog.md", "notes.txt"])

    def test_secrets_never_reach_the_agent(self):
        runner = fake_claude()
        bot = app.Bot(FakeSlack(), self.home, runner)
        secrets = {"SLACK_BOT_TOKEN": "x", "ELEVENLABS_API_KEY": "x", "DATABASE_URL": "x",
                   "AWS_SECRET_ACCESS_KEY": "x", "MY_PASSWORD": "x", "ANTHROPIC_API_KEY": "kept"}
        with mock.patch.dict(os.environ, secrets):
            self.run_one(bot)
        env = runner.seen[0]["env"]
        for name in secrets:
            if name != "ANTHROPIC_API_KEY":
                self.assertNotIn(name, env)
        self.assertEqual(env["ANTHROPIC_API_KEY"], "kept")  # Claude's own sign-in is not ours to remove
        self.assertIn("PATH", env)

    def test_run_is_locked_down(self):
        runner = fake_claude()
        bot = app.Bot(FakeSlack(), self.home, runner)
        self.run_one(bot)
        call = runner.seen[0]
        cmd = call["cmd"]
        self.assertNotIn("bypassPermissions", cmd)
        self.assertEqual(flag(call, "--permission-mode"), "dontAsk")
        self.assertIn("--restricted", cmd)
        self.assertIn("--strict-mcp-config", cmd)
        self.assertEqual(flag(call, "--tools"), "Read,Write,Edit,Glob,Grep,Bash")
        settings = json.loads(flag(call, "--settings"))
        allow = settings["permissions"]["allow"]
        self.assertIn(f"Edit(/{call['cwd']}/**)", allow)  # writes: this thread's folder only
        self.assertFalse([rule for rule in allow if rule in ("Edit", "Write")])
        self.assertTrue(settings["sandbox"]["enabled"])
        hook = settings["hooks"]["PreToolUse"][0]
        self.assertEqual(hook["matcher"], "Bash")
        self.assertIn("require_step.py", hook["hooks"][0]["command"])
        self.assertIn(str(jobs.PACK), cmd[cmd.index("--add-dir") + 1:])

    def test_a_person_with_a_voice_folder_gets_it(self):
        persona = self.home / "personas" / "U1"
        persona.mkdir(parents=True)
        (persona / "profile.json").write_text('{"name": "Asha"}')
        runner = fake_claude()
        bot = app.Bot(FakeSlack(), self.home, runner)
        self.run_one(bot)
        self.run_one(bot, user="U2", ts="100.2", thread_ts="100.1")
        mine, other = runner.seen
        self.assertEqual(mine["env"]["NEATCONTENT_PERSONA"], str(persona))
        self.assertIn(str(persona), mine["cmd"][mine["cmd"].index("--add-dir") + 1:])
        self.assertIn("personal voice is set up", prompt_of(mine))
        self.assertNotIn("NEATCONTENT_PERSONA", other["env"])  # no folder: company voice, never someone else's
        self.assertNotIn(str(persona), other["cmd"])
        self.assertIn("company voice", prompt_of(other))
        self.assertEqual(mine["env"]["NEATCONTENT_PACK"], str(jobs.PACK))

    def test_step_is_on_the_path(self):
        runner = fake_claude()
        bot = app.Bot(FakeSlack(), self.home, runner)
        self.run_one(bot)
        first = runner.seen[0]["env"]["PATH"].split(os.pathsep)[0]
        self.assertTrue((Path(first) / "step").exists())

    def test_worker_survives_a_crash_before_the_run(self):
        slack = FakeSlack()
        bot = app.Bot(slack, self.home, fake_claude())
        bot.on_mention(dict(EVENT))
        with mock.patch.object(slackui, "ThreadUI", side_effect=RuntimeError("boom")):
            result = bot.work_one()  # must not raise: the worker thread would die silently
        self.assertFalse(result.ok)
        self.assertFalse(bot.busy)
        self.assertEqual(list(bot.pending_dir().glob("*.json")), [])
        self.assertIn("Something broke", [c[1]["text"] for c in slack.calls if c[0] == "post"][-1])

    def test_worker_loop_keeps_going_after_an_error(self):
        bot = app.Bot(FakeSlack(), self.home, fake_claude())
        calls = []

        def work_one():
            calls.append(1)
            if len(calls) == 1:
                raise RuntimeError("boom")
            raise KeyboardInterrupt  # stop the loop for the test

        bot.work_one = work_one
        with self.assertRaises(KeyboardInterrupt):
            bot.worker(pause=0)
        self.assertEqual(len(calls), 2)

    def test_message_with_a_file_is_a_request(self):
        bot = app.Bot(FakeSlack(), self.home, fake_claude())
        bot.on_message({**EVENT, "channel": "D1", "channel_type": "im", "subtype": "file_share",
                        "text": "turn this into a LinkedIn post", "files": [{"id": "F1"}]})
        self.assertEqual(bot.queue.qsize(), 1)

    def test_other_subtypes_are_still_ignored(self):
        bot = app.Bot(FakeSlack(), self.home, fake_claude())
        bot.on_message({**EVENT, "channel": "D1", "channel_type": "im", "subtype": "message_changed"})
        self.assertEqual(bot.queue.qsize(), 0)

    def test_prompt_is_about_content_not_design(self):
        prompt = jobs.build_prompt("write an X post", 1, requester="Asha", user="U1")
        self.assertNotIn("Facet", prompt)
        self.assertNotIn("design", prompt.lower())
        self.assertIn("./out/1/", prompt)


if __name__ == "__main__":
    unittest.main()

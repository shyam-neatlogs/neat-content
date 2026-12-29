"""The MCP entry point: the same bot from Claude Code. A token per person, jobs with polling, and
every draft also lands in the person's Slack DM so it can be finished there."""
import json
import os
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.environ["NEATCONTENT_SKILL"] = "/nonexistent"

from neatcontent import app, mcp  # noqa: E402
from tests.test_bot import FakeSlack  # noqa: E402
from tests.test_feedback import buttons, writer  # noqa: E402


class McpTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.home = Path(self.tmp.name).resolve()
        os.environ["NEATCONTENT_ALLOWED_USERS"] = "U1, U2"
        persona = self.home / "personas" / "U1"
        persona.mkdir(parents=True)
        (persona / "profile.json").write_text('{"name": "Asha", "status": "provisional"}')
        (persona / "rules.md").write_text("- Never use emojis.\n")
        self.slack = FakeSlack()
        self.runner = writer(["first draft", "second draft"])
        self.bot = app.Bot(self.slack, self.home, self.runner)
        self.api = mcp.Api(self.bot)

    def tearDown(self):
        self.tmp.cleanup()

    def test_token_is_shown_once_stored_hashed_and_expires(self):
        token = self.api.new_token("U1")
        self.assertEqual(self.api.user_for(token), "U1")
        self.assertIsNone(self.api.user_for("nc_wrong"))
        self.assertNotIn(token.encode(), (self.home / "feedback.db").read_bytes())
        old = self.api.new_token("U1", days=-1)
        self.assertIsNone(self.api.user_for(old))
        self.api.revoke("U1")
        self.assertIsNone(self.api.user_for(token))

    def test_create_runs_like_a_slack_request_and_lands_in_the_dm(self):
        made = self.api.create_content("U1", "x post about replay")
        self.assertEqual(made["status"], "queued")
        header = [kw for kind, kw in self.slack.calls if kind == "post"][0]
        self.assertEqual(header["channel"], "U1")  # the person's DM with the bot
        self.assertIn("x post about replay", header["text"])
        self.assertEqual(self.api.get_job("U1", made["job_id"])["status"], "queued")
        self.bot.work_one()
        job = self.api.get_job("U1", made["job_id"])
        self.assertEqual(job["status"], "done")
        self.assertEqual(job["drafts"], {"x": "first draft"})
        self.assertIn("post", job["reply"])
        self.assertEqual(buttons(self.slack), ["Approve", "Revise", "Not right"])  # finish it in Slack

    def test_a_job_is_only_visible_to_its_owner(self):
        made = self.api.create_content("U1", "x post about replay")
        with self.assertRaises(mcp.ToolError):
            self.api.get_job("U2", made["job_id"])

    def test_revise_continues_the_same_thread_and_session(self):
        made = self.api.create_content("U1", "x post about replay")
        self.bot.work_one()
        again = self.api.revise_content("U1", made["job_id"], "shorter")
        self.bot.work_one()
        self.assertIn("--resume", self.runner.seen[1])
        self.assertEqual(self.api.get_job("U1", again["job_id"])["drafts"], {"x": "second draft"})
        self.assertNotEqual(again["job_id"], made["job_id"])

    def test_cancel_stops_a_queued_job_before_it_runs(self):
        made = self.api.create_content("U1", "x post about replay")
        self.assertEqual(self.api.cancel_job("U1", made["job_id"])["status"], "cancelled")
        self.bot.work_one()
        self.assertEqual(self.runner.seen, [])
        self.assertEqual(self.api.get_job("U1", made["job_id"])["status"], "cancelled")

    def test_feedback_is_recorded_like_a_button_press(self):
        made = self.api.create_content("U1", "x post about replay")
        self.bot.work_one()
        self.api.give_feedback("U1", made["job_id"], "approve")
        self.assertEqual([e["verdict"] for e in self.bot.store.rows("select * from events")], ["approve"])
        with self.assertRaises(mcp.ToolError):
            self.api.give_feedback("U1", made["job_id"], "meh")

    def test_approving_a_revision_saves_what_changed_from_the_first_draft(self):
        stamps = iter(f"{n}.1" for n in range(500, 600))  # like Slack: every message has its own time
        self.slack.chat_postMessage = lambda **kw: {"ts": next(stamps)}
        made = self.api.create_content("U1", "x post about replay")
        self.bot.work_one()
        again = self.api.revise_content("U1", made["job_id"], "shorter")
        self.bot.work_one()
        self.assertFalse(self.api.give_feedback("U1", made["job_id"], "approve")["saved_what_changed"])  # as it was
        self.assertTrue(self.api.give_feedback("U1", again["job_id"], "approve")["saved_what_changed"])
        pair = list((self.home / "personas" / "U1" / "contrast" / "x").glob("*.md"))[0].read_text()
        self.assertIn("first draft", pair)
        self.assertIn("second draft", pair)

    def test_voice_context_is_only_ever_the_callers_own(self):
        mine = self.api.get_voice_context("U1", "x")["voice"]
        self.assertIn("Never use emojis", mine)
        other = self.api.get_voice_context("U2", "x")["voice"]
        self.assertNotIn("Never use emojis", other)
        self.assertIn("company voice", other)

    def test_people_who_may_not_ask_in_slack_may_not_ask_here(self):
        with self.assertRaises(mcp.ToolError):
            self.api.create_content("U9", "x post")


class HttpTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        os.environ["NEATCONTENT_ALLOWED_USERS"] = "U1"
        self.bot = app.Bot(FakeSlack(), Path(self.tmp.name).resolve(), writer(["first"]))
        self.api = mcp.Api(self.bot)
        self.token = self.api.new_token("U1")
        self.server = mcp.serve(self.api, port=0)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.url = f"http://127.0.0.1:{self.server.server_address[1]}/mcp"

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.tmp.cleanup()

    def call(self, body, token="use"):
        headers = {"Content-Type": "application/json", "Accept": "application/json, text/event-stream"}
        if token:
            headers["Authorization"] = "Bearer " + (self.token if token == "use" else token)
        req = urllib.request.Request(self.url, data=json.dumps(body).encode(), headers=headers)
        with urllib.request.urlopen(req, timeout=10) as resp:
            raw = resp.read()
            return resp.status, json.loads(raw) if raw else None

    def test_no_token_or_a_wrong_one_is_refused(self):
        for token in ("", "nc_wrong"):
            with self.assertRaises(urllib.error.HTTPError) as caught:
                self.call({"jsonrpc": "2.0", "id": 1, "method": "tools/list"}, token=token)
            self.assertEqual(caught.exception.code, 401)

    def test_handshake_list_and_call(self):
        status, hello = self.call({"jsonrpc": "2.0", "id": 1, "method": "initialize",
                                   "params": {"protocolVersion": "2025-06-18", "capabilities": {},
                                              "clientInfo": {"name": "t", "version": "1"}}})
        self.assertEqual(hello["result"]["protocolVersion"], "2025-06-18")
        self.assertIn("tools", hello["result"]["capabilities"])
        status, none = self.call({"jsonrpc": "2.0", "method": "notifications/initialized"})
        self.assertEqual((status, none), (202, None))
        status, listed = self.call({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
        names = [t["name"] for t in listed["result"]["tools"]]
        self.assertEqual(names, ["create_content", "get_job", "revise_content", "cancel_job", "give_feedback",
                                 "get_voice_context"])
        self.assertTrue(all(t["inputSchema"]["type"] == "object" and t["description"] for t in listed["result"]["tools"]))
        status, made = self.call({"jsonrpc": "2.0", "id": 3, "method": "tools/call",
                                  "params": {"name": "create_content", "arguments": {"request": "x post about replay"}}})
        self.assertFalse(made["result"].get("isError"))
        self.assertEqual(json.loads(made["result"]["content"][0]["text"])["status"], "queued")

    def test_tool_errors_and_unknown_methods_are_reported_not_raised(self):
        status, bad = self.call({"jsonrpc": "2.0", "id": 4, "method": "tools/call",
                                 "params": {"name": "get_job", "arguments": {"job_id": "nope"}}})
        self.assertTrue(bad["result"]["isError"])
        status, unknown = self.call({"jsonrpc": "2.0", "id": 5, "method": "resources/list"})
        self.assertEqual(unknown["error"]["code"], -32601)
        status, missing = self.call({"jsonrpc": "2.0", "id": 6, "method": "tools/call",
                                     "params": {"name": "create_content", "arguments": {}}})
        self.assertTrue(missing["result"]["isError"])


if __name__ == "__main__":
    unittest.main()

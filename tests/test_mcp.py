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
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.environ["NEATCONTENT_SKILL"] = "/nonexistent"

from neatcontent import app, engine, mcp  # noqa: E402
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

    def test_the_token_script_saves_the_token_privately_and_never_prints_it(self):
        import contextlib
        import io
        sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
        import mcp_token
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = mcp_token.main(["--user", "U1", "--home", str(self.home), "--dir", str(self.home / "secrets"), "--port", "8765"])
        path = self.home / "secrets" / "mcp-U1.token"
        token = path.read_text().strip()
        self.assertEqual(code, 0)
        self.assertEqual(self.api.user_for(token), "U1")
        self.assertEqual(path.stat().st_mode & 0o777, 0o600)
        self.assertEqual((self.home / "secrets").stat().st_mode & 0o777, 0o700)
        self.assertNotIn(token, out.getvalue())
        self.assertIn("claude mcp add", out.getvalue())
        self.assertIn(str(path), out.getvalue())
        with contextlib.redirect_stdout(io.StringIO()):
            mcp_token.main(["--user", "U1", "--home", str(self.home), "--dir", str(self.home / "secrets"), "--revoke"])
        self.assertIsNone(self.api.user_for(token))
        self.assertFalse(path.exists())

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
        self.assertEqual(buttons(self.slack), ["Approve", "👍 Like", "👎 Dislike", "Give feedback", "Teach it my voice"])  # finish it in Slack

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

    def approve_revision(self):
        stamps = iter(f"{n}.1" for n in range(500, 600))  # like Slack: every message has its own time
        self.slack.chat_postMessage = lambda **kw: {"ts": next(stamps)}
        made = self.api.create_content("U1", "x post about replay")
        self.bot.work_one()
        again = self.api.revise_content("U1", made["job_id"], "shorter")
        self.bot.work_one()
        self.assertFalse(self.api.give_feedback("U1", made["job_id"], "approve")["saved_what_changed"])  # as it was
        return self.api.give_feedback("U1", again["job_id"], "approve")["saved_what_changed"]

    @patch.dict(os.environ, NEATCONTENT_ENGINE="1")
    def test_revision_needs_a_separate_voice_confirmation(self):
        engine.init(self.bot.store)
        self.assertFalse(self.approve_revision())
        self.assertEqual(list((self.home / "personas" / "U1" / "contrast").glob("*/*.md")), [])
        self.assertEqual(engine.entries(self.bot, "U1"), [])
        review, = self.bot.store.rows("select id from voice_reviews where user='U1' and status='pending'")
        engine.decide(self.bot, "U1", engine.ACCEPT, str(review["id"]), "Asha")
        self.assertIn("Prefer shorter sentences", self.api.get_voice_context("U1", "x")["voice"])

    @patch.dict(os.environ, NEATCONTENT_ENGINE="0")
    def test_approving_a_revision_saves_what_changed_from_the_first_draft(self):
        self.assertTrue(self.approve_revision())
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

    def raw(self, body: bytes, headers: dict | None = None):
        """One request with headers exactly as given (urllib would fix them up)."""
        import http.client
        conn = http.client.HTTPConnection("127.0.0.1", self.server.server_address[1], timeout=10)
        try:
            conn.putrequest("POST", "/mcp")
            head = {"Authorization": "Bearer " + self.token, "Content-Type": "application/json",
                    "Content-Length": str(len(body)), **(headers or {})}
            for key, value in head.items():
                conn.putheader(key, value)
            conn.endheaders()
            conn.send(body)
            resp = conn.getresponse()
            return resp.status, resp.read()
        finally:
            conn.close()

    PING = json.dumps({"jsonrpc": "2.0", "id": 1, "method": "ping"}).encode()

    def test_odd_requests_get_an_answer_and_the_server_stays_up(self):
        self.assertEqual(self.raw(self.PING, {"Content-Length": "abc"})[0], 400)
        self.assertEqual(self.raw(self.PING, {"Content-Length": "-1"})[0], 400)
        self.assertEqual(self.raw(b"[" * 100000 + b"]" * 100000)[0], 400)  # too deep to parse
        self.assertEqual(self.raw(b"{nonsense")[0], 400)
        status, body = self.raw(json.dumps([json.loads(self.PING)] * 3).encode())
        self.assertEqual(status, 400)  # no batches: one message, one answer
        self.assertIn(b"batch", body.lower())
        status, body = self.raw(json.dumps({"jsonrpc": "2.0", "id": 2, "method": "initialize", "params": [1]}).encode())
        self.assertEqual(status, 200)
        self.assertIn("result", json.loads(body))
        status, body = self.raw(json.dumps({"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": "x"}).encode())
        self.assertEqual(status, 200)
        self.assertEqual(self.raw(self.PING, {"Content-Length": "2000000"})[0], 413)
        self.assertEqual(self.raw(self.PING)[0], 200)  # still serving

    def test_a_web_page_cannot_call_it(self):
        for origin in ("https://evil.example", "http://127.0.0.1.evil.example", "null"):
            self.assertEqual(self.raw(self.PING, {"Origin": origin})[0], 403, origin)
        for origin in ("http://127.0.0.1:5173", "http://localhost:3000"):
            self.assertEqual(self.raw(self.PING, {"Origin": origin})[0], 200, origin)

    def test_a_token_stops_working_when_its_owner_may_no_longer_ask(self):
        self.assertEqual(self.raw(self.PING)[0], 200)
        os.environ["NEATCONTENT_ALLOWED_USERS"] = "U2"
        self.assertEqual(self.raw(self.PING)[0], 401)

    def test_one_person_cannot_fill_the_queue(self):
        for n in range(mcp.MAX_WAITING):
            self.api.create_content("U1", f"x post {n}")
        with self.assertRaises(mcp.ToolError):
            self.api.create_content("U1", "one more")
        self.assertEqual(self.bot.queue.qsize(), mcp.MAX_WAITING)

    def test_no_token_or_a_wrong_one_is_refused(self):
        for token in ("", "nc_wrong"):
            with self.assertRaises(urllib.error.HTTPError) as caught:
                self.call({"jsonrpc": "2.0", "id": 1, "method": "tools/list"}, token=token)
            self.assertEqual(caught.exception.code, 401)

    @patch.dict(os.environ, NEATCONTENT_ENGINE="0")
    def test_handshake_list_and_call(self):
        self.check_tools([])

    @patch.dict(os.environ, NEATCONTENT_ENGINE="1")
    def test_handshake_with_personalization(self):
        engine.init(self.bot.store)
        self.check_tools(["propose_voice", "whoami", "record_outcome", "content_sweep"])

    def check_tools(self, extra):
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
                                 "get_voice_context", *extra])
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

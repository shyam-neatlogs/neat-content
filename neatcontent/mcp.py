"""MCP entry point: the same bot, reached from Claude Code or any MCP client instead of Slack.

Streamable HTTP with plain JSON answers, standard library only. Every call carries a personal token
(Authorization: Bearer ...), so the server always knows whose voice it is writing in. A request
becomes a normal job in that person's Slack DM with the bot: the draft arrives there with the same
buttons, and the MCP caller polls get_job for it.
"""
from __future__ import annotations

import hashlib
import json
import logging
import re
import secrets
import sys
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from . import engine, jobs, outcomes

sys.path.insert(0, str(jobs.ROOT / "library"))
import voice  # noqa: E402

log = logging.getLogger("neatcontent.mcp")
SCHEMA = """
create table if not exists tokens (hash text primary key, user text, made text, expires real, revoked integer default 0);
create table if not exists mcp_jobs (id text primary key, at text, user text, channel text, thread text, ask text,
                                     status text, reply text, drafts text, files text, seconds real);
"""
VERSION = re.compile(r"^\d{4}-\d\d-\d\d$")
LATEST = "2025-06-18"
MAX_BODY = 1_000_000
MAX_WAITING = 5  # requests one person may have queued or running at a time
LOCAL_ORIGIN = re.compile(r"https?://(127\.0\.0\.1|localhost|\[::1\])(:\d+)?")


class ToolError(Exception):
    """Something the caller got wrong; the message goes back to them as the tool's answer."""


def text_arg(args: dict, name: str, required: bool = True, limit: int = 8000) -> str:
    value = args.get(name)
    if value is None or value == "":
        if required:
            raise ToolError(f"Missing argument: {name}")
        return ""
    if not isinstance(value, str):
        raise ToolError(f"{name} must be text")
    return value[:limit]


TOOLS = [
    {"name": "create_content",
     "description": ("Ask neat-content to write a post, thread, blog or script in your own voice. Starts a job and "
                     "returns its job_id at once; the draft takes 15 to 60 seconds. Poll get_job for it. The draft "
                     "also arrives in your review channel, where you can approve or revise it."),
     "inputSchema": {"type": "object", "required": ["request"], "properties": {
         "request": {"type": "string", "description": "What to write, with the real facts, numbers and links to use."},
         "platform": {"type": "string", "enum": ["x", "linkedin", "blog"], "description": "Where it will be posted."}}}},
    {"name": "get_job",
     "description": "Status and result of a job: queued, running, done, failed or cancelled. When done, holds the reply and the drafts by platform.",
     "inputSchema": {"type": "object", "required": ["job_id"], "properties": {"job_id": {"type": "string"}}}},
    {"name": "revise_content",
     "description": "Ask for changes to a finished draft, in the same conversation. Returns a new job_id to poll.",
     "inputSchema": {"type": "object", "required": ["job_id", "feedback"], "properties": {
         "job_id": {"type": "string"}, "feedback": {"type": "string", "description": "What should change, in your words."}}}},
    {"name": "cancel_job",
     "description": "Cancel a job that has not started yet. A job that is already running finishes.",
     "inputSchema": {"type": "object", "required": ["job_id"], "properties": {"job_id": {"type": "string"}}}},
    {"name": "give_feedback",
     "description": "Record your verdict on a finished draft: approve or not_right. An approval after revisions can prompt a private style review.",
     "inputSchema": {"type": "object", "required": ["job_id", "verdict"], "properties": {
         "job_id": {"type": "string"}, "verdict": {"type": "string", "enum": ["approve", "not_right"]},
         "note": {"type": "string"}}}},
    {"name": "get_voice_context",
     "description": ("Your own writing voice as the engine knows it: rules you confirmed, habits, numbers measured on "
                     "your real posts and a few real posts. Use it to write in your voice yourself. Only ever yours."),
     "inputSchema": {"type": "object", "required": ["platform"], "properties": {
         "platform": {"type": "string", "enum": list(engine.PLATFORMS)}, "topic": {"type": "string"},
         "kind": {"type": "string", "enum": list(engine.KINDS)}}}},
]


IDENTITY_TOOL = {"name": "whoami", "description": "Check which Slack identity owns this token.",
                 "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False}}

PROFILE_TOOL = {
    "name": "propose_voice",
    "description": "Send your own public-safe work topic and writing sample for private review. Only the author can save it with Remember.",
    "inputSchema": {"type": "object", "additionalProperties": False, "required": ["work", "example"],
                    "properties": {k: {"type": "string", "minLength": 1, "maxLength": 300} for k in ("work", "example")}},
}


class Api:
    def __init__(self, bot):
        self.bot = bot
        self.store = bot.store
        self.store.run(lambda db: db.executescript(SCHEMA))
        self.store.add_column("mcp_jobs", "parent_key", "text")
        self.store.add_column("mcp_jobs", "key", "text")  # the request's key in the thread (channel:ts)

    # ---- tokens: shown once, stored as a hash, 30 days ------------------------------------------
    @staticmethod
    def digest(token: str) -> str:
        return hashlib.sha256(token.encode()).hexdigest()

    def new_token(self, user: str, days: float = 30) -> str:
        token = "nc_" + secrets.token_urlsafe(32)
        self.store.run(lambda db: db.execute("insert into tokens (hash, user, made, expires) values (?,?,?,?)",
                                             (self.digest(token), user, time.strftime("%Y-%m-%d"), time.time() + days * 86400)))
        return token

    def user_for(self, token: str) -> str | None:
        from . import app
        found = self.store.rows("select user from tokens where hash=? and revoked=0 and expires>?",
                                self.digest(token or ""), time.time())
        user = found[0]["user"] if found else None
        return user if user and app.may_ask(user) else None  # off the list in Slack means off the list here

    def revoke(self, user: str) -> None:
        self.store.run(lambda db: db.execute("update tokens set revoked=1 where user=?", (user,)))

    # ---- jobs -----------------------------------------------------------------------------------
    def row(self, user: str, job_id: str) -> dict:
        found = self.store.rows("select * from mcp_jobs where id=? and user=?", job_id, user)
        if not found:
            raise ToolError("No such job for you. Check the job_id.")
        return found[0]

    def start(self, user: str, ask: str, channel: str | None = None, thread: str | None = None, parent_key=None) -> dict:
        from . import app
        if not app.may_ask(user):
            raise ToolError("You are not on the list of people who may ask yet.")
        waiting = self.store.rows("select count(*) n from mcp_jobs where user=? and status in ('queued','running')", user)
        if waiting[0]["n"] >= MAX_WAITING:
            raise ToolError(f"You already have {MAX_WAITING} requests waiting. Let one finish, or cancel one.")
        note = self.bot.client.chat_postMessage(channel=channel or user, text=f"From Claude Code: {ask}"[:3000],
                                                **({"thread_ts": thread} if thread else {})) or {}
        channel = channel or note.get("channel") or user
        ts = note.get("ts") or f"{time.time():.6f}"
        job_id = "job_" + secrets.token_hex(8)
        ahead = self.bot.queue.qsize() + (1 if self.bot.busy else 0)
        self.store.run(lambda db: db.execute(
            "insert into mcp_jobs (id, at, user, channel, thread, ask, status, key, parent_key) values (?,?,?,?,?,?,?,?,?)",
            (job_id, time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), user, channel, thread or ts, ask, "queued",
             f"{channel}:{ts}", parent_key)))
        job = jobs.Job(channel=channel, thread=thread or ts, user=user, text=ask, ts=ts, team=self.bot.team, ref=job_id)
        self.bot.follow(channel, job.thread)
        self.bot.remember(job)
        self.bot.queue.put(job)
        destination = "the local console" if getattr(self.bot, "local_console", False) else "your Slack DM"
        return {"job_id": job_id, "status": "queued", "ahead_of_you": ahead,
                "next": f"Call get_job with this job_id in about 20 seconds. The draft also arrives in {destination}."}

    def create_content(self, user: str, request: str, platform: str = "") -> dict:
        return self.start(user, (f"{platform} post. " if platform else "") + request)

    def revise_content(self, user: str, job_id: str, feedback: str) -> dict:
        row = self.row(user, job_id)
        if row["status"] not in ("done", "failed"):
            raise ToolError(f"That job is {row['status']}. Wait for it to finish, then revise.")
        return self.start(user, feedback, row["channel"], row["thread"], row["key"])

    def get_job(self, user: str, job_id: str) -> dict:
        row = self.row(user, job_id)
        out = {"job_id": job_id, "status": row["status"]}
        if row["status"] in ("done", "failed"):
            out.update(reply=row["reply"] or "", drafts=json.loads(row["drafts"] or "{}"),
                       files=json.loads(row["files"] or "[]"), seconds=row["seconds"])
        elif row["status"] in ("queued", "running"):
            out["next"] = "Not finished. Call get_job again in about 15 seconds."
        return out

    def cancel_job(self, user: str, job_id: str) -> dict:
        row = self.row(user, job_id)
        if row["status"] != "queued":
            raise ToolError(f"That job is {row['status']}; only a queued job can be cancelled.")
        mark(self.store, job_id, "cancelled")
        return {"job_id": job_id, "status": "cancelled"}

    def give_feedback(self, user: str, job_id: str, verdict: str, note: str = "") -> dict:
        row = self.row(user, job_id)
        if verdict not in ("approve", "not_right"):
            raise ToolError("verdict must be approve or not_right")
        if engine.enabled() and row["status"] != "done":
            raise ToolError("Wait for a finished draft before giving feedback.")
        self.store.event(user, row["channel"], row["thread"], job_id, verdict, note)
        learned = verdict == "approve" and self.bot.learn_from_approval(
            user, self.bot.name_of(user), row["channel"], row["thread"], row.get("key") or "")
        return {"recorded": True, "saved_what_changed": bool(learned)}

    def get_voice_context(self, user: str, platform: str, topic: str = "", kind: str = "orig") -> dict:
        folder = jobs.persona_dir(self.bot.home, user)
        return {"voice": voice.show(folder, platform, topic, kind=kind) if folder else voice.NO_PERSONA}

    def call(self, user: str, name: str, args: dict) -> dict:
        if engine.enabled() and name == "whoami":
            return {"slack_id": user}
        if engine.enabled() and name in ("record_outcome", "content_sweep"):
            try:
                return outcomes.call(self.store, user, name, args)
            except ValueError as error:
                raise ToolError(str(error)) from error
        if engine.enabled() and name == "propose_voice":
            if set(args) != {"work", "example"}:
                raise ToolError("Provide only work and example.")
            try:
                item = engine.work_entry(args["work"], args["example"])
            except ValueError as error:
                raise ToolError(str(error)) from error
            engine.propose(self.bot, user, item, "mcp:" + secrets.token_hex(12))
            instruction = ("Local only. Review the console and run scripts/local-pilot press Remember yourself."
                           if getattr(self.bot, "local_console", False) else "Review and press Remember in your own Slack DM.")
            return {"status": "pending", "next": instruction}
        if name == "create_content":
            platform = text_arg(args, "platform", required=False)
            if platform and platform not in ("x", "linkedin", "blog"):
                raise ToolError("platform must be x, linkedin or blog")
            return self.create_content(user, text_arg(args, "request"), platform)
        if name == "get_job":
            return self.get_job(user, text_arg(args, "job_id"))
        if name == "revise_content":
            return self.revise_content(user, text_arg(args, "job_id"), text_arg(args, "feedback"))
        if name == "cancel_job":
            return self.cancel_job(user, text_arg(args, "job_id"))
        if name == "give_feedback":
            return self.give_feedback(user, text_arg(args, "job_id"), text_arg(args, "verdict"), text_arg(args, "note", False))
        if name == "get_voice_context":
            platform = text_arg(args, "platform")
            if platform not in engine.PLATFORMS:
                raise ToolError("platform must be x, linkedin or blog")
            kind = args.get("kind", "orig")
            if kind not in engine.KINDS:
                raise ToolError("kind must be orig, reply or quote")
            return self.get_voice_context(user, platform, text_arg(args, "topic", False, 300), kind)
        raise ToolError(f"Unknown tool: {name}")


# ---- what the worker calls for a job that came from here ---------------------------------------
def status(store, ref: str) -> str:
    found = store.rows("select status from mcp_jobs where id=?", ref)
    return found[0]["status"] if found else ""


def mark(store, ref: str, state: str, result=None) -> None:
    if result is None:
        store.run(lambda db: db.execute("update mcp_jobs set status=? where id=?", (state, ref)))
        return
    store.run(lambda db: db.execute(
        "update mcp_jobs set status=?, reply=?, drafts=?, files=?, seconds=? where id=?",
        (state, result.reply, json.dumps(result.drafts), json.dumps([p.name for p in result.files]), result.seconds, ref)))


# ---- HTTP ---------------------------------------------------------------------------------------
def answer(api: Api, user: str, message: dict) -> dict | None:
    """One JSON-RPC message in, one out (None for a notification)."""
    method, msg_id = message.get("method"), message.get("id")
    if msg_id is None:
        return None  # notifications/initialized and friends need no answer
    ok = lambda result: {"jsonrpc": "2.0", "id": msg_id, "result": result}
    given = message.get("params")
    params = given if isinstance(given, dict) else {}
    if method == "initialize":
        asked = str(params.get("protocolVersion", ""))
        return ok({"protocolVersion": asked if VERSION.match(asked) else LATEST, "capabilities": {"tools": {}},
                   "serverInfo": {"name": "neat-content", "version": "0.1.0"},
                   "instructions": "Writes posts, threads, blogs and scripts in the caller's own voice. "
                                   "create_content returns a job_id; poll get_job until status is done."})
    if method == "ping":
        return ok({})
    if method == "tools/list":
        return ok({"tools": TOOLS + ([PROFILE_TOOL, IDENTITY_TOOL, *outcomes.TOOLS] if engine.enabled() else [])})
    if method == "tools/call":
        try:
            args = params.get("arguments") or {}
            if not isinstance(args, dict):
                raise ToolError("arguments must be an object")
            result = api.call(user, str(params.get("name", "")), args)
            return ok({"content": [{"type": "text", "text": json.dumps(result, indent=1)}], "isError": False})
        except ToolError as error:
            return ok({"content": [{"type": "text", "text": str(error)}], "isError": True})
        except Exception:
            log.exception("tool failed")
            return ok({"content": [{"type": "text", "text": "Something broke on the server. Try again in a minute."}],
                       "isError": True})
    return {"jsonrpc": "2.0", "id": msg_id, "error": {"code": -32601, "message": f"Method not found: {method}"}}


def serve(api: Api, port: int, host: str = "127.0.0.1") -> ThreadingHTTPServer:
    class Handler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def send(self, code: int, body: bytes = b"", extra: dict | None = None) -> None:
            self.send_response(code)
            for key, value in {"Content-Type": "application/json", "Content-Length": str(len(body)),
                               "Connection": "close", **(extra or {})}.items():
                self.send_header(key, value)
            self.end_headers()
            self.wfile.write(body)

        def refuse(self, code: int, message: str = "", extra: dict | None = None) -> None:
            body = json.dumps({"jsonrpc": "2.0", "id": None, "error": {"code": -32600, "message": message}}).encode()
            self.send(code, body if message else b"", extra)

        def do_POST(self):  # noqa: N802
            # One request per connection: whatever we did not read can never be taken for the next request.
            self.close_connection = True
            if self.path.split("?")[0].rstrip("/") != "/mcp":
                return self.refuse(404)
            origin = self.headers.get("Origin")
            if origin is not None and not LOCAL_ORIGIN.fullmatch(origin.strip()):
                return self.refuse(403, "Calls from web pages are not accepted.")  # a browser sends Origin; Claude Code does not
            try:
                length = int(self.headers.get("Content-Length") or "")
            except ValueError:
                length = -1
            if length < 0:
                return self.refuse(400, "A Content-Length is required.")
            token = (self.headers.get("Authorization") or "").removeprefix("Bearer ").strip()
            user = api.user_for(token)
            if not user:
                return self.refuse(401, "A valid personal token is required.", {"WWW-Authenticate": "Bearer"})
            if length > MAX_BODY:
                return self.refuse(413, "That request is too large.")
            try:
                message = json.loads(self.rfile.read(length))
            except (ValueError, RecursionError):
                return self.refuse(400, "That is not JSON this server can read.")
            if isinstance(message, list):
                return self.refuse(400, "Batches are not supported: send one message per request.")
            if not isinstance(message, dict):
                return self.refuse(400, "A JSON-RPC message is an object.")
            try:
                reply = answer(api, user, message)
            except Exception:
                log.exception("mcp request failed")
                reply = {"jsonrpc": "2.0", "id": message.get("id"), "error": {"code": -32603, "message": "Internal error"}}
            if not reply:
                return self.send(202)
            self.send(200, json.dumps(reply).encode())

        def do_GET(self):  # noqa: N802
            self.send(405, extra={"Allow": "POST"})  # no server-to-client stream is offered

        do_DELETE = do_GET

        def log_message(self, fmt, *args):  # never log headers or bodies
            log.info("mcp %s", fmt % args)

    return ThreadingHTTPServer((host, port), Handler)

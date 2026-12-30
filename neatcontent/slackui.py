"""How one job looks in its Slack thread, using Slack's agent features with fallbacks:

1. status:   assistant.threads.setStatus "is thinking…" under the thread (no canned message).
2. progress: when Claude starts working (`step` records), a native streamed plan
             (chat.startStream, task_display_mode=plan): macro = plan title, one task per call
             (one task per meso step, its micro intents as lines; never tools or output).
             Fallback: one message updated in place with the intent tree (progress.blocks).
3. reply:    Claude's reply as Markdown, with feedback buttons; streamed into the plan message
             when there is one, else a normal message. Files follow in the thread.
"""
from __future__ import annotations

import re

import logging
import time

from . import feedback, progress

log = logging.getLogger("neatcontent.ui")

LOADING = ["is reading the thread…", "is reading how you write…", "is drafting…", "is checking the draft…"]


PING = re.compile(r"<[!@]([^>|]*)(?:\|([^>]*))?>")


def calm(value):
    """The same value with Slack's ping forms (<!channel>, <!here>, <@U123>, user groups) turned into
    plain words. The bot never needs to ping anyone, and text from a run must not be able to."""
    if isinstance(value, str):
        return PING.sub(lambda m: "@" + (m.group(2) or m.group(1)).replace("subteam^", ""), value) if "<" in value else value
    if isinstance(value, dict):
        return {k: calm(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [calm(v) for v in value]
    return value


class Calm:
    """Wraps the Slack client: every argument of every call passes through calm()."""

    def __init__(self, client):
        self._client = client

    def __getattr__(self, name):
        target = getattr(self._client, name)
        if not callable(target):
            return target
        return lambda *args, **kw: target(*calm(args), **calm(kw))


def feedback_blocks(job_key: str, draft: bool = True, more: list | tuple = ()) -> list[dict]:
    """Approve / Like / Dislike / Give feedback under a draft. Chat answers and failures get no buttons."""
    return feedback.draft_buttons(job_key, more) if draft else []


def task_status(call: dict) -> str:
    if call.get("event") != "done":
        return "in_progress"
    return "complete" if call.get("code") == 0 else "error"


def task_output(call: dict) -> str:
    if call.get("event") != "done":
        return "running…"
    mark = "" if call.get("code") == 0 else "✗ "
    parts = [call.get("note") or ("done" if call.get("code") == 0 else "failed")]
    if call.get("ms", 0) >= 1000:
        parts.append(f"{call['ms'] / 1000:.0f} s")
    return mark + " · ".join(parts)


class ThreadUI:
    def __init__(self, client, job, team: str = ""):
        self.client = client
        self.job = job
        self.team = team
        self.stream_ts = ""       # native streamed plan message
        self.fallback_ts = ""     # intent-tree message updated in place
        self.sent: dict = {}      # task id -> status already sent
        self.lines: dict = {}     # task id -> how many intent lines Slack already shows (it appends)
        self.final = False        # the job is over: nothing is still running
        self.macro = ""
        self.mode = "stream"      # stream | message | none

    def call(self, method: str, **body):
        return self.client.api_call(method, json=body)

    # 1. status ------------------------------------------------------------------------
    def status(self, text: str = "is thinking…", loading: list | None = None) -> None:
        self.status_at = time.time()
        try:
            body = {"channel_id": self.job.channel, "thread_ts": self.job.thread, "status": text}
            if text:
                body["loading_messages"] = loading or LOADING
            self.call("assistant.threads.setStatus", **body)
        except Exception as error:
            log.info("status not shown here: %s", getattr(error, "response", {}) and error.response.get("error"))
            if text and self.job.ts:
                try:
                    self.client.reactions_add(channel=self.job.channel, timestamp=self.job.ts, name="eyes")
                except Exception:
                    pass

    # 2. progress ----------------------------------------------------------------------
    def progress(self, records: list[dict], seconds: float) -> None:
        if not records:
            return
        macro, steps = progress.tree(records)
        calls = [c for s in steps for c in s["calls"]]
        if self.mode == "stream":
            try:
                self.stream(macro, calls)
                return
            except Exception as error:
                log.warning("streaming unavailable, using a message: %s", _err(error))
                self.mode = "message"
        if self.mode == "message":
            text, blocks = progress.blocks(records, "working", seconds)
            try:
                if self.fallback_ts:
                    self.client.chat_update(channel=self.job.channel, ts=self.fallback_ts, text=text, blocks=blocks)
                else:
                    self.fallback_ts = self.client.chat_postMessage(
                        channel=self.job.channel, thread_ts=self.job.thread, text=text, blocks=blocks)["ts"]
            except Exception as error:
                log.warning("progress message failed: %s", _err(error))
                self.mode = "none"

    def stream(self, macro: str, calls: list[dict]) -> None:
        """One plan task per meso step; its micro calls are the numbered lines of its output."""
        chunks = []
        if macro and macro != self.macro:
            chunks.append({"type": "plan_update", "title": macro[:200]})
            self.macro = macro
        steps: list[dict] = []
        for c in calls:
            if not steps or steps[-1]["meso"] != c.get("meso"):
                steps.append({"meso": c.get("meso", ""), "calls": []})
            steps[-1]["calls"].append(c)
        shown = steps[-50:]
        for i, st in enumerate(shown, 1):
            tid = f"s{i}"
            states = [task_status(c) for c in st["calls"]]
            if self.final:  # a call that never reported its end is over now too
                states = ["complete" if s == "in_progress" else s for s in states]
            elif i == len(shown) and "error" not in states[-1:]:
                # The job is still running: between calls (while Claude thinks) the newest step is
                # still the one in progress. Without this every task reads complete and the plan
                # shows a check mark mid-job.
                states.append("in_progress")
            status = "in_progress" if "in_progress" in states else ("error" if states[-1] == "error" else "complete")
            # Only the person-facing intents (micro), one per line. Slack appends a task's output,
            # so send only lines it has not shown yet. Repeats of the same intent show once.
            lines = []
            for c in st["calls"]:
                micro = (c.get("micro") or "").strip()
                if micro and (not lines or lines[-1] != micro):
                    lines.append(micro)
            new = lines[self.lines.get(tid, 0):]
            if self.sent.get(tid) == status and not new:
                continue
            chunk = {"type": "task_update", "id": tid, "title": st["meso"][:200], "status": status}
            if new:
                chunk["output"] = "".join(line + "\n" for line in new)[:3000]
                self.lines[tid] = len(lines)
            chunks.append(chunk)
            self.sent[tid] = status
        if not chunks:
            return
        if not self.stream_ts:
            body = {"channel": self.job.channel, "thread_ts": self.job.thread,
                    "task_display_mode": "plan", "chunks": chunks}
            if not self.job.channel.startswith("D"):
                body.update(recipient_user_id=self.job.user, recipient_team_id=self.team)
            self.stream_ts = self.call("chat.startStream", **body)["ts"]
            self.status()  # posting in the thread clears the status; keep the shimmer while it works
        else:
            self.call("chat.appendStream", channel=self.job.channel, ts=self.stream_ts, chunks=chunks)
            if time.time() - getattr(self, "status_at", 0) > 60:
                self.status()  # Slack drops an old status; refresh it while the job runs

    # 3. reply -------------------------------------------------------------------------
    def finish(self, records: list[dict], reply: str, ok: bool, seconds: float, job_key: str,
               draft: bool = True, more: list | tuple = ()) -> None:
        buttons = feedback_blocks(job_key, draft and ok, more)
        reply = reply.strip() or ("Done." if ok else "That didn't work. Try again, or ask for something smaller.")
        self.final = True
        if records:
            self.progress(records, seconds)  # last task states: nothing left spinning
        if self.stream_ts:
            try:
                self.call("chat.appendStream", channel=self.job.channel, ts=self.stream_ts,
                          chunks=[{"type": "markdown_text", "text": "\n\n" + reply[:11000]}])
                self.call("chat.stopStream", channel=self.job.channel, ts=self.stream_ts,
                          **({"blocks": buttons} if buttons else {}))
                self.status("")
                return
            except Exception as error:
                log.warning("stream stop failed: %s", _err(error))
        if self.fallback_ts:
            text, blocks = progress.blocks(records, "done" if ok else "failed", seconds)
            try:
                self.client.chat_update(channel=self.job.channel, ts=self.fallback_ts, text=text, blocks=blocks)
            except Exception:
                pass
        try:
            self.client.chat_postMessage(channel=self.job.channel, thread_ts=self.job.thread, text=reply[:3000],
                                         blocks=[{"type": "markdown", "text": reply[:11000]}] + buttons)
        except Exception as error:
            log.warning("rich reply failed, plain text: %s", _err(error))
            self.client.chat_postMessage(channel=self.job.channel, thread_ts=self.job.thread, text=reply[:3000])
        self.status("")


def _err(error) -> str:
    resp = getattr(error, "response", None)
    try:
        return resp.get("error") or type(error).__name__
    except Exception:
        return type(error).__name__

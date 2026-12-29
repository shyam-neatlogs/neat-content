"""Live progress for long work in Slack: one message that never looks stuck.

  Making the film   2 min 14 s
  done  Pictures  5 of 5, 38 s
  now   Moving shots  [##---]  2 of 5
            done  0-3 s  Kabir taps one key...    41 s
            now   3-5 s  Bolt throws laptops...   52 s so far
  next  Music and sounds
  +1:12  Shot 3: sent to the video model (veo-3.1)

The work calls step(), part() and log() from any thread; one thread here redraws the message every few
seconds, so the clock moves even while a model thinks and Slack's limit on edits is never reached.
"""
from __future__ import annotations

import logging
import textwrap
import threading
import time

log_ = logging.getLogger("neatcontent.live")

EVERY = 4.0        # seconds between edits: Slack allows about 50 a minute for the whole app
LOG_LINES = 6
WAIT, NOW, DONE, FAILED = "wait", "now", "done", "failed"
KEPT = "kept from before"  # the note of a part that was there already
ICON = {WAIT: ":white_small_square:", NOW: ":hourglass_flowing_sand:", DONE: ":white_check_mark:", FAILED: ":warning:"}


def clock(seconds: float) -> str:
    s = int(seconds)
    return f"{s // 60} min {s % 60:02d} s" if s >= 60 else f"{s} s"


def safe(text: str) -> str:
    for a, b in (("&", "&amp;"), ("<", "&lt;"), (">", "&gt;"), ("*", "\u2217"), ("_", "\u2017"), ("`", "'")):
        text = text.replace(a, b)
    return text


class Watch:
    """What long work tells us as it goes. This one listens and says nothing."""

    def step(self, number: int) -> None: ...
    def part(self, key, label: str, state: str = WAIT, note: str = "") -> None: ...
    def log(self, text: str) -> None: ...


class Message(Watch):
    def __init__(self, client, channel: str, thread: str, title: str, steps: list[str], every: float = EVERY, keep=None):
        """keep: a small file that remembers this message, so a restarted job goes on in it instead of starting a second one."""
        self.client, self.channel, self.thread, self.title, self.every = client, channel, thread, title, every
        self.steps = [{"name": s, "state": WAIT, "parts": {}, "from": 0.0, "took": 0.0} for s in steps]
        self.at, self.lines, self.keep, self.ts = -1, [], keep, ""
        if keep and keep.is_file():
            self.ts = keep.read_text().strip()
            self.lines.append("I restarted. Carrying on: finished parts are kept.")
        self.started = time.monotonic()
        self.lock, self.over = threading.RLock(), threading.Event()
        self.ended = ""
        self.thread_ = threading.Thread(target=self._tick, daemon=True)

    # what the work says -----------------------------------------------------------------------
    def step(self, number: int) -> None:
        with self.lock:
            if number <= self.at:
                return
            now = time.monotonic()
            for i, s in enumerate(self.steps):
                if i < number and s["state"] != DONE:
                    s["took"], s["state"] = (now - s["from"] if s["from"] else 0.0), DONE
            if number < len(self.steps):
                self.steps[number].update(state=NOW, **{"from": now})
            self.at = number
        if self.thread_.ident is None:
            self.show()
            self.thread_.start()

    def part(self, key, label: str, state: str = WAIT, note: str = "") -> None:
        with self.lock:
            if not 0 <= self.at < len(self.steps):
                return
            parts, now = self.steps[self.at]["parts"], time.monotonic()
            p = parts.setdefault(key, {"from": now, "took": 0.0, "state": WAIT})
            if state == NOW and p["state"] != NOW:
                p["from"] = now
            if state in (DONE, FAILED) and p["state"] not in (DONE, FAILED):
                p["took"] = now - p["from"]
            p.update(label=label, state=state, note=note)

    def log(self, text: str) -> None:
        with self.lock:
            s = int(time.monotonic() - self.started)
            self.lines.append(f"+{s // 60}:{s % 60:02d}  {textwrap.shorten(safe(text), 240, placeholder='…')}")

    def finish(self, line: str = "") -> None:
        """The last edit: the steps and how long they took, without the log. No line: it stopped, and the step it stopped at shows it."""
        with self.lock:
            self.ended = line or "Stopped"
            if not line and 0 <= self.at < len(self.steps):
                self.steps[self.at]["state"] = FAILED
        if self.keep:
            self.keep.unlink(missing_ok=True)
        self.over.set()
        if self.thread_.ident is not None:
            self.thread_.join(timeout=10)
            self.show()

    # what people see --------------------------------------------------------------------------
    def _tick(self) -> None:
        while not self.over.wait(self.every):
            self.show()

    def blocks(self) -> list[dict]:
        with self.lock:
            now, out = time.monotonic(), []
            took = clock(now - self.started)
            head = f"*{safe(self.title)}*   {took}" if not self.ended else f"*{safe(self.ended)}*   {took}"
            rows = [head]  # sent with "expand": Slack would fold a long list and hide the step that is running
            for i, s in enumerate(self.steps):
                parts = list(s["parts"].values())
                if s["state"] == DONE and not parts and s["took"] < 1:
                    continue  # there was nothing to do: a film without people has no characters to tick off
                done = sum(p["state"] in (DONE, FAILED) for p in parts)
                count = f"   {done} of {len(parts)}" if len(parts) > 1 else ""
                if s["state"] == NOW and not self.ended:
                    bar = f"   {'▰' * done}{'▱' * (len(parts) - done)}" if len(parts) > 1 else ""
                    rows.append(f"{ICON[NOW]} *{s['name']}*{bar}{count}")
                    for p in parts:
                        t = f"{clock(now - p['from'])} so far" if p["state"] == NOW else clock(p["took"]) if p["state"] in (DONE, FAILED) and p["took"] >= 1 else ""
                        tail = ", ".join(x for x in (p["note"], t) if x)
                        rows.append(f"\u2003\u2003{ICON[p['state']]} {safe(p['label'])[:90]}" + (f"   _{tail}_" if tail else ""))
                elif s["state"] == DONE and parts and all(p["note"] == KEPT for p in parts):
                    rows.append(f"{ICON[DONE]} {s['name']}   _{KEPT}_")
                elif s["state"] == DONE:
                    rows.append(f"{ICON[DONE]} {s['name']}{count}" + (f"   _{clock(s['took'])}_" if s["took"] >= 1 else ""))
                else:
                    rows.append(f"{ICON[FAILED if s['state'] == FAILED else WAIT]} {s['name']}{count if s['state'] == FAILED else ''}")
            text = ""
            for r in rows:  # a section holds 3000 characters
                if len(text) + len(r) > 2800:
                    out.append({"type": "section", "expand": True, "text": {"type": "mrkdwn", "text": text}})
                    text = ""
                text += ("\n" if text else "") + r
            out.append({"type": "section", "expand": True, "text": {"type": "mrkdwn", "text": text}})
            if self.lines and not self.ended:
                out.append({"type": "context", "elements": [{"type": "mrkdwn", "text": "\n".join(self.lines[-LOG_LINES:])}]})
            return out

    def show(self) -> None:
        try:
            if self.ts:
                self.client.chat_update(channel=self.channel, ts=self.ts, text=self.title, blocks=self.blocks())
            else:
                self.ts = self.client.chat_postMessage(channel=self.channel, thread_ts=self.thread, text=self.title, blocks=self.blocks())["ts"]
                if self.keep and not self.over.is_set():
                    self.keep.write_text(self.ts)
        except Exception as error:
            log_.warning("progress not shown: %s", type(error).__name__)

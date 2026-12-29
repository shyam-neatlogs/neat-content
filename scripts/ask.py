#!/usr/bin/env python3
"""Run one request exactly as the Slack listener would, without Slack: the reply prints here.

  scripts/ask.py --user U123 [--name Ajay] [--thread demo1] "write an X post about replay"

Use the same --thread again to continue a conversation (the bot resumes its session).
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
os.environ.setdefault("NEATCONTENT_HOME", str(Path.home() / "neat-content" / "data"))
os.environ.setdefault("NEATCONTENT_ALLOWED_USERS", "*")

from neatcontent import app, film, jobs, learn  # noqa: E402


class Console:
    """Stands in for the Slack client and prints what people would see."""

    def __init__(self, names: dict, history: Path):
        self.names, self.history = names, history

    def log(self, who: str, text: str, blocks=None) -> None:
        with open(self.history, "a") as fh:
            fh.write(json.dumps({"user": who, "text": text, "ts": f"{time.time():.6f}", "blocks": blocks or []}) + "\n")

    def messages(self) -> list[dict]:
        try:
            return [json.loads(l) for l in self.history.read_text().splitlines()]
        except OSError:
            return []

    def chat_postMessage(self, **kw):
        blocks = kw.get("blocks") or []
        text = next((b["text"] for b in blocks if b.get("type") == "markdown"), kw.get("text", ""))
        print("\n" + text)
        for b in blocks:
            if b.get("type") == "section":
                print("  " + b["text"]["text"].replace("\n", "\n  "))
            if b.get("type") == "actions":
                print("  buttons: " + " | ".join(e["text"]["text"] for e in b["elements"]))
        self.log("BOT", text, blocks)
        return {"ts": f"{time.time():.6f}"}

    def chat_update(self, **kw):
        print("  (message now reads) " + kw.get("text", ""))
        for b in kw.get("blocks") or []:
            if b.get("type") == "actions":
                print("  buttons: " + " | ".join(e["text"]["text"] for e in b["elements"]))
        self.log("BOT", kw.get("text", ""), kw.get("blocks"))
        return {"ts": kw.get("ts")}

    def chat_postEphemeral(self, **kw):
        print("  (only you see) " + kw.get("text", ""))

    def api_call(self, method, json=None):
        if method in ("chat.startStream", "chat.appendStream"):
            raise RuntimeError("no streaming on the console")  # use the plain progress message
        return {"ok": True, "ts": "0"}

    def reactions_add(self, **kw):
        pass

    def files_upload_v2(self, **kw):
        for f in kw.get("file_uploads") or []:
            print(f"  file: {f['file']}")

    def users_info(self, user):
        return {"user": {"profile": {"display_name": self.names.get(user, user)}}}

    def conversations_replies(self, **kw):
        return {"messages": [{"user": m["user"], "text": m["text"], "ts": m["ts"],
                              **({"bot_id": "B1"} if m["user"] == "BOT" else {})} for m in self.messages()]}


def films(bot) -> None:
    while bot.films.qsize():
        film.work(bot, bot.films.get())


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--user", required=True, help="Slack user ID of the person asking")
    parser.add_argument("--name", default="")
    parser.add_argument("--thread", default=time.strftime("cli-%H%M%S"))
    parser.add_argument("--press", help="press the newest button with this label instead of asking")
    parser.add_argument("ask", nargs="?", default="")
    a = parser.parse_args()
    home = Path(os.environ["NEATCONTENT_HOME"])
    home.mkdir(parents=True, exist_ok=True)
    problem = jobs.not_ready(home)  # the same gate as the Slack bot: no real run before the sandbox is proven
    if problem:
        raise SystemExit(problem)
    profile = home / "personas" / a.user / "profile.json"
    name = a.name or (json.loads(profile.read_text()).get("name") if profile.exists() else a.user)
    history = home / "cli" / f"{jobs.safe(a.thread)}.jsonl"
    history.parent.mkdir(parents=True, exist_ok=True)
    console = Console({a.user: name}, history)
    bot = app.Bot(console, home)
    bot.me = "BOT"
    ts = f"{time.time():.6f}"
    if a.press:
        for m in reversed(console.messages()):
            for el in [e for b in m.get("blocks") or [] if b.get("type") == "actions" for e in b["elements"]]:
                if el["text"]["text"].lower() == a.press.lower():
                    press = (lambda body: film.on_press(bot, body)) if el["action_id"].startswith("neatcontent_film_") else \
                        (lambda body: learn.on_press(bot, body)) if el["action_id"].startswith("neatcontent_learn_") else bot.on_feedback
                    press({"actions": [{**el, "action_ts": ts}], "user": {"id": a.user},
                                     "channel": {"id": "CLI"}, "message": {"ts": m["ts"], "thread_ts": a.thread,
                                                                           "blocks": m["blocks"]}})
                    if bot.queue.qsize():
                        bot.work_one()
                    films(bot)
                    return
        raise SystemExit(f"No button labelled {a.press!r} in thread {a.thread}.")
    if not a.ask:
        raise SystemExit("Give the request, or --press LABEL.")
    console.log(a.user, a.ask)
    bot.on_mention({"user": a.user, "channel": "CLI", "ts": ts, "thread_ts": a.thread, "text": a.ask})
    if not bot.queue.qsize():  # answered at once: a card, not a run
        return
    result = bot.work_one()
    films(bot)
    print(f"\n[{'ok' if result.ok else 'failed'} · {result.seconds} s · ${result.cost_usd} · "
          f"turns {result.debug.get('num_turns')} · denials {len(result.debug.get('permission_denials') or [])}]")
    for d in result.debug.get("permission_denials") or []:
        print("  denied:", d.get("tool_name"), json.dumps(d.get("tool_input"))[:300])
    if not result.ok:
        print(json.dumps(result.debug, indent=1)[:3000])


if __name__ == "__main__":
    main()

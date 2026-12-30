"""Run one approved prepared-film project in one Slack thread without another Socket Mode listener."""
from __future__ import annotations

import argparse
import fcntl
import json
import os
from pathlib import Path
import re
import time

from slack_sdk import WebClient
from slack_sdk.errors import SlackApiError

from . import prepared, slackui
from .app import may_ask
from .jobs import HOME


def command(text):
    # Slack can append a "Sent using" attribution to a user's own message.
    text = re.sub(r"\s*\*?Sent using\*? <@U[A-Z0-9]+>\s*$", "", text)
    text = re.sub(r"^@neat-content\b[ ,]*", "", text.strip(), flags=re.I)
    return " ".join(re.findall("[a-z0-9]+", text.lower().replace("’", "").replace("'", "")))


def action(stage, text):
    words = command(text)
    if stage == "new" and words == "were launching neatlogs show what happens behind the scenes make it funny":
        return "ask"
    if stage == "asked" and words == "go inside":
        return "plan"
    if stage == "planned" and words in ("make it", "render"):
        return "make"
    if stage == "planned" and words == "change":
        return "change"
    if stage == "delivered" and words in ("bhai paras ko ab rukne de", "let paras stop", "water break"):
        return "alternate"
    return None


def launch_request(message, owner):
    return (message.get("user") == owner and not message.get("bot_id") and not message.get("subtype")
            and message.get("thread_ts", message["ts"]) == message["ts"]
            and action("new", message.get("text", "")) == "ask")


def watch(client, channel, owner, minutes):
    """Pick up the next new launch brief only. Never replay an older request on startup."""
    oldest = f"{time.time():.6f}"
    deadline = time.monotonic() + minutes * 60
    while time.monotonic() < deadline:
        try:
            page = client.conversations_history(channel=channel, oldest=oldest, limit=100)
        except SlackApiError as error:
            if error.response.status_code != 429:
                raise
            time.sleep(int(error.response.headers.get("Retry-After", 60)))
            continue
        for msg in reversed(page["messages"]):
            if msg["ts"] > oldest and launch_request(msg, owner):
                return msg["ts"]
        if page["messages"]:
            oldest = max(oldest, page["messages"][0]["ts"])
        time.sleep(3)
    raise TimeoutError("No new launch brief from the selected requester")


class Thread:
    def __init__(self, client, folder, channel, ts, owner):
        self.client = slackui.Calm(client)
        self.folder, self.channel, self.ts, self.owner = folder, channel, ts, owner
        self.state_file = folder / f"{channel}-{ts}.json"
        self.state = json.loads(self.state_file.read_text()) if self.state_file.exists() else {
            "stage": "new", "last": "0", "owner": owner, "ending": "running", "files": []}
        if self.state["owner"] != owner:
            raise ValueError("This thread belongs to a different requester")

    def save(self, **updates):
        self.state.update(updates)
        tmp = self.state_file.with_suffix(".tmp")
        tmp.write_text(json.dumps(self.state))
        tmp.replace(self.state_file)

    def post(self, text):
        return self.client.chat_postMessage(channel=self.channel, thread_ts=self.ts, text=text)["ts"]

    def upload(self, path, title, comment):
        reply = self.client.files_upload_v2(file=str(path), filename=path.name, title=title,
                                            channel=self.channel, thread_ts=self.ts, initial_comment=comment)
        return reply["files"][0]["id"]

    def deliver(self, ending, event_ts):
        title = "Inside neatlogs — " + prepared.ENDING[ending][1]
        intro = "Changing only the last scene" if self.state["stage"] == "delivered" else "Checking the prepared scenes"
        status = self.post(f"*{title}* · {intro}…")
        def progress(note):
            self.client.chat_update(channel=self.channel, ts=status, text=f"*{title}* · {note}…")
            print(note, flush=True)

        output = prepared.render(self.folder, ending, progress)
        progress("Uploading the checked MP4")
        comment = ("Paras finally gets his water break. Same cut up to the last scene."
                   if ending == "break" else "Your launch video is ready. 🔥")
        # An ambiguous network failure at finalization must not automatically post a second file.
        self.save(upload_pending=ending)
        file_id = self.upload(output, title, comment)
        self.save(stage="delivered", last=event_ts, ending=ending, upload_pending=None,
                  files=self.state["files"] + [file_id])
        secs = round(prepared.frames(ending) / 24)
        self.client.chat_update(channel=self.channel, ts=status,
                                text=f"*{title}*   ·   {secs//60}:{secs%60:02d}   ·   1080p   ·   Render checked ✓")
        print("delivered", file_id, flush=True)

    def accept(self, msg):
        ts = msg["ts"]
        if (msg.get("user") != self.owner or msg.get("bot_id") or msg.get("subtype")
                or msg.get("thread_ts", self.ts) != self.ts or ts <= self.state["last"]):
            return
        if (ts == self.ts) != (self.state["stage"] == "new"):
            return
        op = action(self.state["stage"], msg.get("text", ""))
        if op == "ask":
            self.post("How far behind the scenes?")
            self.save(last=ts, stage="asked")
        elif op in ("plan", "change"):
            ending = self.state["ending"]
            if op == "change":
                ending = "break" if ending == "running" else "running"
            preview = self.folder / "storyboard.jpg"
            prepared.storyboard(self.folder, preview)
            self.upload(preview, "Inside neatlogs · Storyboard", prepared.plan(ending))
            self.save(last=ts, stage="planned", ending=ending)
        elif op == "make":
            self.deliver(self.state["ending"], ts)
        elif op == "alternate" and self.state["ending"] == "running":
            self.deliver("break", ts)
        if op:
            print(self.state["stage"], flush=True)

    def run(self, minutes):
        if self.state.get("upload_pending"):
            raise RuntimeError("Check the Slack thread before retrying an interrupted upload")
        deadline = time.monotonic() + minutes * 60
        while time.monotonic() < deadline:
            try:
                page = self.client.conversations_replies(channel=self.channel, ts=self.ts, limit=100)
            except SlackApiError as error:
                if error.response.status_code != 429:
                    raise
                time.sleep(int(error.response.headers.get("Retry-After", 60)))
                continue
            messages = page["messages"]
            if not messages or messages[0]["ts"] != self.ts or not launch_request(messages[0], self.owner):
                raise ValueError("Not the requested launch thread")
            for message in messages:
                self.accept(message)
            if self.state["stage"] == "delivered" and self.state["ending"] == "break":
                return
            time.sleep(3)
        raise TimeoutError("No further approval in this thread. Resume with the same arguments.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--channel", required=True)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--thread", help="Parent message timestamp to process or resume")
    mode.add_argument("--watch", action="store_true", help="Wait for the next new launch brief")
    parser.add_argument("--owner", required=True)
    parser.add_argument("--minutes", type=int, default=20)
    args = parser.parse_args()
    if not (re.fullmatch(r"[CG][A-Z0-9]+", args.channel) and args.minutes > 0
            and (args.watch or re.fullmatch(r"\d+\.\d{6}", args.thread))
            and re.fullmatch(r"U[A-Z0-9]+", args.owner) and may_ask(args.owner)):
        parser.error("Expected an allowed owner, channel ID and parent timestamp")
    folder = HOME / "prepared" / "inside-neatlogs"
    client = WebClient(token=os.environ["SLACK_BOT_TOKEN"], timeout=360)
    with (folder / "render.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        ts = args.thread or watch(client, args.channel, args.owner, args.minutes)
        print("Prepared project thread", ts, flush=True)
        Thread(client, folder, args.channel, ts, args.owner).run(args.minutes)


if __name__ == "__main__":
    main()

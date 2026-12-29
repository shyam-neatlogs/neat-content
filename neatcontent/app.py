"""Slack Socket Mode listener: a mention (channel, private channel, group DM) or a DM -> queued
content job with the whole thread as context -> thread reply with the draft and any files.

Env (set on the instance, never printed): SLACK_BOT_TOKEN, SLACK_APP_TOKEN,
NEATCONTENT_ALLOWED_USERS: unset, empty or "*" means anyone in the workspace; otherwise
comma-separated Slack user IDs.
"""
from __future__ import annotations

import json
import logging
import os
import queue
import re
import sys
import threading
import time
import urllib.request
from pathlib import Path

from . import choices, feedback, jobs, personas, progress, slackui
from .store import Store

log = logging.getLogger("neatcontent")

QUEUED = "Queued. {n} ahead of this one."
NOT_ALLOWED = "Sorry, I only take requests from approved people for now."

MAX_INPUT_FILES = 8
MAX_INPUT_BYTES = 20 * 1024 * 1024
INPUT_KINDS = ("image/", "application/pdf", "text/")
MAX_CONTEXT_CHARS = 30000


def allowed_users() -> set[str] | None:
    """None means anyone."""
    raw = os.environ.get("NEATCONTENT_ALLOWED_USERS", "").strip()
    if raw in ("", "*"):
        return None
    return {u.strip() for u in raw.split(",") if u.strip()}


def may_ask(user: str) -> bool:
    allowed = allowed_users()
    return allowed is None or user in allowed


class Bot:
    def __init__(self, client, home=jobs.HOME, runner=None, token=None):
        self.client = client
        self.home = home
        self.runner = runner
        self.token = token
        self.queue: queue.Queue[jobs.Job] = queue.Queue()
        self.busy = False
        self.names: dict[str, str] = {}
        self.me = None
        self.team = ""  # our workspace, from auth.test: streaming in channels needs it
        self.store = Store(Path(home))

    # ---- jobs survive a restart ------------------------------------------------------
    def pending_dir(self):
        path = Path(self.home) / "pending"
        path.mkdir(parents=True, exist_ok=True)
        return path

    def remember(self, job: jobs.Job) -> None:
        name = jobs.safe(f"{job.channel}-{job.ts or job.thread}") + ".json"
        (self.pending_dir() / name).write_text(json.dumps(job.__dict__))

    def forget(self, job: jobs.Job) -> None:
        name = jobs.safe(f"{job.channel}-{job.ts or job.thread}") + ".json"
        (self.pending_dir() / name).unlink(missing_ok=True)

    def resume(self) -> int:
        """Re-queue what was waiting or running when the bot last stopped, oldest first."""
        files = sorted(self.pending_dir().glob("*.json"), key=lambda p: p.stat().st_mtime)
        for path in files:
            try:
                job = jobs.Job(**json.loads(path.read_text()))
            except Exception:
                path.unlink(missing_ok=True)
                continue
            try:
                self.client.chat_postMessage(channel=job.channel, thread_ts=job.thread,
                                             text="I was restarted while on this. Picking it up again now.")
            except Exception:
                pass
            self.queue.put(job)
        return len(files)

    # Called from the Slack event handler; must return fast.
    def on_mention(self, event: dict, quiet: bool = False) -> None:
        user = event.get("user", "")
        channel = event["channel"]
        ts = event["ts"]
        thread = event.get("thread_ts") or ts
        if not may_ask(user):
            if not quiet:
                self.client.chat_postMessage(channel=channel, thread_ts=thread, text=NOT_ALLOWED)
            return
        ahead = self.queue.qsize() + (1 if self.busy else 0)
        job = jobs.Job(channel=channel, thread=thread, user=user, text=event.get("text", ""), ts=ts)
        job.team = event.get("team") or event.get("user_team") or self.team
        job.quiet = quiet
        if not quiet:
            self.follow(channel, thread)
        if quiet:
            pass  # stay silent until we know the message is for us
        elif ahead:  # only say something when the person would otherwise wait in silence
            self.client.chat_postMessage(channel=channel, thread_ts=thread, text=QUEUED.format(n=ahead))
        else:
            slackui.ThreadUI(self.client, job, job.team).status()
        self.remember(job)
        self.queue.put(job)

    # ---- threads the bot follows -----------------------------------------------------
    def following_path(self):
        return Path(self.home) / "following.json"

    def following(self) -> dict:
        try:
            return json.loads(self.following_path().read_text())
        except (OSError, ValueError):
            return {}

    def follow(self, channel: str, thread: str) -> None:
        data = self.following()
        data[f"{channel}:{thread}"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        Path(self.home).mkdir(parents=True, exist_ok=True)
        self.following_path().write_text(json.dumps(data))

    def on_message(self, event: dict) -> None:
        """A DM is a request without a mention; so is a reply in a thread the bot is part of."""
        if event.get("subtype") not in (None, "file_share") or event.get("bot_id"):
            return  # edits, joins and bot posts are not requests; a message with a file is
        if event.get("channel_type") == "im":
            self.on_mention(event)
            return
        thread = event.get("thread_ts")
        if not thread or thread == event.get("ts"):
            return  # top-level messages in channels need a mention
        if self.me and f"<@{self.me}>" in event.get("text", ""):
            return  # app_mention handles it
        if f"{event.get('channel')}:{thread}" in self.following():
            self.on_mention(event, quiet=True)

    def react(self, channel, ts, name):
        try:
            self.client.reactions_add(channel=channel, timestamp=ts, name=name)
        except Exception as error:  # reaction failures never block a job
            log.warning("reaction %s failed: %s", name, type(error).__name__)

    # ---- thread context -------------------------------------------------------------
    def name_of(self, user: str) -> str:
        if not user:
            return "someone"
        if user not in self.names:
            try:
                info = self.client.users_info(user=user)["user"]
                prof = info.get("profile", {})
                self.names[user] = prof.get("display_name") or prof.get("real_name") or info.get("name") or user
            except Exception:
                self.names[user] = user
        return self.names[user]

    def readable(self, text: str) -> str:
        return re.sub(r"<@([A-Z0-9]+)(?:\|[^>]*)?>", lambda m: "@" + self.name_of(m.group(1)), text or "")

    def thread_messages(self, job: jobs.Job) -> list[dict]:
        messages, cursor = [], None
        while True:
            kw = {"channel": job.channel, "ts": job.thread, "limit": 200}
            if cursor:
                kw["cursor"] = cursor
            page = self.client.conversations_replies(**kw)
            messages += page.get("messages", [])
            cursor = (page.get("response_metadata") or {}).get("next_cursor")
            if not cursor:
                return messages

    def download(self, f: dict, dest: Path) -> Path | None:
        url = f.get("url_private_download") or f.get("url_private")
        mime = f.get("mimetype", "")
        if not url or not self.token or not mime.startswith(INPUT_KINDS) or f.get("size", 0) > MAX_INPUT_BYTES:
            return None
        name = re.sub(r"[^A-Za-z0-9._-]", "_", f.get("name") or f.get("id", "file"))[:80]
        path = dest / f"{f.get('id', 'f')}-{name}"
        req = urllib.request.Request(url, headers={"Authorization": "Bearer " + self.token})
        with urllib.request.urlopen(req, timeout=60) as resp, open(path, "wb") as out:
            out.write(resp.read(MAX_INPUT_BYTES + 1)[:MAX_INPUT_BYTES])
        return path

    def context(self, job: jobs.Job) -> str:
        """The whole thread up to this request, as a transcript, with attached images and PDFs saved."""
        try:
            messages = self.thread_messages(job)
        except Exception as error:
            log.warning("could not read the thread: %s", type(error).__name__)
            return ""
        inputs = jobs.thread_dir(job, self.home) / "inputs"
        inputs.mkdir(parents=True, exist_ok=True)
        lines, saved = [], 0
        for m in messages:
            if job.ts and float(m.get("ts", 0)) > float(job.ts):
                break
            who = "neatcontent (you)" if m.get("bot_id") and m.get("user") in (self.me, None) else self.name_of(m.get("user", ""))
            text = self.readable(m.get("text", "")).strip()
            files = []
            for f in m.get("files", []) or []:
                path = None
                if saved < MAX_INPUT_FILES:
                    try:
                        path = self.download(f, inputs)
                    except Exception as error:
                        log.warning("download failed: %s", type(error).__name__)
                if path:
                    saved += 1
                    files.append(f"[attached {f.get('name')}: saved at {path}]")
                else:
                    files.append(f"[attached {f.get('name')} ({f.get('mimetype', 'file')}), not downloaded]")
            lines.append(f"{who}: {text}" + ("\n  " + "\n  ".join(files) if files else ""))
        transcript = "\n".join(lines)
        if len(transcript) > MAX_CONTEXT_CHARS:
            transcript = "[earlier messages cut]\n" + transcript[-MAX_CONTEXT_CHARS:]
        return transcript

    # ---- jobs -----------------------------------------------------------------------
    def work_one(self) -> jobs.Result:
        job = self.queue.get()
        self.busy = True
        started = time.monotonic()
        done = threading.Event()
        try:  # everything after the job is taken is inside: one bad job must never stop the worker
            job.user_name = job.user_name or self.name_of(job.user)
            path = jobs.thread_dir(job, self.home) / "progress" / f"{jobs.safe(job.ts or job.thread)}.jsonl"
            path.parent.mkdir(parents=True, exist_ok=True)
            ui = slackui.ThreadUI(self.client, job, self.team or job.team)
            if not job.quiet:
                ui.status()

            def watch():
                seen = -1
                while not done.wait(1.5):
                    size = path.stat().st_size if path.exists() else 0
                    if size != seen:
                        seen = size
                        ui.progress(progress.read(path), time.monotonic() - started)

            watcher = threading.Thread(target=watch, daemon=True)
            watcher.start()
            kwargs = {"runner": self.runner} if self.runner else {}
            result = jobs.run_job(job, self.home, context=self.context(job), progress=path, **kwargs)
            done.set()
            watcher.join(timeout=5)
            key = f"{job.channel}:{job.ts or job.thread}"
            if result.reply.strip() == jobs.NOREPLY and not result.files:
                ui.status("")
                return result  # not for us: say nothing
            is_draft = bool(result.drafts or result.files or "```" in result.reply)
            if result.drafts:
                self.store.save_drafts(job.user, job.channel, job.thread, result.debug.get("run", 0),
                                       jobs.clean_ask(job.text), result.drafts)
            ui.finish(progress.read(path), result.reply, result.ok, time.monotonic() - started, key, is_draft)
            self.deliver(job, result)
            return result
        except Exception as error:
            log.exception("job failed")
            try:
                self.client.chat_postMessage(channel=job.channel, thread_ts=job.thread,
                                             text="Something broke on my side. Try again in a minute.")
            except Exception:
                log.exception("could not report the failure")
            return jobs.Result(ok=False, reply=type(error).__name__)
        finally:
            done.set()
            self.forget(job)
            self.busy = False
            self.queue.task_done()

    def deliver(self, job: jobs.Job, result: jobs.Result) -> None:
        """The reply text is already in the thread (slackui.finish). Option images go only into the
        decision message (uploaded without sharing); every other file is posted in the thread."""
        doc = choices.load(result.out_dir) if result.out_dir else {}
        option_files = choices.images(doc) if doc.get("choices") else set()
        shown = [p for p in result.files if p.name not in option_files]
        hidden = [p for p in result.files if p.name in option_files]
        if shown:
            self.client.files_upload_v2(
                channel=job.channel, thread_ts=job.thread,
                file_uploads=[{"file": str(p), "filename": p.name, "title": p.stem} for p in shown])
        file_ids: dict[str, str] = {}
        if hidden:
            try:
                up = self.client.files_upload_v2(
                    file_uploads=[{"file": str(p), "filename": p.name, "title": p.stem} for p in hidden])
                for f in up.get("files") or []:
                    file_ids[f.get("name") or f.get("title")] = f["id"]
            except Exception as error:
                log.warning("private upload failed: %s", slackui._err(error))
        if doc.get("blocks"):
            try:
                self.client.chat_postMessage(channel=job.channel, thread_ts=job.thread,
                                             text="Details", blocks=doc["blocks"])
            except Exception as error:
                log.warning("extra blocks refused: %s", slackui._err(error))
        for rule in doc.get("remember") or []:  # a lasting preference they stated: saved only if they confirm
            try:
                self.client.chat_postMessage(channel=job.channel, thread_ts=job.thread,
                                             text=f"Remember this for next time? {rule}",
                                             blocks=feedback.remember_blocks(job.user, rule))
            except Exception as error:
                log.warning("remember question refused: %s", slackui._err(error))
        if doc.get("choices"):
            text, blocks = choices.message(doc, file_ids)
            for attempt in range(5):  # a just-uploaded file needs a moment before an image block takes it
                try:
                    self.client.chat_postMessage(channel=job.channel, thread_ts=job.thread, text=text, blocks=blocks)
                    return
                except Exception as error:
                    log.warning("choice message refused (try %d): %s", attempt + 1, slackui._err(error))
                    time.sleep(3)
            # images would not show: share them in the thread, then the buttons alone
            if hidden:
                self.client.files_upload_v2(
                    channel=job.channel, thread_ts=job.thread,
                    file_uploads=[{"file": str(p), "filename": p.name, "title": p.stem} for p in hidden])
            blocks = [b for b in blocks if b.get("type") != "image"]
            self.client.chat_postMessage(channel=job.channel, thread_ts=job.thread, text=text, blocks=blocks)

    def on_choice(self, body: dict) -> None:
        """A click on a choice button: mark it picked, then start the next round in the same thread."""
        action = (body.get("actions") or [{}])[0]
        user = (body.get("user") or {}).get("id", "")
        channel = (body.get("channel") or {}).get("id") or (body.get("container") or {}).get("channel_id")
        message = body.get("message") or {}
        thread = message.get("thread_ts") or message.get("ts")
        label = (action.get("text") or {}).get("text", "")
        if label == "Pick":  # the per-variant button: find the label from its section
            for b in message.get("blocks") or []:
                if (b.get("accessory") or {}).get("action_id") == action.get("action_id"):
                    label = b["text"]["text"].split("\n")[0].strip("*")
        if not channel or not thread or not may_ask(user):
            return
        try:
            self.client.chat_update(channel=channel, ts=message.get("ts"), text=f"{self.name_of(user)} picked {label}",
                                    blocks=choices.picked(message.get("blocks"), self.name_of(user), label))
        except Exception as error:
            log.warning("could not mark the choice: %s", type(error).__name__)
        self.on_mention({"user": user, "channel": channel, "ts": str(action.get("action_ts") or message.get("ts")),
                         "thread_ts": thread, "team": (body.get("team") or {}).get("id", ""),
                         "text": f"(picked {label}) {action.get('value', '')}"})

    def on_feedback(self, body: dict) -> None:
        """A press on Approve / Revise / Not right, on a reason, or on Remember / No / Undo."""
        action = (body.get("actions") or [{}])[0]
        aid, value = str(action.get("action_id", "")), str(action.get("value", ""))
        user = (body.get("user") or {}).get("id", "")
        channel = (body.get("channel") or {}).get("id") or (body.get("container") or {}).get("channel_id")
        message = body.get("message") or {}
        thread = message.get("thread_ts") or message.get("ts")
        if not channel or not thread or not may_ask(user):
            return
        name = self.name_of(user)

        def replace(line: str, blocks: list | None = None) -> None:
            try:
                self.client.chat_update(channel=channel, ts=message.get("ts"), text=line,
                                        blocks=blocks or feedback.without_buttons(message.get("blocks"), line))
            except Exception as error:
                log.warning("could not update the message: %s", slackui._err(error))

        def say(text: str, blocks: list | None = None) -> None:
            self.client.chat_postMessage(channel=channel, thread_ts=thread, text=text, **({"blocks": blocks} if blocks else {}))

        if aid == feedback.APPROVE:
            self.store.event(user, channel, thread, value, "approve")
            learned = self.learn_from_approval(user, name, channel, thread)
            replace(f":white_check_mark: Approved by {name}" + (". I saved what changed from my first draft." if learned else ""))
        elif aid == feedback.REVISE:
            self.store.event(user, channel, thread, value, "revise")
            self.follow(channel, thread)
            replace(f"{name} asked for changes")
            say(feedback.ASK_CHANGE)
        elif aid == feedback.BAD:
            self.store.event(user, channel, thread, value, "not_right")
            self.follow(channel, thread)
            replace(f"{name} said this is not right")
            say(feedback.ASK_WHY, feedback.why_blocks(value))
        elif aid.startswith(feedback.WHY):
            label, instruction = feedback.REASONS[min(int(aid[len(feedback.WHY):] or 0), len(feedback.REASONS) - 1)]
            self.store.event(user, channel, thread, value, "why", label)
            replace(f"{name}: {label}")
            self.on_mention({"user": user, "channel": channel, "thread_ts": thread,
                             "ts": str(action.get("action_ts") or message.get("ts")),
                             "team": (body.get("team") or {}).get("id", ""),
                             "text": f"(feedback on the last draft: {label}) {instruction}"})
        elif aid in (feedback.RULE_SAVE, feedback.RULE_SKIP):
            try:
                data = json.loads(value)
            except ValueError:
                return
            if data.get("u") != user:  # a rule about someone's writing is theirs to set
                try:
                    self.client.chat_postEphemeral(channel=channel, thread_ts=thread, user=user,
                                                   text="Only the person this is about can answer that.")
                except Exception:
                    pass
                return
            if aid == feedback.RULE_SKIP:
                replace("Not saved.", [feedback.note(f"Not saved: {data.get('r', '')}")])
                return
            folder = personas.ensure(self.home, user, name)
            rule_id = self.store.add_rule(user, data.get("r", ""), channel, thread)
            personas.write_rules(folder, self.store.rules(user))
            personas.changelog(folder, f'{name} confirmed a rule: "{data.get("r", "")}"')
            replace(f"Saved for {name}: {data.get('r', '')}", feedback.saved_blocks(name, data.get("r", ""), rule_id))
        elif aid == feedback.RULE_UNDO:
            rule = self.store.rule(int(value)) if value.isdigit() else None
            if not rule or rule["user"] != user:
                return
            self.store.set_rule(rule["id"], "undone")
            folder = personas.ensure(self.home, user, name)
            personas.write_rules(folder, self.store.rules(user))
            personas.changelog(folder, f'Removed a rule at {name}\'s request: "{rule["rule"]}"')
            replace("Removed.", [feedback.note(f"Removed: {rule['rule']}")])

    def learn_from_approval(self, user: str, name: str, channel: str, thread: str) -> bool:
        """When the approved draft differs from the first one, keep both and what the person said in
        between, in their voice folder. An approval with no changes teaches nothing and saves nothing."""
        folder = jobs.persona_dir(self.home, user)
        if not folder:
            return False
        by_platform: dict[str, list[dict]] = {}
        for d in self.store.drafts(user, channel, thread):
            by_platform.setdefault(d["platform"], []).append(d)
        saved = False
        for platform, rounds in by_platform.items():
            first, final = rounds[0], rounds[-1]
            if first["body"].strip() == final["body"].strip():
                continue
            said = [r["ask"] for r in rounds[1:] if r["ask"]]
            personas.save_contrast(folder, platform, f"{channel}-{thread}", first["body"], final["body"], said)
            personas.changelog(folder, f"Saved a first-draft-versus-approved pair for {platform} from a thread.")
            saved = True
        return saved

    def worker(self, pause: float = 2.0) -> None:
        while True:
            try:
                self.work_one()
            except Exception:  # work_one reports its own failures; this is the last line of defence
                log.exception("worker error")
                time.sleep(pause)


def main() -> None:
    logging.basicConfig(level=logging.INFO, stream=sys.stdout,
                        format="%(asctime)s %(levelname)s %(name)s %(message)s")
    from slack_bolt import App
    from slack_bolt.adapter.socket_mode import SocketModeHandler

    for name in ("SLACK_BOT_TOKEN", "SLACK_APP_TOKEN"):
        if not os.environ.get(name):
            raise SystemExit(f"{name} is not set on this instance.")
    allowed = allowed_users()
    log.info("requests from: %s", "anyone" if allowed is None else f"{len(allowed)} people")
    app = App(token=os.environ["SLACK_BOT_TOKEN"])
    bot = Bot(app.client, token=os.environ["SLACK_BOT_TOKEN"])
    try:
        me = app.client.auth_test()
        bot.me, bot.team = me["user_id"], me.get("team_id", "")
    except Exception:
        pass

    @app.event("app_mention")
    def handle(event):  # bolt acks events automatically
        bot.on_mention(event)

    @app.event("message")
    def message(event):
        bot.on_message(event)

    import re as _re

    @app.action(_re.compile(r"^neatcontent_choice"))
    def choice(ack, body):
        ack()
        bot.on_choice(body)

    @app.action(_re.compile(feedback.PATTERN))
    def pressed(ack, body):
        ack()
        bot.on_feedback(body)

    resumed = bot.resume()
    if resumed:
        log.info("picked up %d job(s) from before the restart", resumed)
    threading.Thread(target=bot.worker, daemon=True, name="jobs").start()
    log.info("neat-content bot connecting over Socket Mode")
    SocketModeHandler(app, os.environ["SLACK_APP_TOKEN"]).start()


if __name__ == "__main__":
    main()

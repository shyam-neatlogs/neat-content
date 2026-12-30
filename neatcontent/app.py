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
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

from . import briefs, camera, choices, crew, edit, engine, feedback, film, jobs, learn, mcp, personas, progress, slackui, suggestions, taste
from .store import Store

log = logging.getLogger("neatcontent")

QUEUED = "Queued. {n} ahead of this one."
PULSE = 45.0  # seconds between refreshes of "is thinking…": Slack drops a status after two minutes
NOT_ALLOWED = "Sorry, I only take requests from approved people for now."

MAX_INPUT_FILES = 8
MAX_INPUT_BYTES = 45 * 1024 * 1024
INPUT_KINDS = ("image/", "application/pdf", "text/", "video/mp4", "video/quicktime", "video/webm")
MAX_CONTEXT_CHARS = 30000
NOT_YOURS = "Only the person who asked for this can answer it. Mention me to get a draft of your own."
SAME_PIECE = 0.1  # share of words two drafts must have in common to count as the same piece, reworked


def slack_url(url: str) -> bool:
    """A file address on Slack itself. The bot's token is sent nowhere else."""
    try:
        parts = urllib.parse.urlparse(url or "")
        host = (parts.hostname or "").lower()
    except ValueError:
        return False
    return parts.scheme == "https" and (host == "slack.com" or host.endswith(".slack.com"))


class SlackOnly(urllib.request.HTTPRedirectHandler):
    """urllib repeats the Authorization header when it follows a redirect: never off Slack."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not slack_url(newurl):
            raise urllib.error.HTTPError(req.full_url, code, "redirect away from Slack refused", headers, fp)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def overlap(a: str, b: str) -> float:
    """How many of their longer words two texts share (0 to 1)."""
    one, two = ({w for w in re.findall(r"[a-z0-9']{4,}", t.lower())} for t in (a, b))
    return len(one & two) / len(one | two) if one | two else 1.0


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
        self.client = slackui.Calm(client)  # nothing the bot posts can ping a channel or a person
        self.home = home
        self.runner = runner
        self.token = token
        self.queue: queue.Queue[jobs.Job] = queue.Queue()
        self.busy = False
        self.films: queue.Queue[jobs.Job] = queue.Queue()  # films take minutes: they wait in a line of their own
        self.filming = None  # the film job being worked on
        self.names: dict[str, str] = {}
        self.me = None
        self.team = ""  # our workspace, from auth.test: streaming in channels needs it
        self.store = Store(Path(home))
        if engine.enabled():
            engine.init(self.store)
        self.active: dict[str, jobs.Job] = {}  # requests somebody is waiting on: queued or being worked on
        self.current = None  # the one being worked on
        self.showing = threading.RLock()  # a refresh must never bring back a status that was just cleared
        self.lock = threading.Lock()  # files more than one thread rewrites: following.json, a person's rules
        self.opener = urllib.request.build_opener(SlackOnly)

    # ---- nobody waits in front of a silent thread --------------------------------------
    @staticmethod
    def key(job: jobs.Job) -> str:
        return f"{job.channel}:{job.ts or job.thread}"

    def show(self, job: jobs.Job) -> None:
        """Under the thread: what is happening with this request right now."""
        with self.showing:
            if self.key(job) not in self.active:
                return  # finished in the meantime
            ui = slackui.ThreadUI(self.client, job, self.team or job.team)
            if job is self.current:
                ui.status()
                return
            with self.queue.mutex:
                before = next((i for i, j in enumerate(self.queue.queue) if j is job), 0)
            ahead = before + (1 if self.busy else 0)
            if ahead:
                text = "is finishing another request, yours is next…" if ahead == 1 else f"has {ahead} requests to finish before yours…"
                ui.status(text, [text])
            else:
                ui.status()

    def show_all(self) -> None:
        for job in list(self.active.values()):
            try:
                self.show(job)
            except Exception as error:
                log.warning("could not refresh a status: %s", type(error).__name__)

    def settle(self, job: jobs.Job, clear: bool = True) -> None:
        """The answer is here (or on its way, clear=False): stop refreshing this request's status."""
        with self.showing:
            if self.active.pop(self.key(job), None) and clear:
                slackui.ThreadUI(self.client, job, self.team or job.team).status("")

    def look(self, job: jobs.Job, on: bool) -> None:
        """Eyes on their message while we are on it: it shows in the channel too, with the thread closed."""
        try:
            (self.client.reactions_add if on else self.client.reactions_remove)(channel=job.channel, timestamp=job.ts, name="eyes")
        except Exception as error:  # a reaction never blocks a job
            log.info("eyes reaction: %s", slackui._err(error))

    def pulse(self, every: float = PULSE) -> None:
        while True:
            time.sleep(every)
            self.show_all()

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
            if job.kind == "draw":  # storyboards are gone
                path.unlink(missing_ok=True)
                continue
            if not job.quiet:  # a thread we only listen in may not be about us at all
                try:
                    self.client.chat_postMessage(channel=job.channel, thread_ts=job.thread,
                                                 text="I was restarted while on this. Picking it up again now.")
                except Exception:
                    pass
            if job.kind in film.KINDS:
                self.films.put(job)
                continue
            self.active[self.key(job)] = job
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
        if briefs.intercept(self, event, quiet):
            return
        if learn.on_message(self, event):
            return
        job = jobs.Job(channel=channel, thread=thread, user=user, text=event.get("text", ""), ts=ts)
        job.team = event.get("team") or event.get("user_team") or self.team
        job.quiet = quiet
        job.seen = event.get("type") in ("message", "app_mention")  # a press on a button is not a message
        self.enqueue(job)

    def enqueue(self, job):
        """Queue a validated request without interpreting embedded material as commands."""
        ahead = self.queue.qsize() + (1 if self.busy else 0)
        channel, thread, quiet = job.channel, job.thread, job.quiet
        self.remember(job)  # first: the request is kept whatever Slack does next
        self.active[self.key(job)] = job
        self.queue.put(job)
        try:
            if not quiet:
                self.follow(channel, thread)
                if ahead:
                    self.client.chat_postMessage(channel=channel, thread_ts=thread, text=QUEUED.format(n=ahead))
            # An untagged reply gets the same sign of life. It leaves nothing behind if it was not for us.
            self.show(job)  # after the message: posting in a thread clears its status
            if job.seen:
                self.look(job, True)
        except Exception as error:
            log.warning("could not acknowledge the request: %s", type(error).__name__)

    # ---- threads the bot follows -----------------------------------------------------
    def following_path(self):
        return Path(self.home) / "following.json"

    def following(self) -> dict:
        try:
            return json.loads(self.following_path().read_text())
        except (OSError, ValueError):
            return {}

    def follow(self, channel: str, thread: str) -> None:
        with self.lock:  # two requests at once must not lose each other's thread
            data = self.following()
            data[f"{channel}:{thread}"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
            Path(self.home).mkdir(parents=True, exist_ok=True)
            tmp = self.following_path().with_name("following.json.tmp")
            tmp.write_text(json.dumps(data))
            tmp.replace(self.following_path())

    def whisper(self, channel: str, thread: str, user: str, text: str) -> None:
        """A note only that person sees."""
        try:
            self.client.chat_postEphemeral(channel=channel, user=user, text=text, **({"thread_ts": thread} if thread else {}))
        except Exception as error:
            log.warning("could not send a private note: %s", type(error).__name__)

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
        if f.get("is_external") or f.get("mode") == "external" or not slack_url(url):
            return None  # a file that lives elsewhere (Drive, Dropbox): our token is not for them
        name = re.sub(r"[^A-Za-z0-9._-]", "_", f.get("name") or f.get("id", "file"))[:80]
        path = dest / f"{jobs.safe(str(f.get('id', 'f')))}-{name}"
        if path.is_symlink():
            return None
        req = urllib.request.Request(url, headers={"Authorization": "Bearer " + self.token})
        with self.opener.open(req, timeout=60) as resp:
            data = resp.read(MAX_INPUT_BYTES + 1)[:MAX_INPUT_BYTES]
        path.write_bytes(data)
        if mime.startswith("video/"):
            edit.contact_sheet(path)
        return path

    def context(self, job: jobs.Job) -> str:
        """The whole thread up to this request, as a transcript, with attached images and PDFs saved."""
        try:
            messages = self.thread_messages(job)
        except Exception as error:
            log.warning("could not read the thread: %s", type(error).__name__)
            return "[thread unavailable]" if engine.enabled() else ""
        jobs.thread_dir(job, self.home).mkdir(parents=True, exist_ok=True)
        inputs = jobs.plain_dir(jobs.thread_dir(job, self.home) / "inputs")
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
                    sheet = path.with_name(path.name + ".sheet.jpg")
                    files.append(f"[attached {f.get('name')}: saved at {path}]" + (f" [one picture every {edit.SHEET_EVERY} seconds of it: {sheet}]" if sheet.is_file() else ""))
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
        self.busy, self.current = True, job
        started = time.monotonic()
        done = threading.Event()
        result = None
        try:  # everything after the job is taken is inside: one bad job must never stop the worker
            if job.ref:
                if mcp.status(self.store, job.ref) == "cancelled":
                    return jobs.Result(ok=False, reply="cancelled")
                mcp.mark(self.store, job.ref, "running")
            briefs.followup(self, job)
            job.user_name = job.user_name or self.name_of(job.user)
            if job.kind == "learn":
                result = learn.work(self, job)
                return result
            path = jobs.thread_dir(job, self.home) / "progress" / f"{jobs.safe(job.ts or job.thread)}.jsonl"
            jobs.thread_dir(job, self.home).mkdir(parents=True, exist_ok=True)
            jobs.plain_dir(path.parent)
            ui = slackui.ThreadUI(self.client, job, self.team or job.team)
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
            scripted = job.kind in ("brief", "internal", "analysis", "suggestion")
            context = "" if scripted and (job.ts == job.thread or job.kind == "suggestion") else self.context(job)
            notes, clip, hooks = "", None, None
            if not scripted and camera.wanted(self.home, job):
                clip = camera.record(self, job, context, path)
            if not scripted and not clip:
                notes = film.who_is_there(self.home, job.user, job.user_name) + crew.scout(job, self.home, context, path, self.runner)
                hooks = crew.hooks(self, job, context, notes, path)
            if hooks:  # nothing is recorded or planned before they pick
                clip = jobs.Result(ok=True, reply=hooks.pop("reply"), seconds=time.monotonic() - started)
            elif not scripted and not clip:
                if jobs.FILM_ASK.search(job.text) or (jobs.thread_dir(job, self.home) / "hooks.json").exists():
                    notes += taste.of(self, job.user)
                notes += camera.for_film(self, job, crew.recordings(job, self.home) or camera.again(self.home, job), path)
            result = clip or jobs.run_job(job, self.home, context=context, progress=path, notes=notes, **kwargs)
            plan = None if clip or job.kind in ("brief", "suggestion", "analysis", "internal") else film.plan_in(self, job, result)
            if plan and not (result.out_dir / "change.json").exists():
                plan = film.better(self, job, result, plan, path)
            done.set()
            watcher.join(timeout=5)
            self.settle(job, clear=False)  # the reply clears it
            key = f"{job.channel}:{job.ts or job.thread}"
            if result.reply.strip() == jobs.NOREPLY and not result.files:
                ui.status("")
                return result  # not for us: say nothing
            if clip:
                ui.finish(progress.read(path), result.reply, result.ok, time.monotonic() - started, "", False)
                self.deliver(job, result, hooks or {})
                return result
            if job.kind in ("analysis", "internal"):
                ui.finish(progress.read(path), result.reply, result.ok, time.monotonic() - started, "", False)
                if job.kind == "internal":  # a long spec is a file, and it may ask something first
                    self.deliver(job, result, choices.load(result.out_dir) if result.out_dir else {})
                return result
            if plan:
                ui.finish(progress.read(path), result.reply, True, time.monotonic() - started, "", False)
                film.show_plan(self, job, result, plan)
                self.offer_rules(job, choices.load(result.out_dir))
                return result
            doc = choices.load(result.out_dir) if result.out_dir else {}
            options = bool(doc.get("choices") or doc.get("questions"))  # a pick between drafts comes first; the verdict buttons after it
            is_draft = bool(result.ok and not options and (result.drafts or result.files or "```" in result.reply))
            if job.company:
                ui.finish(progress.read(path), result.reply, result.ok, time.monotonic() - started, "", False)
                self.deliver(job, result, doc)
                if result.ok and not options:
                    briefs.after(self, job, result)
                return result
            if result.ok and result.drafts and not options:  # options and half-written files are not drafts
                self.store.save_drafts(job.user, job.channel, job.thread, result.debug.get("run", 0),
                                       jobs.clean_ask(job.text), result.drafts, key)
            if engine.enabled():
                complete = not context.startswith(("[thread unavailable]", "[earlier messages cut]"))
                engine.record(self, job, key, result, complete, doc.get("voice_hint"))
            ui.finish(progress.read(path), result.reply, result.ok, time.monotonic() - started,
                      feedback.draft_value(job.user, key), is_draft, learn.invite(self, job))
            self.deliver(job, result, doc)
            if engine.enabled() and result.ok and not options:
                try:
                    briefs.after(self, job, result)
                except Exception as error:
                    log.warning("publication form unavailable: %s",type(error).__name__)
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
            if job.ref and mcp.status(self.store, job.ref) == "running":
                try:
                    mcp.mark(self.store, job.ref, "done" if result and result.ok else "failed",
                             result or jobs.Result(ok=False, reply="Something broke on my side."))
                except Exception:
                    log.exception("could not record the job's end")
            self.forget(job)
            self.busy, self.current = False, None
            self.queue.task_done()
            try:
                self.settle(job)
                if job.seen:
                    self.look(job, False)
            except Exception:
                log.exception("could not clear the status")
            self.show_all()  # the others moved up one place

    def deliver(self, job: jobs.Job, result: jobs.Result, doc: dict | None = None) -> None:
        """The reply text is already in the thread (slackui.finish). Option images go only into the
        decision message (uploaded without sharing); every other file is posted in the thread.
        Each part is sent on its own: one refusal from Slack does not cost the person the rest."""
        if doc is None:
            doc = choices.load(result.out_dir) if result.out_dir else {}
        option_files = choices.images(doc) if doc.get("choices") else set()
        shown = [p for p in result.files if p.name not in option_files]
        hidden = [p for p in result.files if p.name in option_files]
        if shown:
            try:
                self.client.files_upload_v2(
                    channel=job.channel, thread_ts=job.thread,
                    file_uploads=[{"file": str(p), "filename": p.name, "title": p.stem} for p in shown])
            except Exception as error:
                log.warning("upload failed: %s", slackui._err(error))
                try:
                    self.client.chat_postMessage(channel=job.channel, thread_ts=job.thread,
                                                 text="I wrote it but could not attach the file here. Ask me again and I'll resend it.")
                except Exception:
                    log.warning("could not say the upload failed")
        file_ids: dict[str, str] = {}
        if hidden:
            try:
                up = self.client.files_upload_v2(
                    file_uploads=[{"file": str(p), "filename": p.name, "title": p.stem} for p in hidden])
                for f in up.get("files") or []:
                    file_ids[f.get("name") or f.get("title")] = f["id"]
            except Exception as error:
                log.warning("private upload failed: %s", slackui._err(error))
        self.offer_rules(job, doc)
        if doc.get("questions"):
            text, blocks = choices.ask(doc["questions"], job.user)
            self.client.chat_postMessage(channel=job.channel, thread_ts=job.thread, text=text, blocks=blocks)
            return
        if doc.get("choices"):
            text, blocks = choices.message(doc, file_ids, job.user)
            for attempt in range(5):  # a just-uploaded file needs a moment before an image block takes it
                try:
                    self.client.chat_postMessage(channel=job.channel, thread_ts=job.thread, text=text, blocks=blocks)
                    return
                except Exception as error:
                    log.warning("choice message refused (try %d): %s", attempt + 1, slackui._err(error))
                    time.sleep(3)
            # images would not show: share them in the thread, then the buttons alone
            if hidden:
                try:
                    self.client.files_upload_v2(
                        channel=job.channel, thread_ts=job.thread,
                        file_uploads=[{"file": str(p), "filename": p.name, "title": p.stem} for p in hidden])
                except Exception as error:
                    log.warning("upload failed: %s", slackui._err(error))
            blocks = [b for b in blocks if b.get("type") != "image"]
            self.client.chat_postMessage(channel=job.channel, thread_ts=job.thread, text=text, blocks=blocks)

    def offer_rules(self, job: jobs.Job, doc: dict) -> None:
        """A lasting wish they stated comes back as a question. Only their own press saves it."""
        rules = [] if job.company or job.kind == "suggestion" else doc.get("remember")
        for rule in rules or []:  # a lasting preference they stated: saved only if they confirm
            try:
                rule_id = self.store.add_rule(job.user, rule, job.channel, job.thread)  # waits as a question
                self.client.chat_postMessage(**({"channel": job.user} if engine.enabled() and not job.channel.startswith("D") else
                                                {"channel": job.channel, "thread_ts": job.thread}),
                                             text=f"Remember this for next time? {rule}",
                                             blocks=feedback.remember_blocks(rule_id, rule))
            except Exception as error:
                log.warning("remember question refused: %s", slackui._err(error))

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
        if choices.owner_of(action.get("block_id", "")) != user:  # the next round is written in the asker's voice
            self.whisper(channel, thread, user, NOT_YOURS)
            return
        try:
            self.client.chat_update(channel=channel, ts=message.get("ts"), text=f"{self.name_of(user)} picked {label}",
                                    blocks=choices.picked(message.get("blocks"), self.name_of(user), label))
        except Exception as error:
            log.warning("could not mark the choice: %s", type(error).__name__)
        self.on_mention({"user": user, "channel": channel, "ts": str(action.get("action_ts") or message.get("ts")),
                         "thread_ts": thread, "team": (body.get("team") or {}).get("id", ""),
                         "text": f"(picked {label}) {action.get('value', '')}"})

    def on_answers(self, body: dict) -> None:
        """Go on under our questions: show what was chosen, then start the next round with it."""
        action = (body.get("actions") or [{}])[0]
        if action.get("action_id") != choices.GO:
            return  # choosing an answer is not sending it
        user = (body.get("user") or {}).get("id", "")
        channel = (body.get("channel") or {}).get("id") or (body.get("container") or {}).get("channel_id")
        message = body.get("message") or {}
        thread = message.get("thread_ts") or message.get("ts")
        if not channel or not thread or not may_ask(user):
            return
        if action.get("value") != user:
            self.whisper(channel, thread, user, NOT_YOURS)
            return
        once = jobs.plain_dir(jobs.thread_dir(jobs.Job(channel=channel, thread=thread, user=user, text=""), self.home) / "answered") / jobs.safe(str(message.get("ts")))
        try:
            once.touch(exist_ok=False)  # two quick presses are one answer
        except FileExistsError:
            return
        chosen = choices.answers(body)
        try:
            self.client.chat_update(channel=channel, ts=message.get("ts"), text="Answered",
                                    blocks=[{"type": "section", "text": {"type": "plain_text", "text": f"{q}\n\u2192 {a}"[:2900]}} for q, a in chosen])
        except Exception as error:
            log.warning("could not mark the answers: %s", slackui._err(error))
        self.on_mention({"user": user, "channel": channel, "ts": str(action.get("action_ts") or message.get("ts")), "thread_ts": thread,
                         "team": (body.get("team") or {}).get("id", ""), "text": "(picked answers) " + " ".join(f"{q} {a}." for q, a in chosen)})

    def on_feedback(self, body: dict) -> None:
        """A press on Approve / Like / Dislike / Give feedback, on a reason, or on Remember / No / Undo."""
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

        if aid in (feedback.APPROVE, feedback.LIKE, feedback.REVISE, feedback.BAD) or aid.startswith(feedback.WHY):
            owner, job_key = feedback.owner_and_job(value)
            if owner != user:  # a verdict on a draft is the asker's to give
                self.whisper(channel, thread, user, NOT_YOURS)
                return
        if aid == feedback.APPROVE:
            self.store.event(user, channel, thread, job_key, "approve")
            film.liked(self, user, channel, thread, job_key)
            learned = self.learn_from_approval(user, name, channel, thread, job_key)
            replace(f":white_check_mark: Approved by {name}" + (". I saved what changed from my first draft." if learned else ""))
        elif aid == feedback.LIKE:
            self.store.event(user, channel, thread, job_key, "like")
            folder = jobs.persona_dir(self.home, user)
            for d in [d for d in self.store.drafts(user, channel, thread) if folder and d["job"] == job_key]:
                personas.save_liked(folder, d["platform"], f"{channel}-{job_key}", d["body"])
            film.liked(self, user, channel, thread, job_key)
            replace(f"{name} liked this", feedback.liked(message.get("blocks")))
        elif aid == feedback.REVISE:
            self.follow(channel, thread)
            try:  # the box closes by itself if they change their mind; the buttons stay until they send
                self.client.views_open(trigger_id=body.get("trigger_id"), view=feedback.box(channel, thread, value))
                return
            except Exception as error:
                log.warning("could not open the feedback box: %s", slackui._err(error))
            self.store.event(user, channel, thread, job_key, "revise")
            replace(f"{name} asked for changes")
            say(feedback.ASK_CHANGE)
        elif aid == feedback.BAD:
            self.store.event(user, channel, thread, job_key, "not_right")
            self.follow(channel, thread)
            replace(f"{name} disliked this")
            say(feedback.ASK_WHY, feedback.why_blocks(value))
        elif aid.startswith(feedback.WHY):
            reasons = feedback.reasons_for(value)
            label, instruction = reasons[min(int(aid[len(feedback.WHY):] or 0), len(reasons) - 1)]
            self.store.event(user, channel, thread, job_key, "why", label)
            replace(f"{name}: {label}")
            self.on_mention({"user": user, "channel": channel, "thread_ts": thread,
                             "ts": str(action.get("action_ts") or message.get("ts")),
                             "team": (body.get("team") or {}).get("id", ""),
                             "text": f"(feedback on the last draft: {label}) {instruction}"})
        elif aid in (feedback.RULE_SAVE, feedback.RULE_SKIP):
            # The button carries a number only. Whose rule it is, what it says and whether it is still
            # a question all come from the store, so no press can name a person or a rule of its own.
            rule = self.store.rule(int(value)) if value.isdigit() else None
            if not rule or rule["status"] != "pending":
                return
            if rule["user"] != user:  # a rule about someone's writing is theirs to set
                self.whisper(channel, thread, user, "Only the person this is about can answer that.")
                return
            if aid == feedback.RULE_SKIP:
                self.store.set_rule(rule["id"], "declined")
                replace("Not saved.", [feedback.note(f"Not saved: {rule['rule']}")])
                return
            with self.lock:  # the files mirror the store: one writer at a time
                self.store.set_rule(rule["id"], "active")
                folder = personas.ensure(self.home, user, name)
                personas.write_rules(folder, self.store.rules(user))
                personas.changelog(folder, f'{name} confirmed a rule: "{rule["rule"]}"')
            replace(f"Saved for {name}: {rule['rule']}", feedback.saved_blocks(name, rule["rule"], rule["id"]))
        elif aid == feedback.RULE_UNDO:
            rule = self.store.rule(int(value)) if value.isdigit() else None
            if not rule or rule["user"] != user or rule["status"] != "active":
                return
            with self.lock:
                self.store.set_rule(rule["id"], "undone")
                folder = personas.ensure(self.home, user, name)
                personas.write_rules(folder, self.store.rules(user))
                personas.changelog(folder, f'Removed a rule at {name}\'s request: "{rule["rule"]}"')
            replace("Removed.", [feedback.note(f"Removed: {rule['rule']}")])

    def on_feedback_text(self, user: str, view: dict) -> None:
        """What someone typed in the feedback box: shown in the thread, kept, and the next round starts."""
        channel, thread, value = (str(view.get("private_metadata", "")).split("\n") + ["", "", ""])[:3]
        words = (((view.get("state") or {}).get("values") or {}).get("words") or {}).get("words") or {}
        text = str(words.get("value") or "").strip()
        owner, job_key = feedback.owner_and_job(value)
        if not (channel and thread and text) or owner != user or not may_ask(user):
            return
        self.store.event(user, channel, thread, job_key, "feedback", text)
        self.client.chat_postMessage(channel=channel, thread_ts=thread, text=f"{self.name_of(user)}'s feedback: {text}"[:2900],
                                     blocks=[{"type": "section", "text": {"type": "plain_text", "emoji": True, "text": f"\U0001F4AC {self.name_of(user)}: {text}"[:2900]}}])
        self.on_mention({"user": user, "channel": channel, "thread_ts": thread, "ts": f"{time.time():.6f}", "team": self.team,
                         "text": text})

    def learn_from_approval(self, user: str, name: str, channel: str, thread: str, job_key: str) -> bool:
        """When the approved draft is a reworked version of an earlier one, keep the first, the approved
        one and what the person said in between, in their voice folder. It starts from the draft that
        was approved (not the newest in the thread) and walks back only while the earlier drafts are
        the same piece: a new topic in the same thread is not a correction. An approval with no
        changes teaches nothing and saves nothing."""
        if engine.enabled():
            try:
                engine.review(self, user, channel, thread, job_key)
            except Exception as error:
                log.warning("private review unavailable: %s", type(error).__name__)
            return False  # approval alone never commits a preference
        folder = jobs.persona_dir(self.home, user)
        if not folder:
            return False
        drafts = self.store.drafts(user, channel, thread)
        saved = False
        for final in [d for d in drafts if d["job"] == job_key]:
            chain = [final]
            for d in reversed([d for d in drafts if d["platform"] == final["platform"] and d["id"] < final["id"]]):
                if overlap(d["body"], final["body"]) < SAME_PIECE:
                    break
                chain.insert(0, d)
            first = chain[0]
            if first["body"].strip() == final["body"].strip():
                continue
            said = [feedback.said(d["ask"]) for d in chain[1:] if d["ask"]]
            personas.save_contrast(folder, final["platform"], f"{channel}-{thread}", first["body"], final["body"], said)
            personas.changelog(folder, f"Saved a first-draft-versus-approved pair for {final['platform']} from a thread.")
            saved = True
        return saved

    def film_worker(self, pause: float = 2.0) -> None:
        while True:
            job = self.films.get()
            self.filming = job
            try:
                film.work(self, job)
            except Exception:
                log.exception("film worker error")
                time.sleep(pause)
            finally:
                self.filming = None
                self.films.task_done()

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
    problem = jobs.not_ready(jobs.HOME)
    if problem:
        raise SystemExit(problem)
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

    @app.action(_re.compile(choices.ASKS))
    def answered(ack, body):
        ack()
        bot.on_answers(body)

    @app.action(_re.compile(feedback.PATTERN))
    def pressed(ack, body):
        ack()
        bot.on_feedback(body)

    @app.view(briefs.VIEW)
    def author_form(ack, body, view):
        user = (body.get("user") or {}).get("id", "")
        if wrong := briefs.problems(bot, user, view):
            ack(response_action="errors", errors=wrong)  # the form stays open with what they typed
            return
        ack()
        briefs.submit(bot, user, view)

    @app.view(feedback.VIEW)
    def typed(ack, body, view):
        ack()
        bot.on_feedback_text((body.get("user") or {}).get("id", ""), view)

    @app.action(_re.compile(film.PATTERN))
    def filming(ack, body):
        ack()
        if may_ask((body.get("user") or {}).get("id", "")):
            film.on_press(bot, body)

    @app.action(_re.compile(learn.PATTERN))
    def learning(ack, body):
        ack()
        if may_ask((body.get("user") or {}).get("id", "")):
            learn.on_press(bot, body)

    port = os.environ.get("NEATCONTENT_MCP_PORT", "")
    if port.isdigit():  # the same bot for Claude Code and other MCP clients; this machine only
        server = mcp.serve(mcp.Api(bot), int(port))
        threading.Thread(target=server.serve_forever, daemon=True, name="mcp").start()
        log.info("MCP on http://127.0.0.1:%s/mcp", port)
    resumed = bot.resume()
    if resumed:
        log.info("picked up %d job(s) from before the restart", resumed)
    if engine.enabled() and suggestions.enabled():
        threading.Thread(target=suggestions.worker, args=(bot,), daemon=True, name="suggestions").start()
    threading.Thread(target=bot.worker, daemon=True, name="jobs").start()
    threading.Thread(target=bot.pulse, daemon=True, name="pulse").start()
    threading.Thread(target=bot.film_worker, daemon=True, name="films").start()
    log.info("neat-content bot connecting over Socket Mode")
    SocketModeHandler(app, os.environ["SLACK_APP_TOKEN"]).start()


if __name__ == "__main__":
    main()

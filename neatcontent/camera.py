"""The Camera: fresh recordings of our real product, from dev.

An agent here decides the steps ("open alerts, click New alert") from pack/product and looks at pictures of what happened. A small
service on another machine does the steps in a browser that somebody signed in once, and films them (camera/camera.py). The agent
has no network and never sees the sign-in; the service knows a fixed list of steps and one site.

  "record how alerts work"      -> the clip, in the thread
  a film that needs a screen    -> the clip in the thread's inputs/, for the writer and the Editor
"""
from __future__ import annotations

import base64
import http.cookiejar
import json
import logging
import os
import re
import threading
import time
import urllib.parse
import urllib.request
from pathlib import Path

from . import crew, edit, hear, jobs

log = logging.getLogger("neatcontent.camera")

STEP = "Camera: record the real product"
WAKE = 150  # seconds for the camera machine to wake up
TURNS, LIMIT, MOST = 7, 420, 2  # looks at a take, seconds for a take, takes for one film
ASKS = re.compile(r"\b(?:re-?record|screen[- ]?record|record|capture|screen ?cast|screen ?shot|screen ?grab)\b(?! (?:label|deal|store))|"
                  r"\b(?:make|take|get|give|send|need|want|do)\b.{0,24}\b(?:recording|clip|screen ?cast|screen ?shot)s?\b", re.I)
MAKES = re.compile(r"\b(?:make|create|build|cut|edit|turn|produce|plan|need|want)\b.{0,60}\b(?:film|video|reel|movie|short|trailer|teaser|walk-?through|tutorial|explainer)\b", re.I | re.S)
STILL = re.compile(r"\bscreen ?(?:shot|grab)s?\b|\bpicture of\b", re.I)
SIGNED_OUT = "The Camera is signed out of dev, so I can't record right now. Shyam needs to sign it in again; it takes a minute. Then ask me again."
AWAY = "I couldn't reach the Camera just now, so nothing was recorded. Try again in a few minutes."


ONE = threading.Lock()  # the camera machine holds one take at a time, and several requests run side by side


class Trouble(Exception):
    """Why there is no recording, in words for the person."""


def ready() -> bool:
    return bool(os.environ.get("NEATCONTENT_CAMERA_URL") and os.environ.get("NEATCONTENT_CAMERA_SECRET"))


# ---- the other machine --------------------------------------------------------------------------
class Line:
    """Talks to the camera machine. The link carries its own pass; the secret is ours on top of it."""

    def __init__(self):
        url = urllib.parse.urlparse(os.environ["NEATCONTENT_CAMERA_URL"])
        self.root, self.link = f"{url.scheme}://{url.netloc}", url.geturl()
        self.open = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar())).open
        self.knocked = False

    def knock(self, head: dict, limit: int) -> None:
        """The machine may be asleep: the first knock wakes it, and we wait until somebody answers. Nothing is started by a knock."""
        end = time.monotonic() + WAKE
        while True:
            try:
                self.open(urllib.request.Request(self.link, headers=head), timeout=limit).read()
                break
            except urllib.error.HTTPError as error:
                if error.code == 404:  # the service has no front page, and that is an answer too
                    break
                if error.code not in (502, 503, 504) or time.monotonic() > end:
                    raise
            except OSError:  # no answer yet
                if time.monotonic() > end:
                    raise
            time.sleep(3)
        self.knocked = True

    def call(self, path: str, body: dict | None = None, limit: int = 40) -> bytes:
        head = {"X-Camera-Secret": os.environ["NEATCONTENT_CAMERA_SECRET"], "Content-Type": "application/json", "User-Agent": "neat-content"}
        if not self.knocked and "?" in self.link:  # the pass in the link becomes a cookie
            self.knock(head, limit)
        with self.open(urllib.request.Request(self.root + path, json.dumps(body).encode() if body is not None else None, head), timeout=limit) as r:
            return r.read()

    def do(self, body: dict, limit: int = 240) -> dict:
        """One round of steps. Waits for a take of somebody else to end."""
        end = time.time() + limit
        while True:
            name = json.loads(self.call("/run", body))["id"]
            while (doc := json.loads(self.call(f"/state/{name}"))).get("state") == "waiting":
                if time.time() > end:
                    raise Trouble(AWAY)
                time.sleep(1)
            if doc.get("why") == "busy" and time.time() < end:
                time.sleep(5)
                continue
            if doc.get("signed_out"):
                raise Trouble(SIGNED_OUT)
            if doc.get("state") != "done":
                raise Trouble(AWAY)
            return doc


# ---- a take -------------------------------------------------------------------------------------
def told(did: list[dict], doc: dict, folder: Path, turn: int) -> str:
    """What happened, for the agent: the steps, the pictures, and what is on the page now."""
    rows = ["The steps so far, all of them in the film:"] + [f"  {i}. {json.dumps(s)}" for i, s in enumerate(did, 1)]
    if doc.get("skipped"):
        rows.append("Left out because they were not there: " + "; ".join(doc["skipped"]))
    if doc.get("why"):
        rows.append(f"Then this went wrong: {doc['why']} The steps after it were not done.")
    if doc.get("refused"):
        rows.append("The browser refused to send: " + "; ".join(doc["refused"]))
    pictures = []
    for i, v in enumerate(doc.get("views") or [], 1):
        path = folder / f"turn-{turn}-{i:02d}.jpg"
        path.write_bytes(base64.b64decode(v["shot"]))
        pictures.append(f"  {path}   after {json.dumps(v['step'])}, at {v['at']} s")
    page = doc.get("page") or {}
    rows += ["Pictures of it, in order. Open them:"] + pictures if pictures else []
    rows += [f"The film is {doc.get('seconds', 0)} seconds long now. The page now: {page.get('url')}", "What is on it:"] + ["  " + line for line in page.get("seen", [])]
    return "\n".join(rows)


def take(bot, job: jobs.Job, goal: str, folder: Path, kind: str, context: str = "", note=lambda text: None) -> dict | None:
    """One recording, when the Camera is free. The time limit of a take starts when it is our turn."""
    if not ONE.acquire(blocking=False):
        note("Wait for the Camera to finish another recording")
        ONE.acquire()
    try:
        return film(bot, job, goal, folder, kind, context, note)
    finally:
        ONE.release()


def film(bot, job: jobs.Job, goal: str, folder: Path, kind: str, context: str, note) -> dict | None:
    """One recording. kind: "show" (for people), "full" (for a film) or "still". None: the agent says this is not for the Camera."""
    line, did, doc, take_, began, prompt = Line(), [], {}, "", time.time(), ""
    folder = jobs.plain_dir(folder)
    for old in folder.glob("turn-*.jpg"):
        old.unlink()
    say = ""
    try:
        for turn in range(1, TURNS + 1):
            if time.time() - began > LIMIT:
                raise Trouble("That took too long to record, so I stopped. Ask for a smaller part of it.")
            note("Read how it works" if turn == 1 else "Check the pictures")
            plan = crew.run("camera", f"The pack is the folder {jobs.PACK}.\n\n" + (f"The thread:\n{context[-6000:]}\n\n" if context else "") +
                            f"What they want to see:\n{goal}\n\nThey want {'one sharp picture: stop on the page it shows' if kind == 'still' else 'a recording'}.\n\n" +
                            (prompt or "Nothing is recorded yet. Answer with the steps."), folder, job, bot.home, 150, runner=getattr(bot, "runner", None))
            if not plan:
                if turn == 1 or not did:
                    raise Trouble("I couldn't work out how to record that. Say which page or feature you want to see.")
                plan = {"finish": True}
            if plan.get("pass"):
                return None
            say = whole(words(plan.get("say"), 1000), 260) or say
            if plan.get("stop"):
                raise Trouble(words(plan["stop"], 500))
            if plan.get("finish") and did:
                break
            steps = plan.get("steps")
            if not isinstance(steps, list) or not steps:
                raise Trouble("I couldn't work out how to record that. Say which page or feature you want to see.")
            if plan.get("restart") and take_:
                line.do({"take": take_, "drop": True})
                take_, did = "", []
            note(words(plan.get("now"), 80) or ("Start again, now I know the way" if plan.get("restart") else "Open dev and click through it"))
            doc = line.do({"take": take_, "steps": steps, "fps": 24 if kind == "full" else 30})
            take_ = doc.get("take") or take_
            did += [s for s in steps[:doc.get("at", 0)] if isinstance(s, dict)]
            prompt = told(did, doc, folder, turn)
        if not did:
            raise Trouble("I couldn't record that.")
        note("Put the recording together")
        doc = line.do({"take": take_, "finish": kind})
        take_ = ""
        if not doc.get("film"):
            raise Trouble(AWAY)
        out = folder / ("take.jpg" if kind == "still" else "take.mp4")
        out.write_bytes(line.call(doc["film"], limit=180))
        return {"file": out, "say": say, "seconds": doc.get("seconds", 0), "places": doc.get("places") or [], "steps": did}
    except Trouble:
        raise
    except Exception as error:
        log.warning("the camera failed: %s", str(error)[:300])
        raise Trouble(AWAY)
    finally:
        if take_:
            try:
                line.do({"take": take_, "drop": True}, 20)
            except Exception:
                pass


def words(value, limit: int) -> str:
    return re.sub(r"\s+", " ", value).strip()[:limit] if isinstance(value, str) else ""


def whole(text: str, limit: int) -> str:
    """Only whole sentences, as many as fit."""
    kept = ""
    for part in re.findall(r".+?(?:[.!?](?=\s|$)|$)", text):
        if kept and len(kept + part) > limit:
            break
        kept += part
    return kept.strip()[:limit]


# ---- in Slack -----------------------------------------------------------------------------------
def wanted(home: Path, job: jobs.Job) -> bool:
    """A recording, and not a film made of it. In a thread that is about a recording, everything else is asked to the agent too."""
    ask, folder = jobs.clean_ask(job.text), jobs.thread_dir(job, home)
    if not ready() or MAKES.search(ask) or re.search(r"\b(?:write|draft)\b", ask, re.I) or any((folder / "out").glob("*/film.json")):
        return False
    return bool(ASKS.search(ask)) or (folder / "camera" / "last.json").is_file()


def record(bot, job: jobs.Job, context: str, progress: Path | None) -> jobs.Result | None:
    """The clip as the answer. None: this message was not for the Camera."""
    ear, began, home = hear.Ear(progress, mark="c") if progress else None, time.monotonic(), Path(bot.home)
    note = (lambda text: ear.note(STEP, text)) if ear else lambda text: None
    folder = jobs.thread_dir(job, home) / "camera"
    ask, last = jobs.clean_ask(job.text), folder / "last.json"
    if last.is_file():
        old = json.loads(last.read_text())
        ask += f"\n\n(The recording you made before: {old['say']} Its steps: {json.dumps(old['steps'])})"
    kind = "still" if STILL.search(jobs.clean_ask(job.text)) else "show"
    try:
        got = take(bot, job, ask, folder, kind, context, note)
    except Trouble as why:
        return jobs.Result(ok=False, reply=str(why), seconds=time.monotonic() - began)
    if got is None:
        return None
    last.write_text(json.dumps({"say": got["say"], "steps": got["steps"]}))
    run = jobs.next_run(jobs.thread_dir(job, home))
    out = jobs.plain_dir(jobs.thread_dir(job, home) / "out" / str(run))
    name = re.sub(r"[^a-z0-9]+", "-", (got["say"] or "recording").lower()).strip("-")[:48].strip("-") or "recording"
    final = out / (name + got["file"].suffix)
    got["file"].rename(final)
    much = "" if kind == "still" else f" {round(got['seconds'])} seconds."
    return jobs.Result(ok=True, reply=f"{got['say'] or 'Here it is.'}{much} Recorded on our test site just now. Tell me what to change, or say \u201cmake a film with it\u201d.",
                       files=[final], out_dir=out, seconds=time.monotonic() - began, debug={"run": run})


def again(home: Path, job: jobs.Job) -> list[dict]:
    """A film is there, and the change they want needs a new recording."""
    ask, folder = jobs.clean_ask(job.text), jobs.thread_dir(job, home)
    if not ASKS.search(ask) or not any((folder / "out").glob("*/film.json")):
        return []
    return [{"name": f"new {jobs.next_run(folder)}", "goal": ask}]


def for_film(bot, job: jobs.Job, asks: list[dict], progress: Path | None) -> str:
    """Fresh recordings for a film, put where attached files are, and what the writer needs to know about them."""
    if not ready() or not asks:
        return ""
    ear, folder, rows, failed = hear.Ear(progress, film=True, mark="c") if progress else None, jobs.thread_dir(job, Path(bot.home)), [], []
    note = (lambda text: ear.note(STEP, text)) if ear else lambda text: None
    for a in asks[:MOST]:
        goal = words(a.get("goal"), 400)
        name = "camera-" + (re.sub(r"[^a-z0-9]+", "-", words(a.get("name"), 40).lower()).strip("-") or str(len(rows) + 1)) + ".mp4"
        if not goal:
            continue
        try:
            got = take(bot, job, goal, folder / "camera", "full", "", note)
        except Trouble as why:
            rows.append(f"- Not recorded: {goal}. {why} It is tried again with their next message in this thread.")
            failed.append(a)
            continue
        if got is None:
            continue
        real = jobs.plain_dir(folder / "inputs") / name
        got["file"].replace(real)
        edit.contact_sheet(real)
        moments = "; ".join(f"at {p['at']} s \u201c{p['what']}\u201d {p['box']}" for p in got["places"][:12])
        rows.append(f"- inputs/{name}, {got['seconds']} seconds: {got['say'] or goal}. One picture every {edit.SHEET_EVERY} seconds of it: {real}.sheet.jpg. Moments, with their place for `look`: {moments}")
    if failed:
        crew.owed(job, Path(bot.home), failed)
    if not rows:
        return ""
    return ("\n\nRecorded for this film just now on our own test site. It is real and current, but it is test data: its numbers are nobody's results.\n" + "\n".join(rows))

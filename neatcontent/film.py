"""Films in Slack: a plan people can read in seconds, a storyboard they can see, then the film.

  request -> the writer saves out/<n>/film.json -> plan card (times, picture, words, sound)
          -> storyboard: one picture per shot   -> [Make the film] or [Change something] -> film.mp4

This file reads the plan strictly, draws the cards and runs the steps. filmkit.py makes the media.
Only code here touches the media key: the writer never sees it. Pictures are kept by what they show,
so a change to one shot redraws one shot.
"""
from __future__ import annotations

import json
import logging
import math
import os
import re
import time
from pathlib import Path

from . import feedback, filmkit, jobs, live, slackui

log = logging.getLogger("neatcontent.film")

MAKE, REDRAW = "neatcontent_film_make", "neatcontent_film_draw"
PATTERN = r"^neatcontent_film_"
KINDS = ("draw", "film")  # jobs that wait in the film line, not in the line for drafts
MAX_SECONDS, MAX_SHOTS = 60, 24
WORDS_A_SECOND, BREATH = 2.3, 0.9  # measured on nine acted lines: 29.0 s real, 29.7 s by this rule


# ---- the plan ---------------------------------------------------------------------------------
def words(value, limit: int) -> str:
    return re.sub(r"\s+", " ", value).strip()[:limit] if isinstance(value, str) else ""


def voices(home: Path) -> dict:
    """Voices we may use: only those with a recorded agreement."""
    try:
        doc = json.loads((Path(home) / "voices.json").read_text())
    except (OSError, ValueError):
        return {}
    return {k: v for k, v in doc.items() if isinstance(v, dict) and v.get("voice_id") and v.get("agreement")}


def read(path: Path, allowed: dict, folder: Path | None = None) -> dict | None:
    """The plan the writer saved, with only the parts we know, and times that always add up."""
    try:
        if path.is_symlink() or not path.is_file() or path.stat().st_size > 200_000:
            return None
        doc = json.loads(path.read_text())
    except (OSError, ValueError):
        return None
    if not isinstance(doc, dict) or not isinstance(doc.get("shots"), list):
        return None
    cast = []
    for c in (doc.get("cast") if isinstance(doc.get("cast"), list) else [])[:6]:
        if isinstance(c, dict) and words(c.get("name"), 40):
            voice = words(c.get("voice"), 40).lower()
            cast.append({"name": words(c["name"], 40), "looks": words(c.get("looks"), 300), "voice": voice if voice in allowed else ""})
    names = {c["name"].lower(): c["name"] for c in cast}
    shots, at = [], 0.0
    for s in doc["shots"][:MAX_SHOTS]:
        if not isinstance(s, dict) or not words(s.get("see"), 600):
            continue
        line, who = words(s.get("line"), 300), names.get(words(s.get("who"), 40).lower(), "")
        if line and not who and cast:
            who = cast[0]["name"]
        kind = s.get("kind") if s.get("kind") in ("talk", "action", "screen") else ("talk" if line else "action")
        kind = "action" if kind == "talk" and not (line and who) else kind
        file = words(s.get("file"), 200)
        if kind == "screen":
            real = (Path(folder) / file) if folder and file else None
            if not real or not jobs.ours(real, Path(folder)) or real.suffix.lower() not in (".png", ".jpg", ".jpeg"):
                kind, file = "talk" if line and who else "action", ""
        try:
            seconds = float(s.get("seconds") or 3)
        except (TypeError, ValueError):
            seconds = 3.0
        need = len(line.split()) / WORDS_A_SECOND + BREATH if line else 0
        seconds = round(min(max(seconds if math.isfinite(seconds) else 3, need, 1.2), 8) * 2) / 2
        if at + seconds > MAX_SECONDS + 15:  # a little over is better than a story without its end
            break
        shots.append({"n": len(shots) + 1, "from": at, "to": at + seconds, "seconds": seconds, "kind": kind, "see": words(s["see"], 600),
                      "camera": words(s.get("camera"), 120), "who": who if line else "", "line": line, "how": words(s.get("how"), 60) if line else "",
                      "text": words(s.get("text"), 60), "sound": words(s.get("sound"), 120), "file": file,
                      "place": words(s.get("place"), 500)})
        at += seconds
    if len(shots) < 2:
        return None
    needs = [words(n, 200) for n in (doc.get("needs") if isinstance(doc.get("needs"), list) else []) if words(n, 200)][:4]
    return {"title": words(doc.get("title"), 80) or "Untitled film", "idea": words(doc.get("idea"), 400), "seconds": at,
            "ratio": "9:16" if doc.get("ratio") == "9:16" else "16:9", "world": words(doc.get("world"), 500),
            "style": words(doc.get("style"), 120) or "premium stylised 3D animated feature film", "music": words(doc.get("music"), 300),
            "cast": cast, "shots": shots, "needs": needs}


# ---- cards ------------------------------------------------------------------------------------
def clock(t: float) -> str:
    return f"{t:g}"


def escape(text: str) -> str:
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace("*", "\u2217").replace("_", "\u2017").replace("`", "'")


def shot_text(shot: dict, cast: dict) -> str:
    """One shot in the order a viewer meets it: when, what they see, what they hear."""
    lines = [f"*{clock(shot['from'])}\u2013{clock(shot['to'])} s*" + (f"   _{escape(shot['camera'])}_" if shot["camera"] else ""),
             f":clapper: {escape(shot['see'])}"]
    if shot["line"]:
        voice = (cast.get(shot["who"]) or {}).get("voice", "")
        how = f", {escape(shot['how'])}" if shot["how"] else ""
        lines.append(f":speech_balloon: *{escape(shot['who'] or 'Voice')}*{how}: \u201c{escape(shot['line'])}\u201d"
                     + (f"  ({escape(voice.title())}'s voice)" if voice and shot.get("first_line") else ""))
    if shot["text"]:
        lines.append(f":abc: Big words: *{escape(shot['text'])}*")
    if shot["sound"]:
        lines.append(f":sound: {escape(shot['sound'])}")
    return "\n".join(lines)[:2900]


def plan_card(plan: dict, value: str) -> tuple[str, list[dict]]:
    cast = {c["name"]: c for c in plan["cast"]}
    heard = set()
    for s in plan["shots"]:
        s["first_line"] = bool(s["line"]) and s["who"] not in heard
        heard.add(s["who"])
    shape = "tall, for reels" if plan["ratio"] == "9:16" else "wide"
    head = f"{clock(plan['seconds'])} seconds, {len(plan['shots'])} shots, {shape}"
    mrk = lambda t: {"type": "section", "text": {"type": "mrkdwn", "text": t[:2900]}}
    blocks = [{"type": "header", "text": {"type": "plain_text", "emoji": True, "text": plan["title"][:150]}},
              mrk(f"{escape(plan['idea'])}\n{head}")]
    setting = [f"*Where:* {escape(plan['world'])}"] if plan["world"] else []
    setting += [f"*{escape(c['name'])}:* {escape(c['looks'])}" for c in plan["cast"]]
    setting += [f"*Music:* {escape(plan['music'])}"] if plan["music"] else []
    if setting:
        blocks.append(mrk("\n".join(setting)))
    blocks.append({"type": "divider"})
    blocks += [mrk(shot_text(s, cast)) for s in plan["shots"]]
    if plan["needs"]:
        blocks += [{"type": "divider"}, mrk("*I still need from you:*\n" + "\n".join("\u2022 " + escape(n) for n in plan["needs"]))]
    blocks.append(buttons(value))
    return f"Film plan: {plan['title']}, {head}", blocks[:50]


def buttons(value: str) -> dict:
    return {"type": "actions", "elements": [feedback.button(MAKE, "Make the film", value, "primary"),
                                            feedback.button(feedback.REVISE, "Change something", value)]}


# ---- steps ------------------------------------------------------------------------------------
def folder_of(home: Path, job: jobs.Job) -> Path:
    return Path(home) / "films" / jobs.thread_dir(job, home).name


def plan_in(bot, job: jobs.Job, result: jobs.Result) -> dict | None:
    """The film plan a writing run left, if it left one."""
    source = result.out_dir / "film.json" if result.ok and result.out_dir else None
    return read(source, voices(bot.home), jobs.thread_dir(job, bot.home)) if source else None


def show_plan(bot, job: jobs.Job, result: jobs.Result, plan: dict) -> None:
    """Post the plan as a card and start drawing its pictures."""
    folder = folder_of(bot.home, job)
    folder.mkdir(parents=True, exist_ok=True)
    number = result.debug.get("run", 0)
    (folder / f"plan-{number}.json").write_text(json.dumps(plan, indent=1))
    value = feedback.draft_value(job.user, f"film:{number}")
    text, blocks = plan_card(plan, value)
    for card in cards(folder):
        if card["plan"] != number:
            line = f"Plan {card['plan']}, replaced by plan {number}"
            redo(bot, job.channel, card, line, [{"type": "context", "elements": [{"type": "plain_text", "text": line}]}])
    keep_cards(folder, [])
    post(bot, job.channel, job.thread, folder, number, text, blocks)
    if filmkit.ready() and queue(bot, "draw", job.user, job.channel, job.thread, number, job.team, job.ts):
        bot.client.chat_postMessage(channel=job.channel, thread_ts=job.thread, text="Another film is being made. I'll draw your storyboard right after it.")


# The messages of this thread that carry film buttons. Only the newest question keeps them: a button left
# behind on an older message would make the same film again, or an old plan.
def cards(folder: Path) -> list[dict]:
    try:
        return [c for c in json.loads((folder / "cards.json").read_text()) if isinstance(c, dict)]
    except (OSError, ValueError):
        return []


def keep_cards(folder: Path, found: list[dict]) -> None:
    (folder / "cards.json").write_text(json.dumps(found))


def redo(bot, channel: str, card: dict, text: str, blocks: list[dict]) -> None:
    try:
        bot.client.chat_update(channel=channel, ts=card["ts"], text=text, blocks=blocks)
    except Exception as error:
        log.warning("could not change an older message: %s", slackui._err(error))


def plain(bot, channel: str, found: list[dict], skip: str = "") -> None:
    """The same messages without their buttons."""
    for card in found:
        if card["blocks"] and card["ts"] != skip:  # no blocks: its buttons are gone already
            redo(bot, channel, card, card["text"], [b for b in card["blocks"] if b["type"] != "actions"])


def post(bot, channel: str, thread: str, folder: Path, number: int, text: str, blocks: list[dict]) -> None:
    """Ask with buttons, and take the buttons off what we asked before."""
    before = cards(folder)
    sent = bot.client.chat_postMessage(channel=channel, thread_ts=thread, text=text, blocks=blocks)
    plain(bot, channel, before)
    keep_cards(folder, [{"ts": sent["ts"], "plan": number, "text": text, "blocks": blocks}] + [{**c, "blocks": []} for c in before])


def queue(bot, kind: str, user: str, channel: str, thread: str, number: int, team: str = "", ts: str = "") -> int:
    job = jobs.Job(channel=channel, thread=thread, user=user, text=json.dumps({"plan": number}), ts=f"{ts or time.time()}.{kind}", team=team or bot.team, kind=kind)
    bot.remember(job)
    others = [j for j in [*list(bot.films.queue), bot.filming] if isinstance(j, jobs.Job)]
    ahead = sum((j.channel, j.thread) != (channel, thread) for j in others)  # your own storyboard is not somebody else's film
    bot.films.put(job)
    return ahead


def newest(folder: Path) -> int:
    return max((int(p.stem.split("-")[1]) for p in folder.glob("plan-*.json") if p.stem.split("-")[1].isdigit()), default=0)


def work(bot, job: jobs.Job) -> None:
    """One job from the film line: draw the storyboard, or make the film."""
    folder, number = folder_of(bot.home, job), int(json.loads(job.text)["plan"])
    say = lambda text, blocks=None: bot.client.chat_postMessage(channel=job.channel, thread_ts=job.thread, text=text, **({"blocks": blocks} if blocks else {}))
    ask = lambda text: post(bot, job.channel, job.thread, folder, number, text, [{"type": "section", "text": {"type": "plain_text", "text": text}}, buttons(feedback.draft_value(job.user, f"film:{number}"))])
    started, watch = time.monotonic(), None
    try:
        plan = json.loads((folder / f"plan-{number}.json").read_text())
        value = feedback.draft_value(job.user, f"film:{number}")
        if job.kind == "draw":
            if newest(folder) != number or (folder / f"film-{number}.asked").exists():
                return  # changed again, or already approved: the film run draws what it needs
            watch = live.Message(bot.client, job.channel, job.thread, "Drawing the storyboard", ["Characters", "One picture per shot", "Laying them out in order"],
                                 keep=folder / f"progress-draw-{number}")
            missing = filmkit.draw(plan, folder, jobs.thread_dir(job, bot.home), watch)
            watch.step(2)
            sheets = filmkit.storyboard(plan, folder, number)
            watch.step(3)
            watch.finish("Storyboard drawn")
            bot.client.files_upload_v2(channel=job.channel, thread_ts=job.thread, file_uploads=[
                {"file": str(p), "filename": f"storyboard-{i}.png", "title": f"{plan['title']}, storyboard {i}"} for i, p in enumerate(sheets, 1)])
            if newest(folder) == number and not (folder / f"film-{number}.asked").exists():
                note = f" I couldn't draw shot {', '.join(map(str, missing))}; I'll try again when the film is made." if missing else ""
                text = f"This is how it will look.{note} Make it, or change something?"
                ask(text)
            return
        watch = live.Message(bot.client, job.channel, job.thread, f"Making \u201c{plan['title']}\u201d", filmkit.STEPS, keep=folder / f"progress-film-{number}")
        film, stills = filmkit.make(plan, folder, jobs.thread_dir(job, bot.home), voices(bot.home), number, watch)
        watch.step(len(filmkit.STEPS))
        watch.finish("Film made")
        minutes = max(1, round((time.monotonic() - started) / 60))
        bot.client.files_upload_v2(channel=job.channel, thread_ts=job.thread, file_uploads=[{"file": str(film), "filename": f"{jobs.safe(plan['title'].replace(' ', '-').lower())}.mp4", "title": plan["title"]}])
        text = f"Here's the film. It took {minutes} minute{'s' if minutes > 1 else ''}."
        if stills:
            text += f" Shot {', '.join(map(str, stills))} is a still picture with a slow zoom, because the video model failed on it."
        say(text, [{"type": "section", "text": {"type": "plain_text", "text": text}}] + feedback.draft_buttons(value))
        bot.store.event(job.user, job.channel, job.thread, f"film:{number}", "film_made", str(round(time.monotonic() - started)))
    except filmkit.Trouble as problem:
        log.warning("film stopped: %s", problem)
        ask(str(problem))
    except Exception:
        log.exception("film failed")
        ask("The film stopped before it was finished. Finished parts are kept, so trying again is quicker.")
    finally:
        if watch and not watch.over.is_set():
            watch.finish()
        (folder / f"film-{number}.asked").unlink(missing_ok=True) if job.kind == "film" else None
        bot.forget(job)


def on_press(bot, body: dict) -> None:
    action = (body.get("actions") or [{}])[0]
    owner, key = feedback.owner_and_job(str(action.get("value", "")))
    user = (body.get("user") or {}).get("id", "")
    channel = (body.get("channel") or {}).get("id") or (body.get("container") or {}).get("channel_id")
    message = body.get("message") or {}
    thread = message.get("thread_ts") or message.get("ts")
    number = key.removeprefix("film:")
    if not channel or not thread or not number.isdigit():
        return
    if owner != user:
        bot.whisper(channel, thread, user, "Only the person who asked for this film can start it.")
        return
    folder = folder_of(bot.home, jobs.Job(channel=channel, thread=thread, user=user, text=""))
    if newest(folder) != int(number):
        bot.whisper(channel, thread, user, "There's a newer plan below. Use the buttons on that one.")
        return
    if not filmkit.ready():
        bot.whisper(channel, thread, user, "I can plan films here, but the film maker isn't connected yet.")
        return
    asked = folder / f"film-{number}.asked"
    try:
        asked.touch(exist_ok=False)  # two presses, or a press on both messages, make one film
    except FileExistsError:
        bot.whisper(channel, thread, user, "Already on it.")
        return
    bot.store.event(user, channel, thread, key, "film_approved")
    bot.follow(channel, thread)
    line = f":white_check_mark: {bot.name_of(user)} approved this plan"
    try:
        bot.client.chat_update(channel=channel, ts=message.get("ts"), text=line, blocks=feedback.without_buttons(message.get("blocks"), line))
    except Exception as error:
        log.warning("could not mark the approval: %s", slackui._err(error))
    plain(bot, channel, cards(folder), skip=message.get("ts"))
    keep_cards(folder, [{**c, "blocks": []} for c in cards(folder)])
    ahead = queue(bot, "film", user, channel, thread, int(number), (body.get("team") or {}).get("id", ""))
    if ahead:
        bot.client.chat_postMessage(channel=channel, thread_ts=thread, text=f"In line. {ahead} ahead of this film.")

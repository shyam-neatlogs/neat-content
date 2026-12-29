"""Films in Slack: a plan anyone can picture while reading it, then the finished film.

  request -> the writer saves out/<n>/film.json -> plan card, scene by scene -> [Make it] or [Change] -> film.mp4

This file reads the plan strictly, draws the card and runs the steps. filmkit.py makes the parts, edit.py cuts them.
Only code here touches the media key: the writer never sees it. Parts are kept by what they show,
so a change to one shot makes one shot again.
"""
from __future__ import annotations

import json
import logging
import math
import os
import re
import time
from pathlib import Path

from . import edit, feedback, filmkit, jobs, live, people, slackui

log = logging.getLogger("neatcontent.film")

MAKE = "neatcontent_film_make"
PATTERN = r"^neatcontent_film_"
KINDS = ("film",)  # jobs that wait in the film line, not in the line for drafts
MAX_SECONDS, MAX_SHOTS = 60, 24
WORDS_A_SECOND, BREATH = 2.3, 0.9  # measured on nine acted lines: 29.0 s real, 29.7 s by this rule
SHOTS = ("talk", "action", "screen", "card", "end")
STYLE = "bold inked graphic novel, like the cover art of a blockbuster game: confident black ink lines, painted colour, hard film light"
SCREENS = Path(__file__).resolve().parents[1] / "pack" / "screens"  # real product screens anybody may use in a film
PICTURES, RECORDINGS = (".png", ".jpg", ".jpeg"), (".mp4", ".mov", ".webm")

OLD = "This plan is from an older version of me. Reply \u201cplan it again\u201d and I'll make a new one."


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


def number(value, least: float, most: float, otherwise: float) -> float:
    try:
        value = float(value)
    except (TypeError, ValueError, OverflowError):
        return otherwise
    return min(max(value, least), most) if math.isfinite(value) else otherwise


def known(value, among, otherwise: str) -> str:
    return value if isinstance(value, str) and value in among else otherwise


def old(plan: dict) -> bool:
    """A plan card from before the film maker changed: its shots lack what we need now."""
    return any("tell" not in s or "enter" not in s for s in plan["shots"])


def screen(file: str, folder: Path | None) -> Path | None:
    """The real product screen a shot names: attached in the thread, or one of ours. Never anything else."""
    for name_, root in (("inputs/", folder), ("screens/", SCREENS.parent)):
        if root and file.startswith(name_):
            real = Path(root) / file
            if jobs.ours(real, Path(root) / name_.strip("/")) and real.suffix.lower() in PICTURES + RECORDINGS:
                return real
    return None


def places(value, file: str) -> list[list[float]]:
    """Where the camera goes on a screen: parts of its width and height, or the names our own screens have for them."""
    known = {}
    if file.startswith("screens/"):
        try:
            known = json.loads((SCREENS / "index.json").read_text()).get(file.removeprefix("screens/"), {}).get("places", {})
        except (OSError, ValueError, AttributeError):
            pass
    out = []
    for v in (value if isinstance(value, list) else [])[:12]:
        v = known.get(v) if isinstance(v, str) else v
        if isinstance(v, list) and len(v) == 4 and all(isinstance(n, (int, float)) and 0 <= n <= 1 for n in v) and v[2] > 0.01 and v[3] > 0.01:
            out.append([v[0], v[1], min(v[2], 1 - v[0]), min(v[3], 1 - v[1])])
    return [v for v in out if v[2] > 0.01 and v[3] > 0.01][:3]


def score(value) -> dict | None:
    """Before and after as "4 of 13": the only two numbers a card may draw."""
    if not isinstance(value, dict) or not (edit.two(words(value.get("before"), 20)) and edit.two(words(value.get("after"), 20))):
        return None
    return {k: words(value.get(k), 40) for k in ("before", "after", "before_label", "after_label")}


def read(path: Path, allowed: dict, folder: Path | None = None, faces: dict | None = None) -> dict | None:
    """The plan the writer saved, with only the parts we know, and times that always add up."""
    try:
        if path.is_symlink() or not path.is_file() or path.stat().st_size > 200_000:
            return None
        doc = json.loads(path.read_text())
    except (OSError, ValueError, RecursionError):
        return None
    if not isinstance(doc, dict) or not isinstance(doc.get("shots"), list):
        return None
    cast = []
    for c in (doc.get("cast") if isinstance(doc.get("cast"), list) else [])[:6]:
        if isinstance(c, dict) and words(c.get("name"), 40):
            who = words(c.get("person"), 40).lower()
            who = who if who in (faces or {}) else ""
            voice = words(c.get("voice"), 40).lower() or who
            cast.append({"name": words(c["name"], 40), "person": who, "looks": (faces[who].get("looks") if who else "") or words(c.get("looks"), 300),
                         "voice": voice if voice in allowed else "", "role": words(c.get("role"), 40)})
    names = {c["name"].lower(): c["name"] for c in cast}
    shots, at, missing = [], 0.0, []
    for s in doc["shots"][:MAX_SHOTS]:
        if not isinstance(s, dict):
            continue
        see, tell = words(s.get("see"), 600), words(s.get("tell"), 220)
        line, who = words(s.get("line"), 300), names.get(words(s.get("who"), 40).lower(), "")
        if line and not who and cast:
            who = cast[0]["name"]
        kind = s.get("kind") if s.get("kind") in SHOTS else ("talk" if line else "action")
        kind = "action" if kind == "talk" and not (line and who) else kind
        text, file, numbers = words(s.get("text"), 60), words(s.get("file"), 200), None
        if kind == "screen" and not screen(file, folder):  # never drawn instead: the person is asked for it
            missing.append(file.rsplit("/", 1)[-1] or tell or "a screen")
            kind = "talk" if line and who else "action"
        if kind == "card":
            numbers = score(s.get("score"))
            if not numbers and not text:
                continue
        if kind == "end":
            text = text or "The fastest path from failure to fix."
        if kind in ("talk", "action") and not (see or tell):
            continue
        least = 2.5 if kind == "end" or numbers else 0.8 if kind == "card" else 1.2  # a number has to finish counting, whatever is said over it
        need = max(len(line.split()) / WORDS_A_SECOND + BREATH if line else 0, least)
        seconds = math.ceil(max(number(s.get("seconds") or 3, 0.8, 8, 3), min(need, 8)) * 4) / 4
        if at + seconds > MAX_SECONDS + 15:  # a little over is better than a story without its end
            break
        real = kind == "screen"
        shots.append({"n": len(shots) + 1, "from": at, "to": at + seconds, "seconds": seconds, "kind": kind, "scene": words(s.get("scene"), 50),
                      "tell": tell, "see": see or tell, "camera": words(s.get("camera"), 120), "who": who if line else "",
                      "line": line, "how": words(s.get("how"), 60) if line else "", "text": text, "score": numbers,
                      "tone": known(s.get("tone"), edit.TONES, "dark"), "sound": words(s.get("sound"), 120), "place": words(s.get("place"), 500),
                      "enter": known(s.get("enter"), edit.ENTER, "cut"), "music": "off" if s.get("music") == "off" else "",
                      "file": file if real else "", "look": places(s.get("look"), file) if real else [],
                      "cursor": names.get(words(s.get("cursor"), 40).lower(), "") if real else "", "click": real and s.get("click") is True,
                      "from_second": number(s.get("from_second"), 0, 3600, 0) if real else 0, "speed": number(s.get("speed"), 0.25, 8, 1) if real else 1})
        at += seconds
    if len(shots) < 2:
        return None
    needs = [words(n, 200) for n in (doc.get("needs") if isinstance(doc.get("needs"), list) else []) if words(n, 200)][:4]
    needs = ([f"I can't use the screen \u201c{m}\u201d. Attach it as a PNG, JPG, MP4, MOV or WEBM." for m in missing] + needs)[:4]
    return {"title": words(doc.get("title"), 80) or "Untitled film", "idea": words(doc.get("idea"), 400), "seconds": at,
            "ratio": "9:16" if doc.get("ratio") == "9:16" else "16:9", "world": words(doc.get("world"), 500),
            "style": words(doc.get("style"), 200) or STYLE, "music": words(doc.get("music"), 300),
            "cast": cast, "shots": shots, "needs": needs, "missing": missing}


def bare(text: str) -> str:
    return re.sub(r"[^\w]+", " ", text.lower()).strip()


def left_out(plan: dict, ask: str) -> list[str]:
    """Lines the person wrote in quotes that nobody says in the plan. A script is kept word for word, or we say so."""
    said = f" {bare(' '.join(s['line'] for s in plan['shots']))} "
    shown = f" {bare(' '.join(s['text'] for s in plan['shots']))} "
    quotes = re.findall(r"[\u201c\"]([^\u201c\u201d\"]{4,300})[\u201d\"]", ask)
    return [q.strip() for q in quotes if len(q.split()) > 1 and "[" not in q and f" {bare(q)} " not in said and f" {bare(q)} " not in shown]


# ---- the card -----------------------------------------------------------------------------------
def clock(t: float) -> str:
    return f"{t:g}"


def escape(text: str) -> str:
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace("*", "\u2217").replace("_", "\u2017").replace("`", "'")


def sentence(text: str) -> str:
    return text if not text or text[-1] in ".!?\u2026" else text + "."


def blanks(plan: dict) -> list[str]:
    """[Real facts] a script still waits for. They would be read aloud, or worse, guessed."""
    return list(dict.fromkeys(b for s in plan["shots"] for b in re.findall(r"\[[^\]]+\]", f"{s['line']} {s['text']}")))


def scenes(plan: dict) -> list[list[dict]]:
    """Shots with the same scene name, one after the other, are one scene to a reader."""
    out = []
    for s in plan["shots"]:
        if out and s["scene"] and s["scene"] == out[-1][0]["scene"]:
            out[-1].append(s)
        else:
            out.append([s])
    return out


def scene_text(number_: int, shots: list[dict]) -> str:
    """One scene the way you would tell it to a friend: what happens, then who says what."""
    rows = [f"*{number_}.{' ' + escape(shots[0]['scene']) if shots[0]['scene'] else ''}*   {round(shots[0]['from'])}\u2013{round(shots[-1]['to'])} s"]
    for s in shots:
        if s["tell"]:
            rows.append(escape(sentence(s["tell"])))
        if s["score"]:
            rows.append(f"On screen: *{s['score']['before']}* becomes *{s['score']['after']}*")
        elif s["text"]:
            rows.append(f"On screen: *{escape(s['text'])}*")
        if s["line"]:
            rows.append(f"*{escape(s['who'] or 'Voice')}:* \u201c{escape(s['line'])}\u201d")
    return "\n".join(rows)[:2900]


def plan_card(plan: dict, value: str) -> tuple[str, list[dict]]:
    mrk = lambda t: {"type": "section", "text": {"type": "mrkdwn", "text": t[:2900]}}
    head = f"{round(plan['seconds'])} seconds, {'tall' if plan['ratio'] == '9:16' else 'wide'}"
    drawn = [c["name"] for c in plan["cast"] if c["person"]]
    faces = f"{escape(' and '.join([', '.join(drawn[:-1]), drawn[-1]] if len(drawn) > 1 else drawn))} as avatar{'s' if len(drawn) > 1 else ''}" if drawn else ""
    told = scenes(plan)
    blocks = [{"type": "header", "text": {"type": "plain_text", "emoji": True, "text": plan["title"][:150]}},
              mrk(escape(sentence(plan["idea"])) + "\n" + ", ".join(x for x in (head, faces) if x))]
    lines = [scene_text(i, s) for i, s in enumerate(told, 1)]
    blocks += [mrk(line) for line in lines]
    real = [str(i) for i, s in enumerate(told, 1) if any(x["kind"] == "screen" for x in s)]
    foot = [f"Music: {escape(sentence(plan['music']))}"] if plan["music"] else []
    foot += [f"Real product screens in scene{'s' if len(real) > 1 else ''} {', '.join(real)}."] if real else []
    if foot:
        blocks.append({"type": "context", "elements": [{"type": "mrkdwn", "text": " ".join(foot)[:2900]}]})
    if plan["needs"]:
        blocks.append(mrk("*I still need from you*\n" + "\n".join("\u2022 " + escape(n) for n in plan["needs"])))
    blocks.append(buttons(value))
    return f"Film plan: {plan['title']}, {head}", blocks


PLACE = ("n", "from", "to")  # where a shot sits, not what it is


def changes(before: dict | None, plan: dict) -> list[tuple[int, list[dict], bool]] | None:
    """What a small change changed: (scene number, its changed shots, is there anything new to read). None: show the whole plan."""
    if not before or old(before) or any(before.get(k) != plan[k] for k in ("title", "ratio", "world", "style", "cast")):
        return None
    was, now = scenes(before), scenes(plan)
    if [(s[0]["scene"], len(s)) for s in was] != [(s[0]["scene"], len(s)) for s in now]:
        return None
    out = []
    for i, (a, b) in enumerate(zip(was, now), 1):
        new = [(x, y) for x, y in zip(a, b) if any(x.get(k) != y[k] for k in y if k not in PLACE)]
        if new:
            out.append((i, [y for _, y in new], any(x.get(k) != y[k] for x, y in new for k in ("tell", "line", "text", "score"))))
    return out if (out or before["music"] != plan["music"]) and len(out) <= max(len(now) * 0.6, 1) else None


def change_card(before: dict, plan: dict, found: list, value: str) -> tuple[str, list[dict]]:
    """Two small wishes get a short answer, not the whole plan again."""
    mrk = lambda t: {"type": "section", "text": {"type": "mrkdwn", "text": t[:2900]}}
    blocks = [mrk("*What changes*")]
    for i, shots, told in found:
        if told:
            title = f"*{i}. {escape(shots[0]['scene'])}*" if shots[0]["scene"] else f"*Scene {i}*"
            blocks.append(mrk(title + "\n" + scene_text(i, shots).split("\n", 1)[-1]))
    quiet = [str(i) for i, _, told in found if not told]
    if quiet:
        blocks.append(mrk(f"Picture or camera corrected in scene{'s' if len(quiet) > 1 else ''} {', '.join(quiet)}, with the same words."))
    if before["music"] != plan["music"] and plan["music"]:
        blocks.append(mrk(f"*Music*\n{escape(sentence(plan['music']))}"))
    if plan["needs"]:
        blocks.append(mrk("*I still need from you*\n" + "\n".join("\u2022 " + escape(n) for n in plan["needs"])))
    blocks.append({"type": "context", "elements": [{"type": "mrkdwn", "text": f"Everything else stays as in the plan above. {round(plan['seconds'])} seconds."}]})
    return f"What changes in {plan['title']}", blocks + [buttons(value)]


def buttons(value: str) -> dict:
    return {"type": "actions", "elements": [feedback.button(MAKE, "Make it", value, "primary"),
                                            feedback.button(feedback.REVISE, "Change", value)]}


# ---- steps ------------------------------------------------------------------------------------
def folder_of(home: Path, job: jobs.Job) -> Path:
    return Path(home) / "films" / jobs.thread_dir(job, home).name


def plan_in(bot, job: jobs.Job, result: jobs.Result) -> dict | None:
    """The film plan a writing run left, if it left one."""
    source = result.out_dir / "film.json" if result.ok and result.out_dir else None
    return read(source, voices(bot.home), jobs.thread_dir(job, bot.home), people.known(bot.home)) if source else None


def show_plan(bot, job: jobs.Job, result: jobs.Result, plan: dict) -> None:
    """Post the plan as a card. Nothing is made or paid for before they press Make it."""
    folder = folder_of(bot.home, job)
    folder.mkdir(parents=True, exist_ok=True)
    number = result.debug.get("run", 0)
    if number == 1:  # their own words come first; later messages may ask to change them
        plan["needs"] += [f"Is it fine that I left out \u201c{q}\u201d?" for q in left_out(plan, jobs.clean_ask(job.text))][:3]
    last = newest(folder)
    before = json.loads((folder / f"plan-{last}.json").read_text()) if last and last != number else None
    (folder / f"plan-{number}.json").write_text(json.dumps(plan, indent=1))
    value = feedback.draft_value(job.user, f"film:{number}")
    found = changes(before, plan)
    text, blocks = change_card(before, plan, found, value) if found is not None else plan_card(plan, value)
    for card in cards(folder) if found is None else []:  # a short card leans on the whole plan above it, which stays
        if card["plan"] != number:
            line = f"Plan {card['plan']}, replaced by plan {number}"
            redo(bot, job.channel, card, line, [{"type": "context", "elements": [{"type": "plain_text", "text": line}]}])
    if found is None:
        keep_cards(folder, [])
    post(bot, job.channel, job.thread, folder, number, text, blocks)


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
    ahead = sum((j.channel, j.thread) != (channel, thread) for j in others)
    bot.films.put(job)
    return ahead


def newest(folder: Path) -> int:
    return max((int(p.stem.split("-")[1]) for p in folder.glob("plan-*.json") if p.stem.split("-")[1].isdigit()), default=0)


def work(bot, job: jobs.Job) -> None:
    """One job from the film line: make the film of an approved plan."""
    folder, number = folder_of(bot.home, job), int(json.loads(job.text)["plan"])
    say = lambda text, blocks=None: bot.client.chat_postMessage(channel=job.channel, thread_ts=job.thread, text=text, **({"blocks": blocks} if blocks else {}))
    ask = lambda text: post(bot, job.channel, job.thread, folder, number, text, [{"type": "section", "text": {"type": "plain_text", "text": text}}, buttons(feedback.draft_value(job.user, f"film:{number}"))])
    started, watch = time.monotonic(), None
    try:
        plan = json.loads((folder / f"plan-{number}.json").read_text())
        if old(plan):
            raise filmkit.Trouble(OLD)
        value = feedback.draft_value(job.user, f"film:{number}")
        watch = live.Message(bot.client, job.channel, job.thread, f"Making \u201c{plan['title']}\u201d", filmkit.STEPS, keep=folder / f"progress-film-{number}")
        film, stills, wrong = filmkit.make(plan, folder, jobs.thread_dir(job, bot.home), voices(bot.home), number, watch, people.Faces(bot))
        watch.step(len(filmkit.STEPS))
        watch.finish("Film made")
        minutes = max(1, round((time.monotonic() - started) / 60))
        bot.client.files_upload_v2(channel=job.channel, thread_ts=job.thread, file_uploads=[{"file": str(film), "filename": f"{jobs.safe(plan['title'].replace(' ', '-').lower())}.mp4", "title": plan["title"]}])
        text = f"Here's the film. It took {minutes} minute{'s' if minutes > 1 else ''}."
        if stills:
            text += f" Shot {', '.join(map(str, stills))} is a still picture with a slow zoom, because the video model failed on it."
        if wrong:
            text += f" Look closely before you use it: {wrong[0]}."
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
        (folder / f"film-{number}.asked").unlink(missing_ok=True)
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
    plan = json.loads((folder / f"plan-{number}.json").read_text())
    if old(plan):
        bot.whisper(channel, thread, user, OLD)
        return
    if plan.get("missing"):
        bot.whisper(channel, thread, user, f"I need the real screen \u201c{plan['missing'][0]}\u201d first. Attach it here as a PNG, JPG, MP4, MOV or WEBM, or tell me to leave it out.")
        return
    open_ = blanks(plan)
    if open_:
        bot.whisper(channel, thread, user, f"Tell me what goes in {' and '.join(open_[:3])} first. Reply here and I'll update the plan.")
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

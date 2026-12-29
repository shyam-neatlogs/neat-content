"""Films in Slack: a plan anyone can picture while reading it, then the finished film, then small fixes of it.

  request  -> the writer saves out/<n>/film.json -> plan card, scene by scene -> [Make it] or [Change] -> film.mp4
  feedback -> the writer changes only the named shots -> made at once when it is clear and small -> film.mp4

This file reads the plan strictly, draws the card and runs the steps. filmkit.py makes the parts, edit.py cuts them,
crew.py is the Scout before and the Judge after. Only code here touches the media key: no agent ever sees it.
"""
from __future__ import annotations

import json
import logging
import math
import os
import re
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from . import crew, direction, edit, feedback, filmkit, jobs, live, people, slackui, styles, taste

log = logging.getLogger("neatcontent.film")

REVIEW, DECLINE = "neatcontent_film_review", "neatcontent_film_decline"
MAKE = "neatcontent_film_make"
PATTERN = r"^neatcontent_film_"
KINDS = ("film", "face")  # jobs that wait in the film line, not in the line for drafts
MAX_SECONDS, MAX_SHOTS = 60, 24
WORDS_A_SECOND, BREATH = 2.3, 0.9  # measured on nine acted lines: 29.0 s real, 29.7 s by this rule
SHOTS = ("talk", "action", "screen", "card", "end")
REDO = ("picture", "clip", "voice", "sound", "cut")  # parts of a shot somebody may ask for again although the plan says the same
LEVELS = ("voice", "music", "sounds")  # dB louder or softer than we would have them
SMALL = 3  # a fix that draws at most this many shots starts without a press
STYLE = styles.ART["painted"]
SCREENS = Path(__file__).resolve().parents[1] / "pack" / "screens"  # real product screens anybody may use in a film
SCREEN = ("file", "look", "cursor", "click", "from_second", "speed")  # what only a shot of a real screen has
PICTURES, RECORDINGS = (".png", ".jpg", ".jpeg"), (".mp4", ".mov", ".webm")

FACE, FACE_YES, FACE_AGAIN, FACE_NO = "neatcontent_film_face", "neatcontent_film_face_yes", "neatcontent_film_face_again", "neatcontent_film_face_no"
# Voices of nobody we know, from the voice company's own shelf: for invented people and for teammates without a voice of their own.
STOCK = {"man": "SXuKWBhKoIoAHKlf6Gt3", "woman": "2zRM7PkgwBPiau2jvVXc", "deep man": "nPczCjzI2devNBz1zQrb", "bright woman": "cgSgspJ2msm6clMCkdW9", "old man": "pqHfZKP75CvOlQylNhV4"}

NO_SCREEN = "I can't use the screen"
OLD = "This plan is from an older version of me. Reply \u201cplan it again\u201d and I'll make a new one."


# ---- the plan ---------------------------------------------------------------------------------
def words(value, limit: int) -> str:
    return re.sub(r"\s+", " ", value).strip()[:limit] if isinstance(value, str) else ""


def tone(value) -> str:
    """How a line is said. It travels in [brackets] in front of the line, so it can never close them and add words of its own."""
    return words(re.sub(r"[\[\]]", " ", value), 60) if isinstance(value, str) else ""


def voices(home: Path) -> dict:
    """Voices we may use: only those with a recorded agreement."""
    try:
        doc = json.loads((Path(home) / "voices.json").read_text())
    except (OSError, ValueError):
        doc = {}
    return {k: {"voice_id": v} for k, v in STOCK.items()} | {k: v for k, v in doc.items() if isinstance(v, dict) and v.get("voice_id") and v.get("agreement")}


def who_is_there(home: Path, user: str, name: str) -> str:
    """For the writer: who may be in a film as themself today, and which voices there are."""
    team, theirs = people.known(home), [v for v in voices(home) if v not in STOCK]
    rows = [f"- `{k}`: {v.get('name', k)}, {v.get('looks', '')}. {'Has a voice of their own.' if k in theirs else 'No voice of their own: give them a stock voice. In a film with a `format`, captions only.'}" for k, v in team.items()]
    me = people.of(home, user)
    return ("If this is about a film. Teammates who may be in it as themselves (`person`):\n" + ("\n".join(rows) or "- nobody yet") +
            f"\nThe person who asked is {f'`{me}`' if me else f'{name or user}, who is not on the list: do not put them in as themself'}."
            f"\nVoices of teammates, only for themselves: {', '.join(theirs) or 'none'}. Stock voices for everybody else: {', '.join(STOCK)}.")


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
    brief = direction.brief(doc)
    cast = []
    for c in (doc.get("cast") if isinstance(doc.get("cast"), list) else [])[:6]:
        if isinstance(c, dict) and words(c.get("name"), 40):
            who = words(c.get("person"), 40).lower()
            unavailable = who and who not in (faces or {})
            who = "" if unavailable else who
            voice = words(c.get("voice"), 40).lower() or who
            cast.append({"name": words(c["name"], 40), "person": who, "looks": (faces[who].get("looks") if who else "") or words(c.get("looks"), 300),
                         "voice": voice if voice in allowed else "", "role": words(c.get("role"), 40)})
            if brief and (unavailable or c.get("unavailable")):
                cast[-1]["unavailable"] = True
    names = {c["name"].lower(): c["name"] for c in cast}
    shots, at, missing = [], 0.0, []
    for s in doc["shots"][:MAX_SHOTS]:
        if not isinstance(s, dict):
            continue
        see, tell = words(s.get("see"), 600), words(s.get("tell"), 220)
        line, who = words(s.get("line"), 300), names.get(words(s.get("who"), 40).lower(), "")
        if line and not who and cast and not brief and not s.get("who"):  # a name we don't know stays unknown: nobody gets the lines of somebody else
            who = cast[0]["name"]
        kind = s.get("kind") if s.get("kind") in SHOTS else ("talk" if line else "action")
        kind = "action" if kind == "talk" and not (line and who) else kind
        text, file, numbers, extra = words(s.get("text"), 60), words(s.get("file"), 200), None, {}
        if kind == "screen" and not screen(file, folder):  # never drawn instead: the person is asked for it
            missing.append(file.rsplit("/", 1)[-1] or tell or "a screen")
            kind = "talk" if line and who else "action"
            extra["wants"] = {k: s.get(k) for k in SCREEN}  # until it is here, this shot is still that screen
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
        if real and direction.editorial(brief):
            if brief["presentation"] == "badges" and s.get("portrait") is True and file.endswith(PICTURES):
                extra["portrait"] = True
            extra["label"] = words(s.get("label"), 35)
            marks = s.get("milestones")
            if (isinstance(marks, list) and 2 <= len(marks) <= 3 and file.endswith(PICTURES) and
                    not extra.get("portrait") and all(isinstance(m, dict) and words(m.get("label"), 10)
                    and type(m.get("value")) is int and 0 <= m["value"] <= 9999 for m in marks)):
                extra["milestones"] = [{"label": words(m["label"], 10), "value": m["value"]} for m in marks]
            extra["headline"] = words(s.get("headline"), 55) or text
            text = ""
        if (zoom := number(s.get("zoom"), 0, 1.5, 1)) != 1:
            extra["zoom"] = zoom
        if redo := [r for r in REDO if isinstance(s.get("redo"), list) and r in s["redo"]]:
            extra["redo"] = redo
            if re.fullmatch(r"\d+:\d+", str(s.get("mark", ""))):
                extra["mark"] = s["mark"]
        extra |= styles.shot_edit(s, kind)
        shots.append({**extra, "n": len(shots) + 1, "from": at, "to": at + seconds, "seconds": seconds, "kind": kind, "scene": words(s.get("scene"), 50),
                      "tell": tell, "see": see or tell, "camera": words(s.get("camera"), 120), "who": who if line else "",
                      "line": line, "how": tone(s.get("how")) if line else "", "text": text, "score": numbers,
                      "tone": known(s.get("tone"), edit.TONES, "dark"), "sound": words(s.get("sound"), 120), "place": words(s.get("place"), 500),
                      "enter": known(s.get("enter"), edit.ENTER, "cut"), "music": "off" if s.get("music") == "off" else "",
                      "file": file if real else "", "look": places(s.get("look"), file) if real else [],
                      "cursor": names.get(words(s.get("cursor"), 40).lower(), "") if real else "", "click": real and s.get("click") is True,
                      "from_second": number(s.get("from_second"), 0, 3600, 0) if real else 0, "speed": number(s.get("speed"), 0.25, 8, 1) if real else 1})
        at += seconds
    if len(shots) < 2:
        return None
    extra = dict(brief)
    if not brief and doc.get("audio") == "captions":
        extra["audio"] = "captions"  # a story film without voices; its music and sounds stay
    captions, levels = doc.get("captions"), doc.get("levels")
    if isinstance(captions, dict) and (captions.get("show") is False or number(captions.get("size"), 0.6, 1.6, 1) != 1):
        extra["captions"] = {"show": captions.get("show") is not False, "size": number(captions.get("size"), 0.6, 1.6, 1)}
    if isinstance(levels, dict) and any(number(levels.get(k), -12, 12, 0) for k in LEVELS):
        extra["levels"] = {k: number(levels.get(k), -12, 12, 0) for k in LEVELS}
    if isinstance(doc.get("redo"), list) and "music" in doc["redo"]:
        extra["redo"] = ["music"]
        if re.fullmatch(r"\d+", str(doc.get("mark", ""))):
            extra["mark"] = doc["mark"]
    if look := styles.film_edit(doc.get("edit")):
        extra["edit"] = look
    if words(doc.get("feel"), 300):
        extra["feel"] = words(doc["feel"], 300)
    needs = [words(n, 200) for n in (doc.get("needs") if isinstance(doc.get("needs"), list) else []) if words(n, 200)][:4]
    needs = ([f"{NO_SCREEN} \u201c{m}\u201d. Attach it as a PNG, JPG, MP4, MOV or WEBM." for m in missing] + needs)[:4]
    plan = {"title": words(doc.get("title"), 80) or "Untitled film", "idea": words(doc.get("idea"), 400), "seconds": at,
            "ratio": "9:16" if doc.get("ratio") == "9:16" else "16:9", "world": words(doc.get("world"), 500),
            "style": words(styles.art(words(doc.get("style"), 300)), 300), "music": words(doc.get("music"), 300),
            "cast": cast, "shots": shots, "needs": needs, "missing": missing, **extra}

    if brief:
        if brief["audio"] == "captions":
            plan["captions"] = {"show": True, "size": plan.get("captions", {}).get("size", 1)}
        if error := direction.check(plan, faces or {}, allowed, STOCK):
            plan["needs"] = list(dict.fromkeys([error, *needs]))[:4]
    return plan


def bare(text: str) -> str:
    return re.sub(r"[^\w]+", " ", text.lower()).strip()


def left_out(plan: dict, ask: str) -> list[str]:
    """Lines the person wrote in quotes that nobody says in the plan. A script is kept word for word, or we say so."""
    if plan.get("script_mode") == "exact":
        # A supplied dialogue must keep its order, including repeated lines and speaker changes.
        lines = [(s["who"].casefold(), s["line"]) for s in plan["shots"] if s["line"]]
        pairs = re.findall(r'(?m)^\s*([\w .-]{1,40}):[ \t]*["“]([^"”\n]+)["”]', ask)
        if pairs:
            expected = [(name.strip().casefold(), words(line, 301)) for name, line in pairs]
            if lines != expected:
                return [line for _, line in expected]
            return []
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


def silent(plan: dict) -> bool:
    """No voice and nobody drawn: a line is only read, so the plan calls it a caption."""
    return plan.get("audio") == "captions" and not any(c["person"] for c in plan["cast"])


def scene_text(number_: int, shots: list[dict], quiet: bool = False) -> str:
    """One scene the way you would tell it to a friend: what happens, then who says what."""
    rows = [f"*{number_}.{' ' + escape(shots[0]['scene']) if shots[0]['scene'] else ''}*   {round(shots[0]['from'])}\u2013{round(shots[-1]['to'])} s"]
    for s in shots:
        if s["tell"]:
            rows.append(escape(sentence(s["tell"])))
        if s.get("milestones"):
            rows.append("Diagram · " + " → ".join(f"{escape(m['label'])} {m['value']}" for m in s["milestones"]))
        if s.get("portrait"):
            rows.append("Close on the speaker’s avatar.")
        if "headline" in s:
            rows.append("On screen: " + " · ".join(x for x in (escape(s["label"]), f"*{escape(s['headline'])}*" if s["headline"] else "") if x))
        if s["score"]:
            rows.append(f"On screen: *{s['score']['before']}* becomes *{s['score']['after']}*")
        elif s["text"]:
            rows.append(f"On screen: *{escape(s['text'])}*")
        if s["line"]:
            rows.append(f"*{'Caption' if quiet else escape(s['who'] or 'Voice')}:* \u201c{escape(s['line'])}\u201d")
    return "\n".join(rows)[:2900]


def style_of(plan: dict) -> str:
    """The brief in words a person uses."""
    how = {"screens": "led by real screens", "badges": "real screens with speaker badges", "illustrated": "drawn"}[plan["presentation"]]
    return ", ".join(x for x in (how, "captions only, no voices" if plan["audio"] == "captions" else "", "your exact words" if plan["script_mode"] == "exact" else "",
                                 f"for {plan['audience']}" if plan["audience"] else "") if x)


def plan_card(plan: dict, value: str, waiting: list | None = None) -> tuple[str, list[dict]]:
    """`waiting`: teammates other than the one who asked, whose part needs their own yes first."""
    mrk = lambda t: {"type": "section", "text": {"type": "mrkdwn", "text": t[:2900]}}
    head = f"{round(plan['seconds'])} seconds, {'tall' if plan['ratio'] == '9:16' else 'wide'}"
    drawn = [c["name"] for c in plan["cast"] if c["person"]]
    faces = f"{escape(' and '.join([', '.join(drawn[:-1]), drawn[-1]] if len(drawn) > 1 else drawn))} as avatar{'s' if len(drawn) > 1 else ''}" if drawn else ""
    if plan.get("format"):
        head += ", " + escape(style_of(plan))
        faces = "with " + escape(listed(drawn)) if drawn else ""
    elif plan.get("audio") == "captions":
        head += ", captions only, no voices"
    told, quiet = scenes(plan), silent(plan)
    blocks = [{"type": "header", "text": {"type": "plain_text", "emoji": True, "text": plan["title"][:150]}},
              mrk(escape(sentence(plan["idea"])) + "\n" + ", ".join(x for x in (head, faces) if x))]
    lines = []
    for i, group in enumerate(told, 1):
        # Keep every line visible when a long scene exceeds Slack's block limit.
        chunk = []
        for shot in group:
            if chunk and len(scene_text(i, chunk + [shot], quiet)) >= 2900:
                lines.append(scene_text(i, chunk, quiet))
                chunk = []
            chunk.append(shot)
        lines.append(scene_text(i, chunk, quiet))
    blocks += [mrk(line) for line in lines]
    real = [str(i) for i, s in enumerate(told, 1) if any(x["kind"] == "screen" for x in s)]
    tags = [f"{c['name']}, {c['role']}" for c in plan["cast"] if c["role"]]
    foot = [f"Name on screen: {escape('; '.join(tags))}."] if tags else []
    foot += [f"Music: {escape(sentence(plan['music']))}"] if plan["music"] else []
    foot += [f"Real product screens in scene{'s' if len(real) > 1 else ''} {', '.join(real)}."] if real else []
    if foot:
        blocks.append({"type": "context", "elements": [{"type": "mrkdwn", "text": " ".join(foot)[:2900]}]})
    if plan["needs"]:
        blocks.append(mrk("*I still need from you*\n" + "\n".join("\u2022 " + escape(n) for n in plan["needs"])))
    if waiting:
        blocks.append(mrk(f"{escape(listed(waiting))} say{'' if len(waiting) > 1 else 's'} yes to their part here first. Then you press Make it."))
        blocks.append({"type": "actions", "elements": [feedback.button(REVIEW, "Approve my part", value),
                                                       feedback.button(DECLINE, "Take back my yes", value)]})
    blocks.append(buttons(value))
    return f"Film plan: {plan['title']}, {head}", blocks


PLACE = ("n", "from", "to")  # where a shot sits, not what it is
ORDER = ("redo", "mark")  # what somebody asked for again, and who asked


def differs(a: dict, b: dict) -> bool:
    return any(a.get(k) != b.get(k) for k in (a.keys() | b.keys()) - set(PLACE + ORDER)) or bool(b.get("redo"))


def changes(before: dict | None, plan: dict) -> list[tuple[int, list[dict], bool]] | None:
    """What a small change changed: (scene number, its changed shots, is there anything new to read). None: show the whole plan."""
    if not before or old(before) or any(before.get(k) != plan.get(k) for k in ("title", "ratio", "world", "style", "cast", *direction.FIELDS)):
        return None
    was, now = scenes(before), scenes(plan)
    if [(s[0]["scene"], len(s)) for s in was] != [(s[0]["scene"], len(s)) for s in now]:
        return None
    out = []
    for i, (a, b) in enumerate(zip(was, now), 1):
        new = [(x, y) for x, y in zip(a, b) if differs(x, y)]
        if new:
            out.append((i, [y for _, y in new], any(x.get(k) != y.get(k) for x, y in new for k in ("tell", "line", "text", "score", "headline", "label", "milestones"))))
    return out if (out or before["music"] != plan["music"]) and len(out) <= max(len(now) * 0.6, 1) else None


def change_card(before: dict, plan: dict, found: list, value: str) -> tuple[str, list[dict]]:
    """Two small wishes get a short answer, not the whole plan again."""
    mrk = lambda t: {"type": "section", "text": {"type": "mrkdwn", "text": t[:2900]}}
    blocks = [mrk("*What changes*")]
    for i, shots, told in found:
        if told:
            title = f"*{i}. {escape(shots[0]['scene'])}*" if shots[0]["scene"] else f"*Scene {i}*"
            blocks.append(mrk(title + "\n" + scene_text(i, shots, silent(plan)).split("\n", 1)[-1]))
    quiet = [str(i) for i, _, told in found if not told]
    if quiet:
        blocks.append(mrk(f"Picture or camera corrected in scene{'s' if len(quiet) > 1 else ''} {', '.join(quiet)}, with the same words."))
    if before["music"] != plan["music"] and plan["music"]:
        blocks.append(mrk(f"*Music*\n{escape(sentence(plan['music']))}"))
    if plan["needs"]:
        blocks.append(mrk("*I still need from you*\n" + "\n".join("\u2022 " + escape(n) for n in plan["needs"])))
    blocks.append({"type": "context", "elements": [{"type": "mrkdwn", "text": f"Everything else stays as in the plan above. {round(plan['seconds'])} seconds."}]})
    return f"What changes in {plan['title']}", blocks + [buttons(value)]


def listed(numbers: list) -> str:
    out = [str(n) for n in numbers]
    return " and ".join([", ".join(out[:-1]), out[-1]] if len(out) > 1 else out)


def fix(before: dict, plan: dict, ask: str) -> dict | None:
    """What a wish about a finished film changes, when it is clear and small enough to do at once. None: show it first.

    Clear: nothing is missing, and every new word that is said or shown is the person's own. Small: few shots are drawn
    again. The rest of the film is there already, so nothing else can change and nothing else is paid for."""
    if old(before) or plan["needs"] or plan["missing"] or blanks(plan) or any(before.get(k) != plan.get(k) for k in ("ratio", "style", "world", "cast", *direction.FIELDS)):
        return None
    shown = lambda s: [t for t in (s["line"], s["text"], s.get("headline"), s.get("label"), *((s["score"] or {}).values()), *(f"{m['label']} {m['value']}" for m in s.get("milestones") or [])) if t]
    had, theirs = {bare(t) for s in before["shots"] for t in shown(s)}, f" {bare(ask)} "
    if any(bare(t) not in had and f" {bare(t)} " not in theirs for s in plan["shots"] for t in shown(s) if bare(t)):
        return None  # new words we wrote ourselves: they read them before anybody says them
    drawn = {filmkit.clip_of(before, s) for s in before["shots"] if s["kind"] in filmkit.DRAWN}
    new = [s for s in plan["shots"] if s["kind"] in filmkit.DRAWN and (filmkit.clip_of(plan, s) not in drawn or shared(plan, s, ("picture", "clip", "voice")))]
    if len(new) > SMALL or len(before["shots"]) - len(plan["shots"]) > SMALL:
        return None
    new, told = fresh(before, plan), scenes(plan)
    look = before.get("edit") != plan.get("edit")  # every scene is cut again, none is drawn or paid for again
    hit = [] if look else [i for i, shots in enumerate(told, 1) if any(s["n"] in new for s in shots)]
    whole = [w for w, k in (("the captions", "captions"), ("the sound levels", "levels")) if before.get(k) != plan.get(k)]
    whole += ["the look"] if look else []
    whole += ["the music"] if before["music"] != plan["music"] or plan.get("redo") else []
    gone = len(before["shots"]) > len(plan["shots"])
    if not (hit or whole or gone):
        return None  # nothing changed: better to say so than to send the same film
    return {"scenes": hit, "shots": new, "whole": whole, "gone": gone, "of": len(told), "ask": ask[:1500]}


def shared(plan: dict, shot: dict, kinds: tuple = REDO) -> bool:
    """Is a part of this shot made again? Two shots with the same line, picture or sound have one part between them."""
    def parts(s: dict) -> dict:
        return {"picture": filmkit.picture_of(plan, s) if s["kind"] in filmkit.DRAWN else "", "clip": filmkit.clip_of(plan, s) if s["kind"] in filmkit.DRAWN else "",
                "voice": filmkit.voice_of(plan, s), "sound": s["sound"], "cut": s["n"]}
    mine = parts(shot)
    return any(k in kinds and mine[k] and mine[k] == parts(s)[k] for s in plan["shots"] for k in s.get("redo", []))


def fresh(before: dict, plan: dict) -> list[int]:
    """The shots that look or sound different from the film before."""
    if any(before.get(k) != plan.get(k) for k in (*direction.FIELDS, "cast")) and plan.get("format"):
        return [s["n"] for s in plan["shots"]]
    if before.get("edit") != plan.get("edit"):
        return [s["n"] for s in plan["shots"]]
    bag, drawn = [what(s) for s in before["shots"]], {filmkit.clip_of(before, s) for s in before["shots"] if s["kind"] in filmkit.DRAWN}
    return [s["n"] for s in plan["shots"] if what(s) not in bag or shared(plan, s) or s["kind"] in filmkit.DRAWN and filmkit.clip_of(plan, s) not in drawn]


def what(shot: dict) -> dict:
    """A shot as the film shows it: not where it sits, and not how the card tells it."""
    return {k: v for k, v in shot.items() if k not in PLACE + ORDER + ("tell",)}


def fix_title(found: dict) -> str:
    """What the live message says while a fix is made."""
    what = ([f"scene{'s' if len(found['scenes']) > 1 else ''} {listed(found['scenes'])}"] if found["scenes"] else []) + found["whole"] + (["the cut"] if found["gone"] and not found["scenes"] else [])
    rest = found["of"] - len(found["scenes"])
    return f"Editor: fixing {listed(what)}" + (f", keeping the other {rest}" if found["scenes"] and rest else "")


def buttons(value: str) -> dict:
    return {"type": "actions", "elements": [feedback.button(MAKE, "Make it", value, "primary"),
                                            feedback.button(feedback.REVISE, "Change", value)]}


# ---- steps ------------------------------------------------------------------------------------
def folder_of(home: Path, job: jobs.Job) -> Path:
    return Path(home) / "films" / jobs.thread_dir(job, home).name


def wanted(plan: dict) -> dict:
    """The plan as it was meant: a shot whose real screen is not here yet is still a shot of that screen."""
    out = json.loads(json.dumps(plan))
    for s in out["shots"]:
        if isinstance(s.get("wants"), dict):
            s.update({"kind": "screen", **{k: v for k, v in s.pop("wants").items() if k in SCREEN}})
    return out


def base_of(folder: Path, n: int) -> dict:
    """The plan a change goes on top of. What was asked for again there is asked once, also when that film is not made yet."""
    plan = json.loads((folder / f"plan-{n}.json").read_text())
    if made(folder) == n:
        return made_plan(plan)
    for s in plan["shots"]:
        if s.get("redo"):
            s.setdefault("mark", f"{n}:{s['n']}")
    if plan.get("redo"):
        plan.setdefault("mark", str(n))
    return plan


def changed(base: dict, wish: dict) -> dict:
    """The last plan with a change on top. The Editor writes only what is different, so nothing else can move."""
    out = wanted(base)
    rows = lambda k: [r for r in (wish.get(k) if isinstance(wish.get(k), list) else []) if isinstance(r, dict)]
    by = {s["n"]: s for s in out["shots"]}
    for r in rows("shots"):
        if r.get("n") in by:
            shot = by[r["n"]]
            look = shot.get("look")
            shot.update({k: v for k, v in (r.get("set") if isinstance(r.get("set"), dict) else {}).items() if k not in PLACE + ("mark", "wants")})
            if shot.get("look") and look and not places(shot["look"], words(shot.get("file"), 200)):
                shot["look"] = look  # a place that is not there is no reason to lose the one we had
            if isinstance(r.get("redo"), list):
                shot["redo"] = r["redo"]
                shot.pop("mark", None)
    gone = {n for n in (wish.get("remove") if isinstance(wish.get("remove"), list) else []) if isinstance(n, int)}
    shots = [r["shot"] for r in rows("add") if r.get("after") == 0 and isinstance(r.get("shot"), dict)]
    for s in out["shots"]:
        shots += [] if s["n"] in gone else [s]
        shots += [r["shot"] for r in rows("add") if r.get("after") == s["n"] and isinstance(r.get("shot"), dict)]
    film_ = wish.get("film") if isinstance(wish.get("film"), dict) else {}
    if "redo" in film_:
        out.pop("mark", None)
    return {**out, "needs": [], **{k: v for k, v in film_.items() if k not in ("shots", "missing", "seconds", "mark")}, "shots": shots}


UNCLEAR = "I couldn't turn that into a change of the film. Say it once more, with the scene number and what you want to see there."


def plan_in(bot, job: jobs.Job, result: jobs.Result) -> dict | None:
    """The film plan a writing run left: a whole one, or a change of the last one. A change that changes nothing is said, not promised."""
    if not result.ok or not result.out_dir:
        return None
    folder, base, check = folder_of(bot.home, job), None, lambda: read(source, voices(bot.home), jobs.thread_dir(job, bot.home), people.known(bot.home))
    source, wish, last = result.out_dir / "film.json", result.out_dir / "change.json", newest(folder)
    if last and not source.exists() and jobs.ours(wish, result.out_dir) and wish.stat().st_size < 200_000:
        try:
            doc = json.loads(wish.read_text())
            base = base_of(folder, last)
            source.write_text(json.dumps(changed(base, doc if isinstance(doc, dict) else {}), indent=1))
        except (OSError, ValueError, RecursionError, KeyError, TypeError) as error:
            log.warning("a change could not be read: %s", error)
            result.reply = UNCLEAR
            return None
    plan = check()
    if base and (not plan or {k: v for k, v in plan.items() if k != "needs"} == {k: v for k, v in base.items() if k != "needs"}):
        result.reply = UNCLEAR
        source.unlink(missing_ok=True)
        return None
    if plan:  # with the numbers everybody uses from here on: the next change names its shots by them
        source.write_text(json.dumps({**wanted(plan), "missing": [], "needs": [n for n in plan["needs"] if not n.startswith(NO_SCREEN)]}, indent=1))
    return plan


def better(bot, job: jobs.Job, result: jobs.Result, plan: dict, progress: Path | None) -> dict:
    """The plan after a second pair of eyes. If a repair breaks it, the plan is what it was."""
    source = result.out_dir / "film.json"
    before = source.read_text()
    try:
        if crew.reread(bot, job, plan, source, progress):
            return plan_in(bot, job, result) or (source.write_text(before) and plan)
    except Exception as error:
        log.warning("nobody reread the plan: %s", type(error).__name__)
        source.write_text(before)
    return plan


def liked(bot, user: str, channel: str, thread: str, job_key: str) -> None:
    """Like or Approve under a finished film: how it was made is their taste from now on."""
    found = re.fullmatch(r"film:(\d+)", job_key)
    if not found:
        return
    path = folder_of(bot.home, jobs.Job(channel=channel, thread=thread, user=user, text="")) / f"plan-{found[1]}.json"
    try:
        taste.keep(bot.home, user, f"{channel}:{thread}:{found[1]}", json.loads(path.read_text()))
    except (OSError, ValueError) as error:
        log.warning("a liked film was not kept: %s", type(error).__name__)


def made(folder: Path) -> int:
    """The newest plan that became a film."""
    found = [int(m[1]) for p in folder.glob("film-*.mp4") if (m := re.fullmatch(r"film-(\d+)b?\.mp4", p.name))]
    return max((n for n in found if (folder / f"plan-{n}.json").is_file()), default=0)


def show_plan(bot, job: jobs.Job, result: jobs.Result, plan: dict) -> None:
    """A clear, small fix of a finished film starts now. Everything else is shown first and waits for Make it."""
    folder = folder_of(bot.home, job)
    folder.mkdir(parents=True, exist_ok=True)
    number = result.debug.get("run", 0)
    whole = not (result.out_dir and (result.out_dir / "change.json").is_file())
    if number == 1 or whole and plan.get("script_mode") == "exact":  # their own words come first; later messages may ask to change them
        mismatch = left_out(plan, jobs.clean_ask(job.text))
        if mismatch and plan.get("script_mode") == "exact":
            plan["needs"].append("The plan does not have your lines word for word and in your order. Shall I put them back, or may I rewrite them?")
        else:
            plan["needs"] += [f"Is it fine that I left out “{q}”?" for q in mismatch][:3]
    load = lambda n: json.loads((folder / f"plan-{n}.json").read_text()) if n and n != number else None
    last = newest(folder)
    before = load(last)  # a film on its way comes out before this one, with what was asked for again in it
    done = before if (folder / f"film-{last}.asked").exists() else load(made(folder))
    coming = {**plan, "shots": [{k: v for k, v in s.items() if k not in ORDER} if s.get("mark", "").startswith(f"{last}:") else s for s in plan["shots"]]}
    if coming.get("mark") == str(last):
        coming = {k: v for k, v in coming.items() if k not in ORDER}
    waiting = waits(bot.home, folder, plan, job.user)
    small = fix(done, coming if done is before else plan, jobs.clean_ask(job.text)) if done and filmkit.ready() and not waiting else None
    (folder / f"plan-{number}.json").write_text(json.dumps(plan, indent=1))
    if small:
        (folder / f"film-{number}.asked").touch()
        (folder / f"fix-{number}.json").write_text(json.dumps(small))  # Make it after a failure is still this fix
        bot.store.event(job.user, job.channel, job.thread, f"film:{number}", "film_fix", json.dumps(small["scenes"]))
        plain(bot, job.channel, cards(folder))
        keep_cards(folder, [{**c, "blocks": []} for c in cards(folder)])
        tell_wait(bot, job.channel, job.thread, queue(bot, "film", job.user, job.channel, job.thread, number, job.team, fix=small))
        return
    value = feedback.draft_value(job.user, f"film:{number}")
    found = None if waiting else changes(before, plan)  # who says yes to their part sees all of it
    text, blocks = change_card(before, plan, found, value) if found is not None else plan_card(plan, value, waiting)
    for card in cards(folder) if found is None else []:  # a short card leans on the whole plan above it, which stays
        if card["plan"] != number:
            line = f"Plan {card['plan']}, replaced by plan {number}"
            redo(bot, job.channel, card, line, [{"type": "context", "elements": [{"type": "plain_text", "text": line}]}])
    if found is None:
        keep_cards(folder, [])
    if found is None and not people.of(bot.home, job.user) and filmkit.ready():  # their own press is their yes
        blocks[-1]["elements"].append(feedback.button(FACE, "Put me in it", value))
        blocks.append(feedback.note("\u201cPut me in it\u201d draws you as a character from your Slack photo. You see the drawing before anything uses it."))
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


def tell_wait(bot, channel: str, thread: str, ahead: int) -> None:
    if ahead:
        bot.client.chat_postMessage(channel=channel, thread_ts=thread, text=f"In line. {ahead} ahead of this film.")


def queue(bot, kind: str, user: str, channel: str, thread: str, number: int, team: str = "", ts: str = "", fix: dict | None = None, extra: dict | None = None) -> int:
    job = jobs.Job(channel=channel, thread=thread, user=user, text=json.dumps({"plan": number, **({"fix": fix} if fix else {}), **(extra or {})}), ts=f"{ts or time.time()}.{kind}", team=team or bot.team, kind=kind)
    bot.remember(job)
    others = [j for j in [*list(bot.films.queue), bot.filming] if isinstance(j, jobs.Job)]
    ahead = sum((j.channel, j.thread) != (channel, thread) for j in others)
    bot.films.put(job)
    return ahead


def newest(folder: Path) -> int:
    return max((int(p.stem.split("-")[1]) for p in folder.glob("plan-*.json") if p.stem.split("-")[1].isdigit()), default=0)


class Inside(live.Watch):
    """A second round shows under the step that asked for it: what is made again, nothing about what is kept."""

    def __init__(self, outer: live.Watch):
        self.outer = outer

    def part(self, key, label: str, state: str = live.WAIT, note: str = "") -> None:
        if key != "kept":
            self.outer.part(("again", key), label, state, note)

    def log(self, text: str) -> None:
        self.outer.log(text)


def repaired(plan: dict, found: list[dict]) -> tuple[dict, list[dict]]:
    """The plan with what the Judge wants different, and the findings that led to a change. Never the words, never another shot."""
    out, did = json.loads(json.dumps(plan)), []
    for f in found:
        shot = next((s for s in out["shots"] if s["n"] == f["shot"]), None)
        if not shot:
            continue
        was = dict(shot)
        if shot["kind"] == "screen":
            if look := places(f.get("look"), shot["file"]):
                shot["look"] = look
        elif shot["kind"] in filmkit.DRAWN:
            shot.update({k: words(f[k], n) for k, n in (("see", 600), ("camera", 120), ("place", 500)) if words(f.get(k), n)})
        if shot["line"] and tone(f.get("how")):
            shot["how"] = tone(f["how"])
        if f.get("zoom") is not None and (zoom := number(f["zoom"], 0, 1.5, 1)) != shot.get("zoom", 1):
            shot["zoom"] = zoom
        parts = ("picture", "clip", "voice", "sound", "cut") if shot["kind"] in filmkit.DRAWN else ("voice", "sound", "cut")
        if f.get("again") in parts:
            shot["redo"] = [f["again"]]
        if was != shot:
            did.append(f)
    return out, did


def made_plan(plan: dict) -> dict:
    """A plan that has become a film: what was asked for again has been made."""
    return {k: v for k, v in plan.items() if k not in ORDER} | {"shots": [{k: v for k, v in s.items() if k not in ORDER} for s in plan["shots"]]}


def caught_up(folder: Path, number: int, plan: dict) -> dict:
    """A plan written while the film before it was still being made: what the Judge repaired there is right here too."""
    path = folder / f"unrepaired-{made(folder)}.json"
    if made(folder) >= number or not path.is_file() or path.stat().st_mtime < (folder / f"plan-{number}.json").stat().st_mtime:
        return plan
    was, now = json.loads(path.read_text())["shots"], json.loads((folder / f"plan-{made(folder)}.json").read_text())["shots"]
    better = [(what(a), b) for a, b in zip(was, now) if what(a) != what(b)]
    return {**plan, "shots": [{**next((what(b) for a, b in better if a == what(s)), {}), **{k: v for k, v in s.items() if k in PLACE + ORDER + ("tell",)}} if any(a == what(s) for a, _ in better) else s for s in plan["shots"]]}


def scene_of(plan: dict, n: int) -> int:
    return next((i for i, shots in enumerate(scenes(plan), 1) if any(s["n"] == n for s in shots)), 0)


def told(plan: dict, found: list[dict]) -> str:
    return "; ".join(f"scene {scene_of(plan, f['shot'])}, {f['what'][0].lower() + f['what'][1:]}" for f in found)


def direct(bot, job: jobs.Job, plan: dict, folder: Path, number: int, watch: live.Watch, fixing: dict | None, only: list[int] | None = None) -> dict:
    """The Editor makes the film, the Judge watches it and may send shots back once. Returns the film and what to say about it."""
    thread, note, cutting = jobs.thread_dir(job, bot.home), "", None
    if not fixing and (plan.get("edit") or {}).get("by") != "director":  # works while the pictures are drawn, so it costs no time
        pool = ThreadPoolExecutor(1)
        cutting = pool.submit(crew.cut, bot, job, json.loads(json.dumps(plan)))
        pool.shutdown(wait=False)
    def make(p, w, tag="", cutter=None):
        if problem := pending(bot.home, folder, p, job.user):
            raise filmkit.Trouble(problem)
        return filmkit.make(p, folder, thread, voices(bot.home), number, w, people.Faces(bot), tag, cutter)
    film = make(plan, watch, cutter=cutting.result if cutting else None)
    watch.step(len(STEPS) - 1)
    ask = fixing["ask"] if fixing else ""
    found = crew.judge(bot, job, plan, film, folder, watch, ask, fixing["shots"] if fixing else only)
    if found is None:
        note = " The Judge couldn't watch it this time, so look at it closely."
    new, sent = repaired(made_plan(plan), found or [])
    left = [f for f in found or [] if f not in sent]
    if sent:
        watch.log(f"Judge: sent back {told(plan, sent)}")
        (folder / f"unrepaired-{number}.json").write_text(json.dumps(made_plan(plan), indent=1))
        (folder / f"plan-{number}.json").write_text(json.dumps(made_plan(new), indent=1))
        try:
            film = make(new, Inside(watch), "b")
            plan = new
            again = crew.judge(bot, job, plan, film, folder, watch, ask, [f["shot"] for f in sent])
            left += again or []
            note = f" The Judge sent it back once: {told(plan, sent)}."
        except Exception as error:  # the first cut is still a film
            log.warning("the second round failed: %s", str(error)[:300])
            (folder / f"plan-{number}.json").write_text(json.dumps(made_plan(plan), indent=1))
            (folder / f"unrepaired-{number}.json").unlink(missing_ok=True)
            left += sent
    if left:
        note += f" Still not right: {told(plan, left)}. Tell me if you want it fixed."
    return {**film, "plan": made_plan(plan), "note": note}


STEPS = filmkit.STEPS + ["Judge: watching the film"]


# A teammate becomes a character: they press, they see the drawing, they say yes. Until then nobody is on the list.
def asking(home: Path, user: str) -> Path:
    return people.folder(home) / f"asking-{jobs.safe(user)}.json"


def draw_face(bot, job: jobs.Job) -> None:
    say = lambda text, blocks=None: bot.client.chat_postMessage(channel=job.channel, thread_ts=job.thread, text=text, **({"blocks": blocks} if blocks else {}))
    order, note = json.loads(job.text), asking(bot.home, job.user)
    try:
        name = bot.name_of(job.user)
        key = people.new_key(bot.home, name, job.user)
        faces = people.Faces(bot, {key: job.user})
        if not order.get("again"):
            (faces.folder / f"{key}-photo.jpg").unlink(missing_ok=True)  # they may have a new photo since
        photo = faces.photo(key)
        try:
            looks = json.loads(note.read_text())["looks"] if order.get("again") else ""
        except (OSError, ValueError, KeyError):
            looks = ""
        if not looks:
            box = jobs.plain_dir(jobs.thread_dir(job, bot.home) / "face")
            small = box / "photo.jpg"
            small.write_bytes(photo.read_bytes())
            looks = words((crew.run("looks", f"The photo: {small}", box, job, bot.home, 120, runner=bot.runner) or {}).get("looks"), 200)
            small.unlink(missing_ok=True)
        if not looks:
            say("I couldn't see one clear person in your Slack profile photo. Change the photo and press the button again, or I'll keep you out of the film.")
            return
        if order.get("again"):
            for drawn in faces.folder.glob(f"{key}-*.png"):
                drawn.unlink()
        sheet = filmkit.twice(lambda: filmkit.avatar(key, looks, faces))
        note.write_text(json.dumps({"key": key, "name": name, "looks": looks, "sheet": sheet.name}))
        bot.client.files_upload_v2(channel=job.channel, thread_ts=job.thread, file_uploads=[{"file": str(sheet), "filename": f"{key}.png", "title": f"{name} as a character"}])
        value = feedback.draft_value(job.user, f"film:{order['plan']}")
        say("This is you in our films. Shall I use it?", [{"type": "section", "text": {"type": "plain_text", "text": "This is you in our films. Shall I use it?"}},
            {"type": "actions", "elements": [feedback.button(FACE_YES, "Use it", value, "primary"), feedback.button(FACE_AGAIN, "Draw again", value), feedback.button(FACE_NO, "No, leave me out", value)]}])
    except Exception:
        log.exception("a drawing failed")
        say("I couldn't draw you just now. Press the button again in a minute.")
    finally:
        bot.forget(job)


def on_face(bot, body: dict, action_id: str, user: str, channel: str, thread: str, number: int) -> None:
    message, note = body.get("message") or {}, asking(bot.home, user)
    name = bot.name_of(user)

    def close(line: str) -> None:
        redo(bot, channel, {"ts": message.get("ts")}, line, feedback.without_buttons(message.get("blocks"), line))
    if action_id in (FACE, FACE_AGAIN):
        if any(j.kind == "face" and j.user == user for j in [*list(bot.films.queue), bot.filming] if isinstance(j, jobs.Job)):
            bot.whisper(channel, thread, user, "Already drawing you.")
            return
        if action_id == FACE_AGAIN:
            close("Drawing you again.")
        queue(bot, "face", user, channel, thread, number, extra={"again": action_id == FACE_AGAIN})
        busy = isinstance(bot.filming, jobs.Job) or bot.films.qsize() > 1
        bot.whisper(channel, thread, user, "Drawing you from your Slack photo. " + ("A film is being made first, so this can take some minutes." if busy else "It takes about a minute."))
        return
    try:
        doc = json.loads(note.read_text())
    except (OSError, ValueError):
        bot.whisper(channel, thread, user, "This drawing was answered already.")
        return
    note.unlink(missing_ok=True)
    if action_id == FACE_NO:
        people.drop(bot.home, user)
        for left in [*people.folder(bot.home).glob(f"{doc['key']}-*.png"), people.folder(bot.home) / f"{doc['key']}-photo.jpg"]:
            left.unlink(missing_ok=True)
        close("Left out. The drawing and the photo are deleted.")
        return
    people.add(bot.home, doc["key"], doc["name"], user, doc["looks"], doc.get("sheet", ""))
    bot.store.event(user, channel, thread, f"film:{number}", "face_agreed", doc["key"])
    close(f":white_check_mark: {name} is in our films now")
    bot.on_mention({"user": user, "channel": channel, "thread_ts": thread, "ts": f"{time.time():.6f}", "team": (body.get("team") or {}).get("id", ""),
                    "text": f"(picked Put me in it) Put me, {name}, in this film as myself, in the main part, and keep the story. Write the whole new film plan."})


def work(bot, job: jobs.Job) -> None:
    """One job from the film line: make the film of an approved plan, the fix somebody asked for, or a drawing of somebody."""
    if job.kind == "face":
        draw_face(bot, job)
        return
    order = json.loads(job.text)
    folder, number, fixing = folder_of(bot.home, job), int(order["plan"]), order.get("fix")
    say = lambda text, blocks=None: bot.client.chat_postMessage(channel=job.channel, thread_ts=job.thread, text=text, **({"blocks": blocks} if blocks else {}))
    ask = lambda text: post(bot, job.channel, job.thread, folder, number, text, [{"type": "section", "text": {"type": "plain_text", "text": text}}, buttons(feedback.draft_value(job.user, f"film:{number}"))])
    started, watch = time.monotonic(), None
    try:
        plan = json.loads((folder / f"plan-{number}.json").read_text())
        if old(plan):
            raise filmkit.Trouble(OLD)
        plan, last = caught_up(folder, number, plan), made(folder)
        before = json.loads((folder / f"plan-{last}.json").read_text()) if last and last != number and not fixing else None
        only = fresh(before, plan) if before and not old(before) and before["ratio"] == plan["ratio"] else None  # the rest was watched already
        value = feedback.draft_value(job.user, f"film:{number}")
        title = fix_title(fixing) if fixing else f"Making \u201c{plan['title']}\u201d"
        watch = live.Message(bot.client, job.channel, job.thread, title, STEPS, keep=folder / f"progress-film-{number}")
        film = direct(bot, job, plan, folder, number, watch, fixing, only)
        watch.step(len(STEPS))
        watch.finish("Fix made" if fixing else "Film made")
        minutes = max(1, round((time.monotonic() - started) / 60))
        (folder / f"plan-{number}.json").write_text(json.dumps(film["plan"], indent=1))
        out = jobs.thread_dir(job, bot.home) / "out" / str(number) / "film.json"
        if out.parent.is_dir():  # the next change starts from the film as it is now
            out.write_text(json.dumps(wanted(film["plan"]), indent=1))
        if problem := pending(bot.home, folder, film["plan"], job.user):
            raise filmkit.Trouble(problem)
        bot.client.files_upload_v2(channel=job.channel, thread_ts=job.thread, file_uploads=[{"file": str(film["film"]), "filename": f"{jobs.safe(plan['title'].replace(' ', '-').lower())}.mp4", "title": plan["title"]}])
        text = "Here's the fixed film." if fixing else "Here's the film."
        if plan.get("format") and not fixing:
            text += " Check the claims and the captions before you share it."
        if fixing and fixing["scenes"]:
            text += f" Scene{'s' if len(fixing['scenes']) > 1 else ''} {listed(fixing['scenes'])} changed, the rest is exactly as it was." if len(fixing["scenes"]) < fixing["of"] else ""
        text += f" It took {minutes} minute{'s' if minutes > 1 else ''}." + film["note"]
        if film["stills"]:
            text += f" Shot {', '.join(map(str, film['stills']))} is a still picture with a slow zoom, because the video model failed on it."
        if film["wrong"]:
            text += f" Look closely before you use it: {film['wrong'][0]}."
        say(text, [{"type": "section", "text": {"type": "plain_text", "text": text[:2900]}}] + feedback.draft_buttons(value))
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


def waits(home: Path, folder: Path, plan: dict, user: str) -> list[str]:
    """Teammates whose yes a film with a brief still waits for. Who asked for it says yes by pressing Make it."""
    if not plan.get("format"):
        return []
    needed = direction.approvals(plan, folder, people.known(home), voices(home))
    return [name for slack, (name, path) in needed.items() if slack != user and not path.exists()]


def pending(home: Path, folder: Path, plan: dict, user: str) -> str:
    """Why a film with a brief may not be made yet. A story film never waits here."""
    if not plan.get("format"):
        return ""
    team, allowed = people.known(home), voices(home)
    if error := direction.check(plan, team, allowed, STOCK):
        return error
    if plan.get("needs"):
        return plan["needs"][0]
    waiting = waits(home, folder, plan, user)
    return f"Waiting for {listed(waiting)} to press Approve my part on this plan." if waiting else ""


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
    if action.get("action_id") in (REVIEW, DECLINE):
        folder = folder_of(bot.home, jobs.Job(channel=channel, thread=thread, user=user, text=""))
        if not user or not int(number) or newest(folder) != int(number):
            bot.whisper(channel, thread, user, "Use the latest film plan.")
            return
        plan = json.loads((folder / f"plan-{number}.json").read_text())
        mine = direction.approvals(plan, folder, people.known(bot.home), voices(bot.home)).get(user)
        if not mine:
            bot.whisper(channel, thread, user, "Only somebody who is in this film can say yes to their own part.")
            return
        name, path = mine
        if action["action_id"] == DECLINE:
            path.unlink(missing_ok=True)
            bot.whisper(channel, thread, user, "You took back your yes. This film is not made without it.")
        elif not path.exists():
            path.touch()
            left = waits(bot.home, folder, plan, owner)
            bot.client.chat_postMessage(channel=channel, thread_ts=thread, text=f"{name} said yes to their part. " +
                                        (f"Still waiting for {listed(left)}." if left else f"<@{owner}>, you can press Make it."))
        return
    if owner != user:
        bot.whisper(channel, thread, user, "Only the person who asked for this film can press that.")
        return
    if str(action.get("action_id", "")).startswith(FACE):
        on_face(bot, body, action["action_id"], user, channel, thread, int(number))
        return
    folder = folder_of(bot.home, jobs.Job(channel=channel, thread=thread, user=user, text=""))
    if newest(folder) != int(number):
        bot.whisper(channel, thread, user, "There's a newer plan below. Use the buttons on that one.")
        return
    plan = json.loads((folder / f"plan-{number}.json").read_text())
    local = direction.editorial(plan) and plan.get("audio") == "captions" and not plan.get("music") and not any(s.get("sound") for s in plan["shots"])
    if not local and not filmkit.ready():
        bot.whisper(channel, thread, user, "I can plan films here, but the film maker isn't connected yet.")
        return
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
    if problem := pending(bot.home, folder, plan, user):
        bot.whisper(channel, thread, user, problem)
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
    try:
        small = json.loads((folder / f"fix-{number}.json").read_text())
    except (OSError, ValueError):
        small = None
    tell_wait(bot, channel, thread, queue(bot, "film", user, channel, thread, int(number), (body.get("team") or {}).get("id", ""), fix=small))

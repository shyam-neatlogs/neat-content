"""The film team around the writer: the Scout before it and the Judge after it.

Both are fresh Claude runs on this machine with the same locks as every run, and with less: they may only read, and only our
pack and one folder of their own. They answer with a small piece of JSON, which is read strictly. If one of them fails or takes
too long, the film goes on without it and says so.
"""
from __future__ import annotations

import difflib
import json
import logging
import os
import re
import shutil
import subprocess
from pathlib import Path

from . import edit, filmkit, hear, jobs, people, styles, taste
from .live import DONE, FAILED, NOW, Watch

log = logging.getLogger("neatcontent.crew")

LOOK_ONLY = "Read,Glob,Grep"
WEB = "WebSearch"  # runs at Claude's side: the machine itself still reaches nothing new
MOST = 3  # shots the Judge may send back


def run(role: str, prompt: str, folder: Path, job: jobs.Job, home: Path, limit: int, ear: hear.Ear | None = None, runner=None, web: bool = False) -> dict | None:
    """One role, one answer. The guide of a role is <pack>/<role>.md. web: it may also search the internet, and only search."""
    jobs.plain_dir(folder)
    cmd = jobs.command(f"{(jobs.PACK / f'{role}.md').read_text()}\n\n{prompt}", None, folder, (), home, jobs.FILM_MODEL, tools=f"{LOOK_ONLY},{WEB}" if web else LOOK_ONLY, skill=False)
    if web:
        cmd.insert(cmd.index("--strict-mcp-config"), f"--allowedTools={WEB}")
    env = jobs.agent_env(job, "", None)
    try:
        if ear and not runner:
            done = hear.run(cmd, ear, folder, env, limit)
        else:
            done = (runner or subprocess.run)(cmd, cwd=folder, capture_output=True, text=True, timeout=limit, stdin=subprocess.DEVNULL, env=env)
        data = jobs.parse(done.stdout)
        jobs.log(home, {"role": role, "channel": job.channel, "thread": job.thread, "cost_usd": data.get("total_cost_usd"), "seconds": round((data.get("duration_ms") or 0) / 1000), "ok": not data.get("is_error")})
        found = re.search(r"\{.*\}", str(data.get("result") or ""), re.S)
        doc = json.loads(found[0]) if found and not data.get("is_error") else None
        return doc if isinstance(doc, dict) else None
    except Exception as error:  # a helper that fails never stops the film
        log.warning("the %s gave no answer: %s", role, type(error).__name__)
        return None


# ---- the Judge ----------------------------------------------------------------------------------
def plainly(text: str) -> list[str]:
    return re.findall(r"[a-z0-9]+", text.lower().replace("'", "").replace("\u2019", ""))


def misheard(shots: list[dict], words: list[tuple[str, float, float]]) -> list[str]:
    """Lines a stranger would not understand: what is said, and what is heard at that time."""
    out = []
    for s in shots:
        if s.get("line") and s.get("voice"):
            heard = [w for w, a, b in words if s["at"] - 0.35 <= (a + b) / 2 <= s["at"] + s["dur"] + 0.35]
            alike = difflib.SequenceMatcher(None, "".join(plainly(s["line"])), "".join(plainly(" ".join(heard)))).ratio()
            if alike < 0.7:
                out.append(f"Shot {s['n']} should say \u201c{s['line']}\u201d. Heard: \u201c{' '.join(heard)}\u201d.")
    return out


def screens(shots: list[dict], box: Path, thread: Path) -> dict:
    """The screens somebody attached, as pictures the Judge can open: {file: what to open}."""
    out = {}
    for s in shots:
        if s.get("file", "").startswith("inputs/") and s["file"] not in out:
            real, copy = thread / s["file"], box / f"screen-{s['n']}{Path(s['file']).suffix.lower()}"
            try:
                if copy.suffix in (".png", ".jpg", ".jpeg"):
                    shutil.copy(real, copy)
                else:
                    copy = copy.with_suffix(".jpg")
                    edit.ff("-ss", str(s.get("from_second") or 0), "-i", str(real), "-frames:v", "1", "-q:v", "3", str(copy))
                out[s["file"]] = str(copy)
            except (OSError, RuntimeError) as error:
                log.warning("a screen the Judge cannot open: %s", str(error)[:200])
    return out


def told(plan: dict, shots: list[dict], only: list[int] | None, open_: dict | None = None) -> str:
    rows = [f"World: {plan['world']}", "People: " + "; ".join(f"{c['name']}: {c['looks']}" for c in plan["cast"])]
    if plan.get("format"):
        rows.append("Brief: " + " / ".join(plan[k] for k in ("format", "presentation", "audience", "audio", "script_mode")))
    for s in shots:
        if only is not None and s["n"] not in only:
            continue
        s = {**s, "file": (open_ or {}).get(s.get("file"), s.get("file"))}
        rows.append(f"\nShot {s['n']}, {s['kind']}, {s['at']:.1f} to {s['at'] + s['dur']:.1f} s, scene \u201c{s['scene']}\u201d")
        rows += [f"  {label}: {s[k]}" for label, k in (("what happens", "tell"), ("should show", "see"), ("camera", "camera"), ("place", "place"), ("spoken by " + (s["who"] or "a voice"), "line"), ("big words on it", "text"), ("label", "label"), ("headline", "headline"), ("portrait", "portrait"), ("diagram from screen", "milestones"), ("real screen", "file"), ("close on", "look"), ("score card", "score")) if s.get(k) and not (k == "see" and s["kind"] in ("screen", "card", "end"))]
    return "\n".join(rows)


def findings(doc: dict | None, shots: list[int]) -> list[dict] | None:
    if doc is None or not isinstance(doc.get("problems"), list):
        return None
    out = []
    for p in doc["problems"]:
        what = re.sub(r"\s+", " ", p["what"]).strip().rstrip(".")[:200] if isinstance(p, dict) and isinstance(p.get("what"), str) else ""
        if what and p.get("shot") in shots and p["shot"] not in [o["shot"] for o in out]:
            out.append({k: p.get(k) for k in ("shot", "again", "see", "camera", "place", "how", "look", "zoom")} | {"what": what})
    return out[:MOST]


def judge(bot, job: jobs.Job, plan: dict, film: dict, folder: Path, watch: Watch, ask: str = "", only: list[int] | None = None) -> list[dict] | None:
    """What is really wrong in a finished film, at most three shots. None: it could not look."""
    part = lambda state, note="": watch.part("judge", "Looks at every shot and listens to every line", state, note)
    part(NOW)
    try:
        box = jobs.plain_dir(jobs.thread_dir(job, bot.home) / "judge")
        shutil.rmtree(box)
        sheets = edit.look(film["film"], film["shots"], jobs.thread_dir(job, bot.home) / "look")  # the Editor looks at these when a wish comes
        sheets = edit.look(film["film"], film["shots"], box, only) if only is not None else [Path(shutil.copy(s, jobs.plain_dir(box) / s.name)) for s in sheets]
        if only is not None and not sheets:  # only sound or captions changed
            part(DONE)
            return []
        notes = [*film["wrong"], *film.get("hints", [])]
        try:
            if plan.get("audio") != "captions":
                notes += misheard([s for s in film["shots"] if only is None or s["n"] in only], filmkit.listen(film["sound"]))
        except Exception as error:
            log.warning("nobody listened: %s", str(error)[:200])
        faces = []
        for c in plan["cast"]:
            if plan.get("presentation") in ("screens", "badges"):
                continue
            for sheet in [d for d in [filmkit.sheet_of(people.Faces(bot), c["person"])] if d] if c["person"] else []:
                from PIL import Image
                with Image.open(sheet) as img:
                    small = box / f"who-{c['person']}.jpg"
                    img.convert("RGB").resize((960, 960 * img.height // img.width)).save(small, quality=88)
                faces.append(f"{c['name']}: {small}")
        shown = [s for s in film["shots"] if only is None or s["n"] in only]
        prompt = (f"The film, five shots a picture, every row is one shot from its start to its end:\n" + "\n".join(str(s) for s in sheets) +
                  ("\n\nHow the real people are drawn:\n" + "\n".join(faces) if faces else "") +
                  (f"\n\nThe person asked for this fix, and you see only the shots it touched:\n{ask}" if ask else "\n\nYou see only the shots that changed since the film before." if only is not None else "") +
                  f"\n\nWhat every shot should be:\n{told(plan, film['shots'], only, screens(shown, box, jobs.thread_dir(job, bot.home)))}" +
                  ("\n\nMeasured by a machine, may be wrong about names:\n" + "\n".join(notes) if notes else ""))
        doc = findings(run("judge", prompt, box, job, bot.home, 300, runner=getattr(bot, "runner", None)), [s["n"] for s in shown])
        part(FAILED if doc is None else DONE, "could not look" if doc is None else f"{len(doc)} sent back" if doc else "all good")
        return doc
    except Exception:
        log.exception("the Judge failed")
        part(FAILED, "could not look")
        return None


# ---- the Edit director ----------------------------------------------------------------------------
def cut(bot, job: jobs.Job, plan: dict) -> dict | None:
    """How this film is cut: its style, and for every shot how we arrive, what happens in it and what we hear. Names only; styles.directed checks them."""
    rows = [f"Title: {plan['title']}", f"Idea: {plan['idea']}", f"Kind: {plan.get('format') or 'story with drawn people'}, {plan['ratio']}, {plan['seconds']:g} seconds", f"Music: {plan['music'] or 'none'}"]
    rows += [f"How they want it to feel: {plan['feel']}"] if plan.get("feel") else []
    rows += [f"They asked for the style `{plan['edit']['style']}`: keep it."] if plan.get("edit") else []
    for s in plan["shots"]:
        rows.append(f"\n{s['n']}. {s['kind']}, {s['seconds']:g} s, scene \u201c{s['scene']}\u201d, enter `{s['enter']}`" + (", the music stops here" if s.get("music") == "off" else ""))
        rows += [f"   {label}: {s[k]}" for label, k in (("what happens", "tell"), ("said by " + (s["who"] or "a voice"), "line"), ("big words", "text"), ("headline", "headline"), ("score", "score"), ("real screen", "file"), ("close on", "look")) if s.get(k)]
    return run("edit", f"{styles.catalogue()}{taste.of(bot, job.user)}\n\nThe film:\n" + "\n".join(rows), jobs.thread_dir(job, bot.home) / "cut", job, bot.home, 150, runner=getattr(bot, "runner", None))


# ---- the Scout ----------------------------------------------------------------------------------
class Reading(hear.Ear):
    """Shows what the Scout opens, in plain words."""

    def hear(self, said: dict) -> None:
        event = said.get("event") or {}
        if event.get("type") == "content_block_start" and (event.get("content_block") or {}).get("name"):
            self.blocks[event.get("index")] = {"name": event["content_block"]["name"], "text": ""}
        elif event.get("type") == "content_block_delta" and event.get("index") in self.blocks:
            self.blocks[event["index"]]["text"] += (event.get("delta") or {}).get("partial_json") or ""
        elif event.get("type") == "content_block_stop" and event.get("index") in self.blocks:
            block = self.blocks.pop(event["index"])
            path = Path(hear.field(block["text"], "file_path"))
            if block["name"] == WEB and (asked := hear.field(block["text"], "query")):
                self.note(SCOUT, f"Search the web: {asked[:90]}")
            elif block["name"] == "Read" and path.name:
                self.note(SCOUT, "Look at our real product screens" if "screens" in path.parts else f"Read about {path.stem.replace('-', ' ')}")


SCOUT = "Scout: find the facts and the real screens"


def wanted(folder: Path, ask: str) -> bool:
    """The first film of a thread, with something to look for in it."""
    left = [w for w in re.findall(r"[a-z]{3,}", jobs.FILM_WORD.sub("", ask.lower())) if w not in ("make", "create", "want", "need", "about", "the", "for", "and", "please", "launch", "second", "seconds", "with", "our")]
    return bool(jobs.FILM_ASK.search(ask) or (folder / jobs.ASKED).exists()) and bool(left) and not (folder / "scout.json").exists() and not any((folder / "out").glob("*/film.json"))


def scout(job: jobs.Job, home: Path, context: str, progress: Path | None, runner=None) -> str:
    """Facts with their page and real screens for this film, as text for the writer. Empty: it found nothing or could not look."""
    folder, ask = jobs.thread_dir(job, home), jobs.clean_ask(job.text)
    if (folder / "scout.txt").is_file() and (jobs.FILM_ASK.search(ask) or (folder / jobs.ASKED).exists()) and not any((folder / "out").glob("*/film.json")):
        return (folder / "scout.txt").read_text()  # they picked a hook or answered a question: what was found still holds
    if job.quiet or not wanted(folder, ask):
        return ""
    ear = Reading(progress, film=True, mark="s") if progress else None
    if ear:
        ear.note(SCOUT, "Look up what the film is about")
    doc = run("scout", f"The pack is the folder {jobs.PACK}.\n\nThe thread:\n{context[-8000:]}\n\nThe film they want:\n{ask}", folder / "scout", job, home, 280, ear, runner, web=True)
    if not doc:
        return ""
    line = lambda v, n: re.sub(r"\s+", " ", v).strip()[:n] if isinstance(v, str) else ""
    rows = lambda k: [r for r in (doc.get(k) if isinstance(doc.get(k), list) else []) if isinstance(r, dict)]
    facts = [(line(f.get("fact"), 300), line(f.get("page"), 60)) for f in rows("facts")][:8]
    facts = [(f, p) for f, p in facts if f and p and (jobs.PACK / p).resolve().is_relative_to(jobs.PACK.resolve()) and (jobs.PACK / p).is_file()]
    web = [(line(f.get("fact"), 300), line(f.get("link"), 300)) for f in rows("web")][:6]
    web = [(f, w) for f, w in web if f and re.fullmatch(r"https://[^\s<>\"]+", w)]
    asks = [{"name": line(r.get("name"), 40), "goal": line(r.get("goal"), 400)} for r in rows("record")][:2]
    screens = [(line(s.get("file"), 100), line(s.get("why"), 300)) for s in rows("screens")][:6]
    screens = [(f, w) for f, w in screens if f.startswith("screens/") and (jobs.PACK / f).resolve().is_relative_to((jobs.PACK / "screens").resolve()) and (jobs.PACK / f).is_file()]
    (folder / "scout.json").write_text(json.dumps({"facts": facts, "screens": screens, "web": web, "record": asks, "missing": line(doc.get("missing"), 300)}, indent=1))
    if ear:
        ear.note(SCOUT, f"Found {len(facts)} fact{'' if len(facts) == 1 else 's'} and {len(screens)} real screen{'' if len(screens) == 1 else 's'}" + (f", {len(web)} from the web" if web else ""))
    if not facts and not screens and not web:
        return ""
    said = ("\n\nThe Scout read our documentation and screens for this film. Facts you may use:\n" + "\n".join(f"- {f} ({p})" for f, p in facts) +
            "\nReal screens that fit (details in screens/index.json):\n" + "\n".join(f"- {f}: {w}" for f, w in screens) +
            ("\nFrom the web. Never use these for what neatlogs does, never copy their words, and name the source when a number comes from them:\n" + "\n".join(f"- {f} ({w})" for f, w in web) if web else "") +
            (f"\nNot found anywhere: {line(doc.get('missing'), 300)}" if line(doc.get("missing"), 300) else ""))
    (folder / "scout.txt").write_text(said)
    return said


# ---- the hooks ----------------------------------------------------------------------------------
OPEN = re.compile(r"\b(?:script|word for word|verbatim|surprise me|(?:you|your) (?:choose|decide|pick|call|choice)|just make|no questions|don'?t ask|hook|open(?:s|ing)? (?:with|on)|starts? with|first (?:shot|scene))\b", re.I)
HOOKS = "Writer: find three ways to open it"


def open_yet(job: jobs.Job, home: Path) -> bool:
    """The first film of a thread, asked for in few words: how it starts is still open."""
    folder, ask = jobs.thread_dir(job, home), jobs.clean_ask(job.text)
    return (os.environ.get("NEATCONTENT_HOOKS", "1") != "0" and not job.quiet and not job.ref and not job.kind and bool(jobs.FILM_ASK.search(ask)) and len(ask.split()) <= 90 and not OPEN.search(ask)
            and (folder / "scout.json").is_file() and not (folder / "hooks.json").exists() and not any((folder / "out").glob("*/film.json")))


def quoted(words: str) -> str:
    return words if re.search(r'["\u201c\u201d]', words) else f"\u201c{words}\u201d"


def hooks(bot, job: jobs.Job, context: str, notes: str, progress: Path | None) -> dict | None:
    """Three openings to pick from, as a decision with buttons. None: go on and plan. Asked once a thread."""
    if not open_yet(job, bot.home):
        return None
    folder, ear = jobs.thread_dir(job, bot.home), Reading(progress, film=True, mark="h") if progress else None
    if ear:
        ear.note(HOOKS, "Try different openings")
    doc = run("hooks", f"The thread:\n{context[-6000:]}\n\nThe film they want:\n{jobs.clean_ask(job.text)}{notes[:9000]}{taste.of(bot, job.user)}", folder / "hooks", job, bot.home, 100, runner=getattr(bot, "runner", None)) or {}
    line = lambda v, n: re.sub(r"[\s*_`<>|]+", " ", v).strip()[:n] if isinstance(v, str) else ""
    found = [{k: line(h.get(k), n) for k, n in (("name", 40), ("see", 240), ("words", 80), ("why", 100))} for h in (doc.get("hooks") if isinstance(doc.get("hooks"), list) else []) if isinstance(h, dict)]
    for h in found:
        h["see"] = re.sub(r"^(?:a )?(?:made[- ]up|invented|fictional) scene\s*[:.,-]\s*", "", h["see"], flags=re.I)
        h["see"] = h["see"][:1].upper() + h["see"][1:]
    found = [h for h in found if h["name"] and h["see"]][:3]
    (folder / "hooks.json").write_text(json.dumps(found, indent=1))
    if len(found) < 2:
        return None
    (folder / jobs.ASKED).touch()  # "2" as an answer is still about this film
    return {"reply": "Three ways to open it. Pick one and I plan the film around it.\n\n" + "\n\n".join(
                f"**{i}. {h['name']}**\n{h['see']}" + (f"\n{quoted(h['words'])}" if h["words"] else "") + (f"\n_{h['why']}_" if h["why"] else "") for i, h in enumerate(found, 1)),
            "choices": [{"label": h["name"], "note": "", "image": "", "then": f"Make the film. It opens like this: {h['see']}" + (f" Words with it: {h['words']}" if h["words"] else "") + " Everything else is as I asked before."} for h in found]}


# ---- the script reader ----------------------------------------------------------------------------
FIELDS = {"line": 300, "text": 60, "tell": 220, "see": 600, "headline": 55}


def reread(bot, job: jobs.Job, plan: dict, source: Path, progress: Path | None) -> int:
    """A second pair of eyes on a new plan, before the person sees it. It repairs words in the saved plan; how many shots it touched is the answer."""
    if plan.get("script_mode") == "exact" or job.ref or re.search(r"\bscript\b|word for word|verbatim", jobs.clean_ask(job.text), re.I):
        return 0
    ear = Reading(progress, film=True, mark="r") if progress else None
    if ear:
        ear.note("Script reader: read it like a stranger", "Look for weak lines and claims without proof")
    known, folder = jobs.thread_dir(job, bot.home) / "scout.txt", jobs.thread_dir(job, bot.home)
    rows = [f"Title: {plan['title']}", f"Idea: {plan['idea']}", f"Asked for: {jobs.clean_ask(job.text)[:1500]}"]
    for s in plan["shots"]:
        rows.append(f"\n{s['n']}. {s['kind']}, {s['seconds']:g} s, scene \u201c{s['scene']}\u201d")
        rows += [f"   {k}: {s[k]}" for k in ("tell", "see", "who", "line", "text", "headline", "file") if s.get(k) and not (k == "see" and s["kind"] in ("screen", "card", "end"))]
    doc = run("script", "The plan:\n" + "\n".join(rows) + (f"\n\nWhat we know:{known.read_text()[:7000]}" if known.is_file() else ""), folder / "script", job, bot.home, 110, runner=getattr(bot, "runner", None)) or {}
    old, touched = source.read_text(), 0
    saved = json.loads(old)
    for change in (doc.get("shots") if isinstance(doc.get("shots"), list) else [])[:5]:
        wish = change.get("set") if isinstance(change, dict) and isinstance(change.get("set"), dict) else {}
        shot = next((s for s in saved["shots"] if s.get("n") == change.get("n")), None) if wish else None
        if not shot:
            continue
        new = {k: re.sub(r"\s+", " ", wish[k]).strip()[:n] for k, n in FIELDS.items() if isinstance(wish.get(k), str) and wish[k].strip() and shot.get(k)}  # what is not there is not added
        if len(new.get("line", "").split()) > len(shot.get("line", "").split()) + 1:
            new.pop("line")
        if any(shot[k] != v for k, v in new.items()):
            shot.update(new)
            touched += 1
    if touched:
        source.write_text(json.dumps(saved, indent=1))
    if ear:
        ear.note("Script reader: read it like a stranger", f"{touched} shot{'' if touched == 1 else 's'} said better" if touched else "Nothing to repair")
    return touched


def recordings(job: jobs.Job, home: Path) -> list[dict]:
    """What the Scout wants the Camera to record for this film. Asked once."""
    path = jobs.thread_dir(job, home) / "scout.json"
    try:
        doc = json.loads(path.read_text())
    except (OSError, ValueError):
        return []
    asks = doc.pop("record", []) or []
    if asks:
        path.write_text(json.dumps(doc, indent=1))
    return [a for a in asks if a.get("goal")]


def owed(job: jobs.Job, home: Path, asks: list[dict]) -> None:
    """The Camera could not do these: the next message about this film tries them again."""
    path = jobs.thread_dir(job, home) / "scout.json"
    try:
        doc = json.loads(path.read_text())
    except (OSError, ValueError):
        return
    path.write_text(json.dumps(doc | {"record": asks}, indent=1))

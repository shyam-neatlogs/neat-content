"""Makes the parts of a film plan: avatars, pictures, voices, moving shots, music and sounds. edit.py cuts them together.

Everything is kept in the film's folder, so nothing is made or paid for twice and a restart carries on. A finished part is
found again by what it shows (kept.py): only a shot that changed, or that somebody asked for again, is made new. A started
job is written down before we wait for it.
"""
from __future__ import annotations

import base64
import hashlib
import json
import logging
import math
import os
import re
import subprocess
import threading
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from . import direction, edit, jobs, lettering, live, people, styles
from .kept import Kept, key
from .live import DONE, FAILED, NOW, Watch

log = logging.getLogger("neatcontent.filmkit")

API = "https://api.elevenlabs.io/v1/"
GOOGLE = "https://generativelanguage.googleapis.com/v1beta/"  # pictures and moving shots come from here as soon as GOOGLE_API_KEY is set
PICTURE, TALK, MOVE, SPEECH = "gemini-3-pro-image", "creatify-aurora-2", "veo-3.1-generate-001", "eleven_v3"
OMNI = "gemini-omni-1.2-flash"  # moving shots straight from Google
BUSY = ("pending", "processing", "queued", "running", "in_progress", "created", "generating")
SAY = {"neatlogs": "Neet-logs"}  # how the voice has to read it; the screen keeps the real spelling


class Trouble(Exception):
    """The film cannot go on; the text is shown to the person."""


def ready() -> bool:
    return bool(os.environ.get("ELEVENLABS_API_KEY"))


# ---- one call ---------------------------------------------------------------------------------
SENDING = threading.local()  # .tell: says that this part really goes out to a model. What is there already never does


def call(method: str, path: str, body: dict | None = None, raw: bool = False, timeout: int = 150):
    if method == "POST" and (tell := getattr(SENDING, "tell", None)):
        tell()
    req = urllib.request.Request(API + path, method=method, data=json.dumps(body).encode() if body is not None else None,
                                 headers={"xi-api-key": os.environ["ELEVENLABS_API_KEY"], "Content-Type": "application/json"})
    for attempt in range(4):
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                data = resp.read()
                return data if raw else json.loads(data)
        except urllib.error.HTTPError as error:
            if error.code not in (429, 500, 502, 503, 504) or attempt == 3:
                raise RuntimeError(f"{path} {error.code} {error.read().decode(errors='replace')[:300]}") from None
        except urllib.error.URLError:
            if attempt == 3 or method == "POST":  # a job may have started: do not start it twice
                raise
        time.sleep(4 * (attempt + 1))


def inline(path: Path) -> dict:
    mime = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".wav": "audio/wav"}[path.suffix.lower()]
    if mime == "image/png" and path.stat().st_size > 1_500_000:  # a 5 MB picture sent twelve times is most of the wait
        import io
        from PIL import Image
        small = io.BytesIO()
        with Image.open(path) as img:
            img.convert("RGB").save(small, "JPEG", quality=95, subsampling=0)
        return {"type": "inline_base64", "content_base64": base64.b64encode(small.getvalue()).decode(), "mime_type": "image/jpeg"}
    return {"type": "inline_base64", "content_base64": base64.b64encode(path.read_bytes()).decode(), "mime_type": mime}


def draw(prompt: str, ratio: str, out: Path, refs=()) -> Path:
    """One picture from the picture model. With our own Google key it never goes through anybody else."""
    if not os.environ.get("GOOGLE_API_KEY"):
        body = {"model_id": PICTURE, "prompt": prompt, "aspect_ratio": ratio, "resolution": "2K"}
        if refs and not out.exists():
            body["images"] = [inline(r) for r in refs]
        return fetch("flows/image", body, out)
    with one(out):
        if not out.exists():
            google(prompt, ratio, out, refs)
    return out


def google(prompt: str, ratio: str, out: Path, refs=()) -> None:
    import io
    from PIL import Image
    parts = [{"inlineData": {"mimeType": i["mime_type"], "data": i["content_base64"]}} for i in map(inline, refs)] + [{"text": prompt}]
    body = {"contents": [{"role": "user", "parts": parts}],
            "generationConfig": {"responseModalities": ["IMAGE"], "imageConfig": {"aspectRatio": ratio, "imageSize": "2K"}}}
    doc = ask_google(f"models/{PICTURE}:generateContent", body)
    first = (doc.get("candidates") or [{}])[0]
    data = [p["inlineData"]["data"] for p in (first.get("content") or {}).get("parts") or [] if p.get("inlineData") and not p.get("thought")]
    if not data:
        why = first.get("finishReason") or (doc.get("promptFeedback") or {}).get("blockReason") or "no picture"
        raise RuntimeError(f"Google picture: {why}")
    part = out.with_name(out.name + ".part")
    with Image.open(io.BytesIO(base64.b64decode(data[-1]))) as img:  # they may send a JPEG; our file is a PNG
        img.convert("RGB").save(part, "PNG")
    part.replace(out)


def ask_google(path: str, body: dict | None = None, timeout: int = 300) -> dict:
    """One question to Google. A busy answer is asked again; everything else is an error in their words."""
    if body and (tell := getattr(SENDING, "tell", None)):
        tell()
    req = urllib.request.Request(GOOGLE + path, method="POST" if body else "GET", data=json.dumps(body).encode() if body else None,
                                 headers={"x-goog-api-key": os.environ["GOOGLE_API_KEY"], "Content-Type": "application/json"})
    for attempt in range(4):
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return json.loads(resp.read())
        except urllib.error.HTTPError as error:
            if error.code not in (429, 500, 502, 503, 504) or attempt == 3:
                raise RuntimeError(f"Google {error.code} {error.read().decode(errors='replace')[:300]}") from None
        time.sleep(6 * (attempt + 1))
    raise RuntimeError("Google gave no answer")


def google_clip(prompt: str, ratio: str, seconds: int, still: Path, out: Path) -> Path:
    """A drawing that starts to move. The clip comes back with sound of its own: that is taken off, the film has its own."""
    with one(out):
        if out.exists():
            return out
        first = inline(still)
        doc = ask_google("interactions", {
            "model": OMNI, "input": [{"type": "image", "data": first["content_base64"], "mime_type": first["mime_type"]}, {"type": "text", "text": prompt}],
            "generation_config": {"video_config": {"task": "image_to_video"}},
            "response_format": {"type": "video", "aspect_ratio": ratio, "duration": f"{min(max(seconds, 3), 15)}s", "resolution": "1080p"},
            "store": False, "background": False, "stream": False}, 560)  # nothing stays with them
        end = time.monotonic() + 560
        while doc.get("status") in ("in_progress", "queued") and doc.get("id") and time.monotonic() < end:
            time.sleep(5)
            doc = ask_google(f"interactions/{doc['id']}")
        made = [c for step in doc.get("steps") or [] if step.get("type") == "model_output" for c in step.get("content") or [] if c.get("type") == "video"]
        if not made:
            raise RuntimeError(f"Google video {doc.get('status')}: {str(doc.get('error') or 'no video')[:200]}")
        raw = out.with_name(out.stem + ".raw.mp4")
        if made[-1].get("data"):
            raw.write_bytes(base64.b64decode(made[-1]["data"]))
        else:
            found = re.fullmatch(re.escape(GOOGLE) + r"(files/[\w-]+)(:download\?alt=media)?", made[-1].get("uri") or "")
            if not found:
                raise RuntimeError("Google video: no address to fetch it from")
            while (state := ask_google(found[1]).get("state")) == "PROCESSING" and time.monotonic() < end:
                time.sleep(3)
            if state != "ACTIVE":
                raise RuntimeError(f"Google video: the file is {state}")
            req = urllib.request.Request(f"{GOOGLE}{found[1]}:download?alt=media", headers={"x-goog-api-key": os.environ["GOOGLE_API_KEY"]})
            with urllib.request.urlopen(req, timeout=180) as resp:
                raw.write_bytes(resp.read())
        part = out.with_name(out.stem + ".part.mp4")
        edit.ff("-i", str(raw), "-map", "0:v:0", "-c", "copy", "-an", str(part))
        part.replace(out)
        raw.unlink(missing_ok=True)
    return out


LOCKS: dict[str, threading.Lock] = {}


def one(out: Path) -> threading.Lock:
    """Two shots that need the same part wait for each other: it is made and paid for once."""
    return LOCKS.setdefault(str(out), threading.Lock())


def fetch(path: str, body: dict, out: Path, limit: int = 560) -> Path:
    with one(out):
        return fetch_one(path, body, out, limit)


def fetch_one(path: str, body: dict, out: Path, limit: int) -> Path:
    """Start a picture or video, or pick up the one already started, and save it."""
    if out.exists():
        return out
    note = out.with_name(out.name + ".job")
    if note.exists():
        ident = note.read_text().strip()
    else:
        ident = call("POST", path, body)["id"]
        note.write_text(ident)
    end = time.monotonic() + limit
    while time.monotonic() < end:
        time.sleep(5)
        try:
            state = call("GET", f"{path}/{ident}")
        except RuntimeError as error:
            if re.search(r" (404|410) ", str(error)):
                note.unlink(missing_ok=True)  # they no longer know this job: the next try starts a new one
            raise
        if state.get("status") not in BUSY:
            break
    url = next((v for k, v in state.items() if "url" in k and isinstance(v, str) and v.startswith("https://")), None)
    if not url:
        if state.get("status") not in BUSY:
            note.unlink(missing_ok=True)  # it failed: the next try starts a new one
        raise RuntimeError(f"{path} {state.get('status')}: {str(state.get('error') or state.get('message') or '')[:200]}")
    with urllib.request.urlopen(url, timeout=180) as resp:
        part = out.with_name(out.name + ".part")
        part.write_bytes(resp.read())
    part.replace(out)
    note.unlink(missing_ok=True)
    return out


def twice(work):
    """Models refuse now and then for no reason that lasts."""
    try:
        return work()
    except Exception as error:
        log.warning("trying again: %s", str(error)[:300])
        time.sleep(3)
        return work()


def name(*parts) -> str:
    return hashlib.sha256(json.dumps(parts, sort_keys=True, default=str).encode()).hexdigest()[:16]


def place(folder: Path, kind: str, key: str, suffix: str) -> Path:
    (folder / kind).mkdir(parents=True, exist_ok=True)
    return folder / kind / (key + suffix)


# ---- pictures -----------------------------------------------------------------------------------
PLAIN = ("Every surface is blank: no writing, letters, numbers, captions, logos, brand names or watermarks anywhere. Laptop lids, fridge doors, "
         "phones and clothes are one plain unmarked colour. Any laptop or phone screen faces away from us or only glows.")


AVATAR = (f"Character design sheet, {styles.ART['painted']}. One person, the one in the photo, as the lead of that film: keep what makes them recognisable (face "
          "shape, hair, skin tone, beard or none, glasses), an adult and never cute, and never make it a photograph. Left half: a big front view of the face, relaxed, one "
          "raised eyebrow. Right half: the same person standing, full body. Plain dark background.")


def avatar(key: str, looks: str, faces) -> Path:
    """A teammate as a drawn character, made once from their profile photo and used in every film."""
    photo = faces.photo(key)
    prompt = f"{AVATAR} {looks}. {PLAIN}"
    out = faces.folder / f"{key}-{name(prompt, hashlib.sha256(photo.read_bytes()).hexdigest())}.png"
    return draw(prompt, "16:9", out, [photo])


def cast_prompt(plan: dict, cast: list[dict]) -> str:
    people = " ".join(f"{i}) {c['name'].upper()}: {c['looks']}." for i, c in enumerate(cast, 1))
    return (f"Character sheet, {plan['style']}. {len(cast)} fictional people standing side by side, full body, relaxed natural "
            f"poses, on a plain dark studio floor. From left to right: {people} "
            f"Warm lamp from the left, cool light from the right, rich saturated colour, cinematic contrast. {PLAIN}")


def in_shot(plan: dict, shot: dict) -> list[dict]:
    text = f"{shot['see']} {shot['camera']}"
    return [c for c in plan["cast"] if re.search(rf"\b{re.escape(c['name'])}\b", text, re.I) or c["name"] == shot["who"] and shot["kind"] == "talk"]


def side(plan: dict, shot: dict) -> int:
    """Everybody keeps their side of the picture: 0 left, 1 right."""
    return next((i for i, c in enumerate(plan["cast"]) if c["name"] == shot["who"]), 0) % 2


def shot_prompt(plan: dict, shot: dict) -> str:
    seen = in_shot(plan, shot)
    people = " ".join(f"{c['name']} is {c['looks']}." for c in seen)
    face = ""
    if shot["kind"] == "talk":  # people talk to each other, not to us
        right = side(plan, shot)
        face = (f" {shot['who']} is in the {'right' if right else 'left'} third of the frame, turned three quarters to the {'left' if right else 'right'}, talking to someone "
                f"just outside the frame, not looking into the lens. The whole mouth is clearly visible.")
    if shot.get("text"):  # big words go at the top of the picture: no face may be there
        face += " Wide framing with air above: everybody's head stays below the top third of the picture, where we see the wall, window or sky of the place."
    else:
        face += " Faces and hands stay in the upper four fifths of the picture. The desk, floor or clothes go on right down to the lower edge."
    return (f"One frame of a film, {plan['style']}. {shot['camera'] or 'Medium shot'}. {shot['see']}{face} {people} Place: {shot.get('place') or plan['world']}. "
            f"A thing somebody wears exists once: nobody holds a second one. What the shot says wins over the place: something it calls gone, empty or broken is gone, empty or broken. {len(seen)} "
            f"of the reference people are in this shot, with the same faces, hair and exactly the same clothes, also in the dark; everybody "
            f"else has a clearly different face, age and clothes. The reference pictures show who the people are. Everybody and the whole place are drawn in one art style: {plan['style']}. Never a photograph. One single "
            f"picture that fills the frame to every edge: no panels, no speech bubbles, no split screen, no border, no empty strip along any edge. Rich saturated colour, one warm "
            f"light and one cool light, deep shadows, cinematic composition, {plan['ratio']}. {PLAIN}")


def characters(plan: dict, folder: Path, faces) -> dict:
    """A reference picture for everybody in the film: {name: picture}. Invented people share one sheet."""
    out = {c["name"]: sheet_of(faces, c["person"]) or twice(lambda c=c: avatar(c["person"], c["looks"], faces)) for c in plan["cast"] if c.get("person") and faces}
    rest = [c for c in plan["cast"] if c["name"] not in out]
    if rest:
        prompt = cast_prompt(plan, rest)
        sheet = place(folder, "art", "cast-" + name(prompt), ".png")
        twice(lambda: draw(prompt, "16:9", sheet))
        out |= {c["name"]: sheet for c in rest}
    return out


def picture_of(plan: dict, shot: dict) -> str:
    """What the picture of a shot shows. The same: the picture we have is still right."""
    return key(plan["style"], plan["ratio"], shot.get("place") or plan["world"], shot["see"], shot["camera"], side(plan, shot) if shot["kind"] == "talk" else "",
               [(c["name"], c.get("person"), c["looks"]) for c in in_shot(plan, shot)])


def voice_of(plan: dict, shot: dict) -> str:
    """What is said, how, and in whose voice."""
    return key(shot["line"], shot["how"], next((c["voice"] for c in plan["cast"] if c["name"] == shot["who"]), "")) if shot["line"] else ""


def clip_of(plan: dict, shot: dict) -> str:
    """What the moving shot shows: a talking face moves with its voice, everything else with what happens."""
    return key(picture_of(plan, shot), voice_of(plan, shot) if shot["kind"] == "talk" else seconds_of(shot))


def picture(plan: dict, shot: dict, folder: Path, refs: dict, kept: Kept | None = None) -> Path:
    kept = kept or Kept(folder)
    what = picture_of(plan, shot)
    if had := kept.get("picture", what):
        return had
    prompt, take = shot_prompt(plan, shot), kept.take("picture", what)
    seen = list(dict.fromkeys(refs[c["name"]] for c in in_shot(plan, shot) if c["name"] in refs)) or list(dict.fromkeys(refs.values()))[:1]
    out = place(folder, "art", name(prompt, plan["ratio"], [r.name for r in seen], *([take] if take else [])), ".png")
    return kept.put("picture", what, whole(draw(prompt, plan["ratio"], out, seen)))


def strip(img) -> int:
    """How many rows at the top are one flat bar and not part of the picture."""
    small = img.convert("L").resize((64, img.height), 4)  # 4: box, the average of what it covers
    rows = [small.crop((0, y, 64, y + 1)).getextrema() for y in range(img.height * 35 // 100)]
    flat = next((y for y, (low, high) in enumerate(rows) if high - low > 14 or abs(low - rows[0][0]) > 14), len(rows))
    return flat + img.height // 150 if flat > img.height * 0.015 else 0  # and the ink line that closes it


def whole(path: Path) -> Path:
    """The picture model sometimes leaves a flat bar along an edge. Cut it off and fill the frame again."""
    from PIL import Image, ImageOps
    with Image.open(path) as img:
        img = img.convert("RGB")
    cut = [strip(img.transpose(turn) if turn is not None else img) for turn in (Image.Transpose.ROTATE_270, None, Image.Transpose.ROTATE_90, Image.Transpose.ROTATE_180)]
    if any(cut):
        part = path.with_name(path.stem + ".part.png")
        ImageOps.fit(img.crop((cut[0], cut[1], img.width - cut[2], img.height - cut[3])), img.size, Image.Resampling.LANCZOS).save(part)
        part.replace(path)
    return path


def gather(work, items: list, watch: Watch, label, tool: str, workers: int = 8, had: dict | None = None) -> dict:
    """Do all at once, each at most twice; the result of each, or None when it failed. Says what happens as it happens.
    `had`: what is there already. It is counted, never made again."""
    had = {i: v for i, v in (had or {}).items() if v}
    items = [i for i in items if i not in had]
    if had:
        watch.part("kept", f"{len(had)} kept as {'they are' if len(had) > 1 else 'it is'}", DONE, live.KEPT)
    for i in items:
        watch.part(i, label(i))

    def one(i):
        head = label(i).split("  ")[0]
        watch.part(i, label(i), NOW)
        begun, sent = time.monotonic(), []
        SENDING.tell = lambda: sent or (sent.append(1), watch.log(f"{head}: sent to {tool}"))
        for attempt in (1, 2):
            try:
                out = work(i)
                watch.part(i, label(i), DONE, "" if sent else live.KEPT)
                if sent:
                    watch.log(f"{head}: ready after {time.monotonic() - begun:.0f} s")
                return out
            except RejectedClip:
                watch.log(f"{head}: using the still picture, both clips came back with writing in them")
                break
            except Exception as error:  # models refuse now and then for no reason that lasts
                log.warning("part %s, try %s: %s", i, attempt, str(error)[:300])
                if attempt == 1:
                    watch.part(i, label(i), NOW, "second try")
                    watch.log(f"{head}: {tool} said no, trying again")
                    time.sleep(3)
        watch.part(i, label(i), FAILED, "did not work")
        return None

    with ThreadPoolExecutor(workers) as pool:
        return had | dict(zip(items, pool.map(one, items)))


def short(shot: dict) -> str:
    """A shot in one line: its time and what happens."""
    text = shot["tell"] or shot["see"]
    text = text if len(text) <= 62 else text[:62].rsplit(" ", 1)[0] + "\u2026"
    return f"{shot['from']:g}\u2013{shot['to']:g} s  {text}"


DRAWN = ("talk", "action")  # everything else is a real screen or type, made by the editor


# ---- voices, moving shots, sound -------------------------------------------------------------------
def pronounce(text: str) -> str:
    for word, said in SAY.items():
        text = re.sub(rf"\b{word}\b", said, text, flags=re.I)
    return text


def speak(line: str, how: str, voice: str, folder: Path, take: int = 0) -> tuple[Path, list]:
    """One spoken line, and when each word starts and ends."""
    text = pronounce(line)
    text = f"[{how}] {text}" if how else text
    out = place(folder, "voice", name(text, voice, SPEECH, *([take] if take else [])), ".wav")
    times = out.with_suffix(".json")
    with one(out):
        if not (out.exists() and times.exists()):
            doc = call("POST", f"text-to-speech/{voice}/with-timestamps?output_format=pcm_48000", {"text": text, "model_id": SPEECH})
            import wave
            with wave.open(str(out), "wb") as w:
                w.setnchannels(1)
                w.setsampwidth(2)
                w.setframerate(48000)
                w.writeframes(base64.b64decode(doc["audio_base64"]))
            times.write_text(json.dumps(doc.get("alignment") or doc.get("normalized_alignment") or {}))
    return out, spoken(json.loads(times.read_text()))


def spoken(a: dict) -> list:
    out, word, begin, end, tag = [], "", 0, 0, False
    for c, s, e in zip(a.get("characters", []), a.get("character_start_times_seconds", []), a.get("character_end_times_seconds", [])):
        tag = tag or c == "["
        if not tag and not c.isspace():
            begin = begin if word else s
            word, end = word + c, e
        elif word:
            out.append((word, begin, end))
            word = ""
        if c == "]":
            tag = False
    return out + ([(word, begin, end)] if word else [])


def length(path: Path) -> float:
    err = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(path)], capture_output=True, text=True).stderr
    h, m, s = re.search(r"Duration: (\d+):(\d+):([\d.]+)", err).groups()
    return int(h) * 3600 + int(m) * 60 + float(s)


WRITING = 0.003  # measured on six real clips: clean ones up to 0.0001, ones with subtitles from 0.0077


def written(clip: Path, still: Path) -> float:
    """How much of the lower part turned white that was not white in the picture we sent: subtitles nobody asked for."""
    from PIL import Image, ImageChops
    size, most = (640, 360), 0.0
    with Image.open(still) as img:
        before = img.convert("L").resize(size)
    for part in (0.3, 0.6, 0.85):
        shot = clip.with_name(f"{clip.stem}-look.png")
        edit.ff("-ss", f"{length(clip) * part:.2f}", "-i", str(clip), "-frames:v", "1", "-vf", "scale=640:360", str(shot))
        with Image.open(shot) as img:
            now = img.convert("L")
        shot.unlink()
        new = ImageChops.multiply(now.point(lambda v: 255 if v > 225 else 0), before.point(lambda v: 255 if v < 150 else 0)).crop((0, 240, 640, 360))
        most = max(most, new.histogram()[255] / (640 * 120))
    return most


class RejectedClip(Exception):
    """Both tries came back with writing in them. Another round would only spend more."""


def suspect(n: int, path: Path, still: Path | None = None) -> str:
    """A hint for the Judge, who looks: this may have invented writing in it. On 59 real parts it was wrong 15 times, so it never stops a film."""
    try:
        found = lettering.added(path, still) if still else lettering.on_art(path)
    except Exception as error:
        log.warning("nobody looked for writing: %s", str(error)[:200])
        return ""
    return f"Shot {n} may have invented writing in it. Look closely; windows, papers and crowds can look the same to me." if found >= WRITING else ""


def seconds_of(shot: dict) -> int:
    return 4 if shot["seconds"] <= 3.8 else 6 if shot["seconds"] <= 5.8 else 8


def clip_key(shot: dict, still: Path, voice: Path | None) -> str:
    return key(still.name, voice.name) if shot["kind"] == "talk" and voice else key(still.name, seconds_of(shot), shot["see"], shot["camera"])


def moving(plan: dict, shot: dict, still: Path, voice: Path | None, folder: Path, kept: Kept | None = None) -> Path | None:
    """The shot as a clip."""
    kept = kept or Kept(folder)
    talks, what = shot["kind"] == "talk" and voice, clip_key(shot, still, voice)
    if had := kept.get("clip", what):
        return had
    take = kept.take("clip", what)
    if talks:
        for again in range(2 * take, 2 * take + 2):  # this model takes no words, and now and then it writes subtitles of its own into the picture
            out = place(folder, "clips", name("talk", still.name, voice.name, "1080p", again), ".mp4")
            fetch("flows/video", {"model_id": TALK, "image": inline(still), "audio": inline(voice), "resolution": "1080p"}, out)
            marks = written(out, still)
            if marks < WRITING:
                return kept.put("clip", what, out)
            log.warning("a talking shot came back with writing in it: %.4f", marks)
        raise RejectedClip("the talking model wrote on the picture twice")  # a still with a slow zoom is better than nonsense words
    prompt = (f"{shot['see']} {shot['camera']}. The movement starts at once and something clearly changes. {plan['style']}. Faces, clothes and room stay "
              f"exactly as in the first frame. No writing, logos or captions appear.")
    out = place(folder, "clips", name("move", still.name, prompt, seconds_of(shot), *([take] if take else [])), ".mp4")
    if os.environ.get("GOOGLE_API_KEY"):
        return kept.put("clip", what, google_clip(f"{prompt} Use the picture as the exact first frame. One continuous shot, no cuts. No dialogue, no music. Keep the drawn look; never turn it into live footage.", plan["ratio"], seconds_of(shot), still, out))
    return kept.put("clip", what, fetch("flows/video", {"model_id": MOVE, "prompt": prompt, "aspect_ratio": plan["ratio"], "duration_secs": seconds_of(shot),
                                                        "resolution": "1080p", "generate_audio": False, "negative_prompt": "text, letters, captions, subtitles, logos, watermark",
                                                        "start_frame": inline(still)}, out))


def sound(text: str, seconds: float, folder: Path, music: bool = False, take: int = 0) -> Path:
    seconds = min(max(round(seconds + 0.5, 1), 1), 120 if music else 20)
    out = place(folder, "sound", name(text, seconds, music, *([take] if take else [])), ".mp3")
    with one(out):
        if not out.exists():
            body = {"prompt": text, "music_length_ms": int(max(seconds, 10) * 1000), "force_instrumental": True} if music else \
                {"text": text, "duration_seconds": seconds, "prompt_influence": 0.5}
            out.write_bytes(call("POST", "music" if music else "sound-generation", body, raw=True, timeout=240))
    return out


def listen(sound_: Path) -> list[tuple[str, float, float]]:
    """What a stranger hears in it: every word with its time."""
    edge = "----neatcontent" + name(str(sound_))
    field = lambda k, v: f'--{edge}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode()
    small = sound_.with_suffix(".heard.mp3")
    edit.ff("-i", str(sound_), "-ac", "1", "-b:a", "96k", str(small))
    body = field("model_id", "scribe_v2") + field("timestamps_granularity", "word") + (
        f'--{edge}\r\nContent-Disposition: form-data; name="file"; filename="film.mp3"\r\nContent-Type: audio/mpeg\r\n\r\n').encode() + small.read_bytes() + f"\r\n--{edge}--\r\n".encode()
    small.unlink()
    req = urllib.request.Request(API + "speech-to-text", method="POST", data=body, headers={"xi-api-key": os.environ["ELEVENLABS_API_KEY"], "Content-Type": f"multipart/form-data; boundary={edge}"})
    with urllib.request.urlopen(req, timeout=120) as resp:
        doc = json.loads(resp.read())
    return [(w["text"], w["start"], w["end"]) for w in doc.get("words", []) if w.get("type") == "word"]


def heard_before(kept: Kept, kind: str, what: str, seconds: float) -> Path | None:
    """A sound we have, when it is long enough for the shot as it is now."""
    had = kept.get(kind, what)
    return had if had and length(had) >= min(seconds, 18) - 0.3 else None


# ---- the whole film ----------------------------------------------------------------------
def timeline(plan: dict, parts: dict) -> list[dict]:
    """The real length of each shot: the voice decides, the plan decides when nobody speaks."""
    shots, at, punches = [], 0.0, 0
    for i, s in enumerate(plan["shots"]):
        p = parts.get(s["n"], {})
        after = plan["shots"][i + 1] if i + 1 < len(plan["shots"]) else {}
        mouth = s["kind"] == "talk" and p.get("clip")  # the lips start with the clip
        lead = 0
        if p.get("voice") and not mouth:  # over a screen the voice comes just before the picture, except out of a silence
            lead = 0.12 if not shots or s["kind"] == "talk" or s["music"] == "off" or shots[-1]["music"] == "off" else -0.2
        words_ = p.get("words") or []
        end = max(words_[-1][2] if words_ else 0, 0)
        tail = 0.16 if after.get("kind") == "talk" else 0.3
        dur = lead + end + tail if p.get("voice") else s["seconds"]
        if p.get("voice") and s["kind"] != "talk":
            dur = max(dur, s["seconds"])
        dur = round(dur * edit.FPS) / edit.FPS
        cut = None
        if mouth and dur > 3.6 and punches < 2:  # a long line: go closer on the word nearest the middle
            cut = min((b for _, b, _ in words_[1:]), key=lambda b: abs(b - dur * 0.45), default=None)
            cut = round(cut * edit.FPS) / edit.FPS if cut and 0.8 < cut < dur - 0.8 else None
            punches += bool(cut)
        if s["kind"] == "screen" and p.get("clip") and dur > s["seconds"]:  # the voice took longer: slow the recording, so it still shows what was planned
            s = {**s, "speed": round(max(s.get("speed", 1) * s["seconds"] / dur, 0.25), 3)}
        shots.append({**s, **p, "at": at, "dur": dur, "lead": lead, "cut": cut, "side": side(plan, s)})
        at += dur
    return shots


STEPS = ["Characters", "Pictures", "Voices", "Moving shots", "Music and sounds", "Editor: cutting the film"]


def sheet_of(faces, person: str) -> Path | None:
    """The drawing of a teammate that they said yes to."""
    member = people.known(faces.home).get(person, {})
    sheet = member.get("sheet", "")
    if member and not sheet:  # they said yes before we noted which drawing it was
        sheet = max(faces.folder.glob(f"{person}-*.png"), key=lambda p: p.stat().st_mtime, default=Path("")).name
    if not sheet or not re.fullmatch(re.escape(person) + r"-[a-f0-9]{16}\.png", sheet):
        return None
    source = faces.folder / sheet
    return source if source.is_file() else None


def badge(faces, person: str, folder: Path) -> Path | None:
    """Their face for a byline: from the same drawing our films use, never a photo."""
    from PIL import Image, ImageOps
    source = sheet_of(faces, person)
    if not source:
        return None
    out = place(folder, "badges", name(source.name, hashlib.sha256(source.read_bytes()).hexdigest()), ".jpg")
    if not out.exists():
        with Image.open(source) as img:
            face = img.crop((0, 0, img.width // 2, img.height)).convert("RGB")
            ImageOps.fit(face, (256, 256)).save(out, quality=94)
    return out


def timed_words(line: str, seconds: float) -> list:
    words = line.split()
    step = (seconds - .18) / max(len(words), 1)
    return [(w, i * step, (i + 1) * step) for i, w in enumerate(words)]


def make(plan: dict, folder: Path, thread: Path, voices: dict, number: int, watch: Watch, faces=None, tag: str = "", cutter=None) -> dict:
    """The whole film, or only what is new in it. `tag` tells a second round on the same plan from the first.

    Returns the film, its sound, its shots with their real times, the shots that had to stay still pictures, and what is
    measurably wrong with it."""
    from . import film
    strict = bool(plan.get("format"))  # a film with a brief: every speaker, voice and word is checked before anything is made
    if strict and (error := direction.check(plan, people.known(faces.home) if faces else {}, voices, film.STOCK)):
        raise Trouble(error)
    silent = plan.get("audio") == "captions"
    cast = {c["name"]: c for c in plan["cast"]}
    kinds, kept = {s["n"]: s for s in plan["shots"]}, Kept(folder)
    drawn = [n for n, s in kinds.items() if s["kind"] in DRAWN]
    parts = {n: {} for n in kinds}

    def again(n: int, kind: str, what: str) -> None:
        if kind in kinds[n].get("redo", []):
            kept.again(kind, what, f"{kinds[n].get('mark') or f'{number}{tag}:{n}'}:{kind}")

    for n, s in kinds.items():
        if s["kind"] == "screen":
            real = film.screen(s["file"], thread)  # looked at when the plan came in; look again before it is used
            if not real:
                raise Trouble(f"The screen for scene \u201c{s['scene'] or s['n']}\u201d is gone. Attach it again and tell me to use it.")
            parts[n] = {"clip" if real.suffix.lower() in film.RECORDINGS else "still": real, "size": edit.size(real)}
            if "still" in parts[n] and s["look"]:
                parts[n] |= {"look": edit.whole_words(real, s["look"]), "snug": True}
        if silent and s["line"]:
            parts[n]["words"] = timed_words(s["line"], s["seconds"])
        if plan.get("presentation") == "badges" and s["who"] and s["kind"] == "screen":
            person = cast[s["who"]].get("person")
            if person:
                parts[n]["badge"] = badge(faces, person, folder)
    watch.step(0)
    for n in drawn:
        again(n, "picture", picture_of(plan, kinds[n]))
    had = {n: kept.get("picture", picture_of(plan, kinds[n])) for n in drawn}
    refs = {}
    if not all(had.values()):
        if plan["cast"]:
            watch.log(f"{', '.join(c['name'] for c in plan['cast'])}: sent to the picture model ({PICTURE})")
        try:
            refs = characters(plan, folder, faces)
        except Exception as error:
            log.warning("characters: %s", str(error)[:300])
            raise Trouble("I couldn't draw the characters. Press Make it to try again, or change how they look.") from error
    watch.step(1)
    stills = gather(lambda n: picture(plan, kinds[n], folder, refs, kept), drawn, watch, lambda n: short(kinds[n]), f"the picture model ({PICTURE})", had=had)
    lost = [n for n, p in stills.items() if not p]
    if lost:
        raise Trouble(f"I couldn't draw this: \u201c{short(kinds[lost[0]])}\u201d Press Make it to try again, or change what happens there.")
    fallback = voices.get("man") or next(iter(voices.values()), None)  # never a teammate's voice for somebody else, when we can help it
    talking = [n for n, s in kinds.items() if s["line"] and not silent]
    if talking and not fallback:
        raise Trouble("No voice is set up yet, so I can't make a film where people speak.")

    def voice_for(n: int) -> dict:
        return voices.get((cast.get(kinds[n]["who"]) or {}).get("voice", "")) or fallback

    def voice_key(n: int) -> str:
        what = voice_of(plan, kinds[n])
        return key(what, voice_for(n)["voice_id"]) if strict else what  # films from before keep the takes they have

    def say(n: int):
        s, what = kinds[n], voice_key(n)
        wav, words = speak(s["line"], s["how"], voice_for(n)["voice_id"], folder, kept.take("voice", what))
        return kept.put("voice", what, wav), words

    def said(n: int):
        wav = kept.get("voice", voice_key(n))
        return (wav, spoken(json.loads(wav.with_suffix(".json").read_text()))) if wav and wav.with_suffix(".json").is_file() else None

    watch.step(2)
    for n in talking:
        again(n, "voice", voice_key(n))
    lines = gather(say, talking, watch, lambda n: f"{kinds[n]['who'] or 'Voice'}  \u201c{kinds[n]['line']}\u201d", f"the voice model ({SPEECH})", workers=3, had={n: said(n) for n in talking})
    if any(v is None for v in lines.values()):
        raise Trouble("The voices didn't answer. Press Make it to try again: the pictures are kept.")
    for n, (_, aligned) in lines.items() if strict else ():
        expected = pronounce(kinds[n]["line"])
        if ([w for w, _, _ in aligned] != expected.split() or
                any(not (0 <= a < b and math.isfinite(b)) or (i and a < aligned[i-1][1])
                    for i, (_, a, b) in enumerate(aligned))):
            raise Trouble(f"Shot {n} has incomplete voice timing. Request a new voice take for this line.")
    watch.step(3)
    keys = {n: clip_key(kinds[n], stills[n], lines[n][0] if n in lines else None) for n in drawn}
    for n in drawn:
        again(n, "clip", keys[n])
    moved = {n: kept.get("clip", keys[n]) for n in drawn}
    clips = gather(lambda n: moving(plan, kinds[n], stills[n], lines[n][0] if n in lines else None, folder, kept), drawn, watch,
                   lambda n: short(kinds[n]), "the video model", workers=10, had=moved)
    hints = [h for n in drawn if (clips[n] and not moved[n]) or not had[n]  # only what is new
             if (h := suspect(n, clips[n], stills[n]) if clips[n] else suspect(n, stills[n]))]
    watch.step(4)
    for n in kinds:
        if n in stills:
            parts[n] |= {"still": stills[n], "clip": clips[n]}
        if n in lines:
            parts[n] |= {"voice": lines[n][0], "words": lines[n][1]}
    if cutter:
        part = lambda state, note="": watch.part("style", "Edit director: the look, the cuts and the effects", state, note)
        part(NOW)
        part(DONE, styles.directed(plan, cutter()))
    for n, s in kinds.items():
        if "face" in s.get("fx", []) and not parts[n].get("badge") and faces and (cast.get(s["who"]) or {}).get("person"):
            parts[n]["badge"] = badge(faces, cast[s["who"]]["person"], folder)
    shots = timeline(plan, parts)
    total = sum(s["dur"] for s in shots)
    scenes, cues = edit.compose(plan, shots)
    recut = [(n, of) for p in scenes for n, of in zip(p["shots"], p["specs"]) if "cut" in kinds[n].get("redo", [])]
    for n, of in recut:
        again(n, "cut", of)
    scenes, cues = edit.compose(plan, shots, lambda of: kept.take("cut", of))
    for s in shots:
        if s["sound"]:
            again(s["n"], "sound", key(s["sound"]))
    track_key = key(plan["music"], "editorial") if direction.editorial(plan) else key(plan["music"])
    if "music" in plan.get("redo", []):
        kept.again("music", track_key, f"{plan.get('mark') or f'{number}{tag}'}:music")
    jobs_, had = {}, {}
    for i, s in enumerate(shots):
        if s["sound"]:
            jobs_["effect", i] = lambda s=s, what=key(s["sound"]): kept.put("sound", what, sound(s["sound"], s["dur"], folder, take=kept.take("sound", what)))
            had["effect", i] = heard_before(kept, "sound", key(s["sound"]), s["dur"])
    jobs_ |= {("kit", k): (lambda k=k: sound(*edit.KIT[k], (faces.folder if faces else folder) / "kit")) for k in sorted({c for c, _ in cues})}
    if plan["music"]:
        what = track_key
        prompt = f"{plan['music']}. Instrumental, {round(total)} seconds, starts at once, an even level all the way, no big drop. A clear bright melody in the middle and high range, so it is heard on a phone speaker; light bass." if direction.editorial(plan) else f"{plan['music']}. Instrumental film score, {round(total)} seconds, starts at once, with one huge drop in the middle."
        jobs_["music"] = lambda: kept.put("music", what, sound(prompt,
                                                               total * 1.5, folder, True, kept.take("music", what)))
        track = kept.get("music", what)
        had["music"] = track if track and length(track) >= total + 1 else None
    title = lambda k: f"Music  {plan['music']}" if k == "music" else f"Sound  {shots[k[1]]['sound']}" if k[0] == "effect" else f"Sound  {k[1]}"
    made = gather(lambda k: jobs_[k](), list(jobs_), watch, title, "the sound model", workers=4, had=had)
    for i, s in enumerate(shots):
        s["effect"] = made.get(("effect", i))
    watch.step(5)
    new = edit.missing(scenes, folder)
    if len(new) == len(scenes) > 1 and any(folder.glob("film-*.mp4")) and not any((folder / "scenes").glob("*.mp4")):
        watch.part("first", f"This film is from before I kept finished scenes, so I put all {len(scenes)} together again, once", DONE)
    if len(new) < len(scenes):
        watch.part("kept", f"{len(scenes) - len(new)} of {len(scenes)} scenes kept as they are", DONE)
    frames = lambda done, of: watch.part("cut", "Cutting the picture", NOW, f"{done * 100 // max(of, 1)}%")
    frames(0, 1)
    silent = edit.cut(scenes, folder, folder / f"picture-{number}{tag}.mp4", frames)
    watch.part("cut", "Cutting the picture", DONE)
    watch.part("mix", "Mixing the sound", NOW)
    mix = edit.mix(shots, cues, {k[1]: v for k, v in made.items() if k[0] == "kit" and v}, made.get("music"), folder, folder / f"sound-{number}{tag}.wav", plan.get("levels"))
    out = edit.join(silent, mix, folder / f"film-{number}{tag}.mp4")
    watch.part("mix", "Mixing the sound", DONE)
    wrong = edit.faults(out, shots, mix)
    if wrong:  # cutting it again would give the same film: show it, and say what to look at
        log.error("the film did not pass: %s", wrong)
    return {"film": out, "sound": mix, "shots": shots, "stills": [n for n, c in clips.items() if c is None], "wrong": wrong, "hints": hints}

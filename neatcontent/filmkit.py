"""Makes the media for a film plan: pictures, voices, moving shots, music, and the joined film.

Everything is kept in the film's folder under a name made from what it is, so nothing is made or paid
for twice, and a restart carries on. A started job is written down before we wait for it.
"""
from __future__ import annotations

import base64
import hashlib
import json
import logging
import os
import re
import subprocess
import tempfile
import threading
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from . import jobs
from .live import DONE, FAILED, NOW, Watch

log = logging.getLogger("neatcontent.filmkit")

API = "https://api.elevenlabs.io/v1/"
PICTURE, TALK, MOVE, SPEECH = "gemini-3-pro-image", "creatify-aurora-2", "veo-3.1-generate-001", "eleven_v3"
FONTS = Path(__file__).resolve().parent / "fonts"
BUSY = ("pending", "processing", "queued", "running", "in_progress", "created", "generating")
MAX_FILM = 48 * 1024 * 1024  # Slack and the bot both stop at 50 MB
SAY = {"neatlogs": "Neet-logs"}  # how the voice has to read it; the screen keeps the real spelling


class Trouble(Exception):
    """The film cannot go on; the text is shown to the person."""


def ready() -> bool:
    return bool(os.environ.get("ELEVENLABS_API_KEY"))


# ---- one call ---------------------------------------------------------------------------------
def call(method: str, path: str, body: dict | None = None, raw: bool = False, timeout: int = 150):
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


def fetch(path: str, body: dict, out: Path, limit: int = 560) -> Path:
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
        state = call("GET", f"{path}/{ident}")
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


def cast_prompt(plan: dict) -> str:
    people = " ".join(f"{i}) {c['name'].upper()}: {c['looks']}." for i, c in enumerate(plan["cast"], 1))
    return (f"Character sheet for a {plan['style']}. {len(plan['cast'])} fictional people standing side by side, full body, relaxed natural "
            f"poses, on a plain dark studio floor, big expressive eyes, real fabric and hair detail, appealing. From left to right: {people} "
            f"Warm lamp from the left, cool light from the right, rich saturated colour, cinematic contrast. {PLAIN}")


def shot_prompt(plan: dict, shot: dict) -> str:
    text = f"{shot['see']} {shot['camera']}"
    seen = [c for c in plan["cast"] if re.search(rf"\b{re.escape(c['name'])}\b", text, re.I) or c["name"] == shot["who"] and shot["kind"] == "talk"]
    people = " ".join(f"{c['name']} is {c['looks']}." for c in seen)
    face = f" {shot['who']} faces the camera with the whole face and mouth clearly visible, near the centre." if shot["kind"] == "talk" else ""
    if shot.get("text"):  # big words go at the top of the picture: no face may be there
        face += " Everybody's head stays below the top quarter of the picture, which shows only plain background."
    return (f"Film still from a {plan['style']}. {shot['camera'] or 'Medium shot'}. {shot['see']}{face} {people} Place: {shot.get('place') or plan['world']}. "
            f"What the shot says wins over the place: something it calls gone, empty or broken is gone, empty or broken. {len(seen)} "
            f"of the reference people are in this shot, with the same faces, hair and exactly the same clothes, also in the dark; everybody "
            f"else has a clearly different face, age and clothes. Exactly the art style of the reference picture: when that is animated, this is "
            f"animated too and never a photograph of real people. The picture fills the frame to every edge, with no black bars. Rich saturated colour, one warm light and one cool light, volumetric "
            f"light, shallow depth of field, cinematic composition, {plan['ratio']}. {PLAIN}")


def cast_picture(plan: dict, folder: Path) -> Path | None:
    if not plan["cast"]:
        return None
    prompt = cast_prompt(plan)
    out = place(folder, "art", "cast-" + name(prompt), ".png")
    return twice(lambda: fetch("flows/image", {"model_id": PICTURE, "prompt": prompt, "aspect_ratio": "16:9", "resolution": "2K"}, out))


def picture(plan: dict, shot: dict, folder: Path, thread: Path, cast: Path | None) -> Path:
    if shot["kind"] == "screen":
        real = thread / shot["file"]
        if not jobs.ours(real, thread):  # looked at when the plan came in; look again before it leaves the machine
            raise RuntimeError("the screen picture is gone")
        return real
    prompt = shot_prompt(plan, shot)
    out = place(folder, "art", name(prompt, plan["ratio"], cast.name if cast else ""), ".png")
    body = {"model_id": PICTURE, "prompt": prompt, "aspect_ratio": plan["ratio"], "resolution": "2K"}
    if cast and not out.exists():
        body["images"] = [inline(cast)]
    return fetch("flows/image", body, out)


def gather(work, items: list, watch: Watch, label, tool: str, workers: int = 8) -> dict:
    """Do all at once, each at most twice; the result of each, or None when it failed. Says what happens as it happens."""
    for i in items:
        watch.part(i, label(i))

    def one(i):
        head = label(i).split("  ")[0]
        watch.part(i, label(i), NOW)
        watch.log(f"{head}: sent to {tool}")
        begun = time.monotonic()
        for attempt in (1, 2):
            try:
                out = work(i)
                took = time.monotonic() - begun
                watch.part(i, label(i), DONE)
                watch.log(f"{head}: ready" + (f" after {took:.0f} s" if took >= 1 else ", kept from before"))
                return out
            except Exception as error:  # models refuse now and then for no reason that lasts
                log.warning("part %s, try %s: %s", i, attempt, str(error)[:300])
                if attempt == 1:
                    watch.part(i, label(i), NOW, "second try")
                    watch.log(f"{head}: {tool} said no, trying again")
                    time.sleep(3)
        watch.part(i, label(i), FAILED, "did not work")
        return None

    with ThreadPoolExecutor(workers) as pool:
        return dict(zip(items, pool.map(one, items)))


def short(shot: dict) -> str:
    """A shot in one line: its time and the start of what we see."""
    see = shot["see"] if len(shot["see"]) <= 62 else shot["see"][:62].rsplit(" ", 1)[0] + "\u2026"
    return f"{shot['from']:g}\u2013{shot['to']:g} s  {see}"


def draw(plan: dict, folder: Path, thread: Path, watch: Watch, first: int = 0) -> list[int]:
    """All pictures of the plan, as steps `first` and `first + 1`. Returns the numbers of shots that could not be drawn."""
    watch.step(first)
    watch.log(f"Characters: {', '.join(c['name'] for c in plan['cast'])} sent to the picture model ({PICTURE})" if plan["cast"] else "No characters to draw")
    try:
        cast = cast_picture(plan, folder)
    except Exception as error:
        raise Trouble("The picture model refused the characters. Change how they look and I'll try again.") from error
    watch.log("Characters: ready, every shot copies their faces and clothes")
    watch.step(first + 1)
    shots = plan["shots"]
    made = gather(lambda i: picture(plan, shots[i], folder, thread, cast), list(range(len(shots))), watch, lambda i: short(shots[i]), f"the picture model ({PICTURE})")
    (folder / "pictures.json").write_text(json.dumps({shots[i]["n"]: str(p) for i, p in made.items() if p}))
    return [shots[i]["n"] for i, p in made.items() if not p]


# ---- storyboard ----------------------------------------------------------------------------------
def wrap(draw_, text: str, font, width: int, most: int) -> list[str]:
    lines, line = [], ""
    for w in text.split():
        if draw_.textlength(f"{line} {w}".strip(), font=font) <= width:
            line = f"{line} {w}".strip()
        else:
            lines.append(line)
            line = w
    lines.append(line)
    lines = [l for l in lines if l]
    if len(lines) > most:
        lines = lines[:most]
        while lines[-1] and draw_.textlength(lines[-1] + "\u2026", font=font) > width:
            lines[-1] = lines[-1][:-1]
        lines[-1] += "\u2026"
    return lines


def storyboard(plan: dict, folder: Path, number: int) -> list[Path]:
    """Pictures in order with their time and words, six to a sheet so each is readable on a phone."""
    from PIL import Image, ImageDraw, ImageFont
    pictures = json.loads((folder / "pictures.json").read_text())
    tall = plan["ratio"] == "9:16"
    cols, each = (3, 6) if tall else (2, 6)
    w = 560 if tall else 900
    h = round(w * 16 / 9) if tall else round(w * 9 / 16)
    pad, foot = 36, 170
    big, small = ImageFont.truetype(str(FONTS / "NeatBold.ttf"), 38), ImageFont.truetype(str(FONTS / "NeatBold.ttf"), 30)
    out = []
    shots = plan["shots"]
    for start in range(0, len(shots), each):
        part = shots[start:start + each]
        rows = -(-len(part) // cols)
        sheet = Image.new("RGB", (pad + cols * (w + pad), pad + rows * (h + foot + pad)), "#14181f")
        pen = ImageDraw.Draw(sheet)
        for i, s in enumerate(part):
            x, y = pad + (i % cols) * (w + pad), pad + (i // cols) * (h + foot + pad)
            path = pictures.get(str(s["n"]))
            if path and Path(path).exists():
                with Image.open(path) as img:
                    img = img.convert("RGB")
                    scale = max(w / img.width, h / img.height)
                    img = img.resize((round(img.width * scale), round(img.height * scale)))
                    left, top = (img.width - w) // 2, (img.height - h) // 2
                    sheet.paste(img.crop((left, top, left + w, top + h)), (x, y))
            else:
                pen.rectangle((x, y, x + w, y + h), fill="#252b35")
                pen.text((x + 24, y + 24), "Picture still to come", font=small, fill="#9aa4b2")
            if s["text"]:
                size = big.font_variant(size=60)
                while pen.textlength(s["text"], font=size) > w - 60 and size.size > 24:
                    size = size.font_variant(size=size.size - 4)
                pen.text((x + w / 2, y + h - 50), s["text"], font=size, fill="white", anchor="mm", stroke_width=4, stroke_fill="#14181f")
            label = f"{s['from']:g}\u2013{s['to']:g} s"
            pen.text((x, y + h + 14), label, font=big, fill="#ffb83c")
            said = f"{s['who']}: \u201c{s['line']}\u201d" if s["line"] else (f"Sound: {s['sound']}" if s["sound"] else "No words")
            for k, line in enumerate(wrap(pen, said, small, w, 3)):
                pen.text((x, y + h + 64 + k * 38), line, font=small, fill="#eef1f5" if s["line"] else "#9aa4b2")
        path = folder / f"storyboard-{number}-{start // each + 1}.png"
        sheet.save(path.with_suffix(".part"), "PNG")
        path.with_suffix(".part").replace(path)
        out.append(path)
    return out


# ---- voices, moving shots, sound -------------------------------------------------------------------
def speak(line: str, how: str, voice: str, folder: Path) -> tuple[Path, list]:
    """One spoken line, and when each word starts and ends."""
    text = line
    for word, said in SAY.items():
        text = re.sub(rf"\b{word}\b", said, text, flags=re.I)
    text = f"[{how}] {text}" if how else text
    out = place(folder, "voice", name(text, voice, SPEECH), ".wav")
    times = out.with_suffix(".json")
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


def moving(plan: dict, shot: dict, still: Path, voice: Path | None, folder: Path) -> Path | None:
    """The shot as a clip, or None: a person's own screen stays the picture they gave us."""
    if shot["kind"] == "screen":
        return None
    if shot["kind"] == "talk" and voice:
        out = place(folder, "clips", name("talk", still.name, voice.name), ".mp4")
        return fetch("flows/video", {"model_id": TALK, "image": inline(still), "audio": inline(voice)}, out)
    secs = 4 if shot["seconds"] <= 3.8 else 6 if shot["seconds"] <= 5.8 else 8
    prompt = (f"{shot['see']} {shot['camera']}. The movement starts at once and something clearly changes. {plan['style']}. Faces, clothes and room stay "
              f"exactly as in the first frame. No writing or captions appear.")
    out = place(folder, "clips", name("move", still.name, prompt, secs), ".mp4")
    return fetch("flows/video", {"model_id": MOVE, "prompt": prompt, "aspect_ratio": plan["ratio"], "duration_secs": secs,
                                 "resolution": "1080p", "generate_audio": False, "start_frame": inline(still)}, out)


def sound(text: str, seconds: float, folder: Path, music: bool = False) -> Path:
    seconds = min(max(round(seconds + 0.5, 1), 1), 120 if music else 20)
    out = place(folder, "sound", name(text, seconds, music), ".mp3")
    if not out.exists():
        body = {"prompt": text, "music_length_ms": int(max(seconds, 10) * 1000), "force_instrumental": True} if music else \
            {"text": text, "duration_seconds": seconds, "prompt_influence": 0.5}
        out.write_bytes(call("POST", "music" if music else "sound-generation", body, raw=True, timeout=240))
    return out


# ---- the join ---------------------------------------------------------------------------------------
def stamp(t: float) -> str:
    c = round(max(t, 0) * 100)
    return f"{c // 360000}:{c // 6000 % 60:02d}:{c // 100 % 60:02d}.{c % 100:02d}"


def clean(text: str) -> str:
    text = text.replace("Neet-logs", "neatlogs").replace("neet-logs", "neatlogs")
    return re.sub(r"[{}\\]", "", text)


def captions(shots: list[dict], w: int, h: int, total: float) -> str:
    """The spoken words, two or three at a time, and the big words of a shot."""
    k, ev = min(w, h) / 1080, []
    longest = lambda group: max(group, key=lambda g: len(re.sub(r"\W", "", g[0])))
    for s in shots:
        groups, cur = [], []
        for word in s.get("words", []):
            cur.append(word)
            if len(cur) == 3 or re.search(r"[.?!,\u2026]$", word[0]):
                groups.append(cur)
                cur = []
        groups += [cur] if cur else []
        for i, g in enumerate(groups):
            begin = s["at"] + s["lead"] + g[0][1]
            stop = s["at"] + s["lead"] + (groups[i + 1][0][1] if i + 1 < len(groups) else g[-1][2] + 0.3)
            hot = longest(g)
            text = " ".join((r"{\1c&H3CB8FF&}" if word is hot else r"{\1c&HFFFFFF&}") + clean(word[0]) for word in g)
            ev.append(f"Dialogue: 1,{stamp(begin)},{stamp(min(stop, s['at'] + s['dur'], total))},Cap,,0,0,0,,{{\\fad(40,0)}}{text}")
        if s["text"]:
            ev.append(f"Dialogue: 2,{stamp(s['at'] + 0.15)},{stamp(s['at'] + s['dur'])},Big,,0,0,0,,{{\\fscx116\\fscy116\\t(0,110,\\fscx100\\fscy100)}}{clean(s['text'])}")
    return f"""[Script Info]
PlayResX: {w}
PlayResY: {h}
WrapStyle: 0
[V4+ Styles]
Format: Name,Fontname,Fontsize,PrimaryColour,OutlineColour,BackColour,Bold,BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,MarginV
Style: Cap,Neat Bold,{int(92 * k)},&H00FFFFFF,&H64201408,&H96000000,0,1,{4 * k:.1f},{2 * k:.1f},2,{int(70 * k)},{int(70 * k)},{int((90 if w > h else 420) * k)}
Style: Big,Neat Bold,{int(128 * k)},&H00FFFFFF,&H64201408,&H96000000,0,1,{5 * k:.1f},{3 * k:.1f},8,{int(70 * k)},{int(70 * k)},{int((80 if w > h else 260) * k)}
[Events]
Format: Layer,Start,End,Style,Name,MarginL,MarginR,MarginV,Effect,Text
""" + "\n".join(ev) + "\n"


def join(plan: dict, shots: list[dict], music: Path | None, folder: Path, out: Path, codec: str = "", watch: Watch = Watch()) -> Path:
    """Shots cut hard on their first word, voices on top, music that ducks under them, loudness for the web."""
    w, h = (1080, 1920) if plan["ratio"] == "9:16" else (1920, 1080)
    total = sum(s["dur"] for s in shots)
    (folder / "words.ass").write_text(captions(shots, w, h, total))
    cmd, graph, n = ["nice", "ffmpeg", "-v", "error", "-y"], [], len(shots)
    for i, s in enumerate(shots):
        frames = round(s["dur"] * 24)
        if s["clip"]:
            cmd += ["-t", f"{s['dur'] + 0.3:.2f}", "-i", str(s["clip"])]
            cut = s.get("cut")
            crop = lambda z, y: f"crop=iw/{z}:ih/{z}:(iw-iw/{z})/2:(ih-ih/{z})*{y}"
            fit = f"scale={w}:{h}:force_original_aspect_ratio=increase:flags=lanczos,crop={w}:{h},setsar=1"
            head = f"[{i}:v]fps=24,tpad=stop_mode=clone:stop_duration=8,trim=end_frame={frames},setpts=PTS-STARTPTS"
            if cut:  # the same clip seen closer from a word onward: a cut without a second shot
                graph.append(f"{head},split[a{i}][b{i}];[a{i}]trim=0:{cut:.3f},setpts=PTS-STARTPTS,{fit}[c{i}];"
                             f"[b{i}]trim=start={cut:.3f},setpts=PTS-STARTPTS,{crop(1.28, 0.3)},{fit}[d{i}];[c{i}][d{i}]concat=n=2:v=1:a=0,fps=24,"
                             f"trim=end_frame={frames}[v{i}]")
            else:
                graph.append(f"{head},{fit}[v{i}]")
        else:
            cmd += ["-loop", "1", "-framerate", "24", "-t", f"{s['dur'] + 0.3:.2f}", "-i", str(s["still"])]
            fit = "decrease" if s["kind"] == "screen" else "increase"
            fill = f"pad={w * 2}:{h * 2}:(ow-iw)/2:(oh-ih)/2:color=0x14181f" if s["kind"] == "screen" else f"crop={w * 2}:{h * 2}"
            graph.append(f"[{i}:v]scale={w * 2}:{h * 2}:force_original_aspect_ratio={fit},{fill},zoompan=z='1+0.10*on/{frames}':x='(iw-iw/zoom)/2':"
                         f"y='(ih-ih/zoom)/2':d=1:s={w}x{h}:fps=24,trim=end_frame={frames},setpts=PTS-STARTPTS,setsar=1[v{i}]")
    ass = str(folder / "words.ass").replace("\\", "/").replace(":", "\\:").replace("'", "")
    graph.append("".join(f"[v{i}]" for i in range(n)) + f"concat=n={n}:v=1:a=0,format=yuv420p,ass='{ass}':fontsdir='{FONTS}'[v]")
    j, said, bed = n, [], []

    def layer(path: Path, at: float, more: str, into: list) -> None:
        nonlocal j
        cmd.extend(["-i", str(path)])
        ms = round(at * 1000)
        graph.append(f"[{j}:a]aresample=48000,aformat=channel_layouts=stereo,{more},adelay={ms}|{ms},apad,atrim=0:{total:.3f}[x{j}]")
        into.append(f"[x{j}]")
        j += 1

    for s in shots:
        if s.get("voice"):
            layer(s["voice"], s["at"] + s["lead"], "loudnorm=I=-16:TP=-2:LRA=9,aresample=48000,acompressor=threshold=-18dB:ratio=3:attack=5:release=90", said)
        if s.get("effect"):
            keep = min(s["dur"] + 0.4, total - s["at"])
            layer(s["effect"], s["at"], f"atrim=0:{keep:.3f},afade=t=out:st={max(keep - 0.35, 0):.3f}:d=0.35,volume={-15 if s.get('voice') else -8}dB", bed)
    if music:
        layer(music, 0, f"atrim=0:{total:.3f},afade=t=out:st={max(total - 1.5, 0):.3f}:d=1.5,volume=-15dB", bed)
    mix = lambda parts, label: graph.append((f"{''.join(parts)}amix={len(parts)}:normalize=0" if parts else f"anullsrc=r=48000:cl=stereo,atrim=0:{total:.3f}") + label)
    mix(said, ",asplit=2[vo][key]")
    mix(bed, "[bed]")
    graph.append("[bed][key]sidechaincompress=threshold=0.02:ratio=6:attack=40:release=280[duck];[vo][duck]amix=2:normalize=0,"
                 "loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000[a]")
    rate = min(9_000_000, int(MAX_FILM * 8 * 0.9 / total) - 192_000)
    video = codec or os.environ.get("NEATCONTENT_VIDEO_CODEC", "libx264")
    cmd += ["-filter_complex", ";".join(graph), "-map", "[v]", "-map", "[a]", "-t", f"{total:.3f}", "-c:v", video, "-b:v", str(rate), "-maxrate", str(rate),
            "-bufsize", str(rate * 2), *(["-preset", "veryfast"] if video == "libx264" else []), "-pix_fmt", "yuv420p", "-color_range", "tv",
            "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(out)]
    encode(cmd, total, watch, n)
    watch.part("sound", "Sound level", NOW)
    watch.log("Sound: measuring the whole film and lifting it to the level the web expects")
    louder(out)
    watch.part("sound", "Sound level", DONE)
    return out


def encode(cmd: list[str], total: float, watch: Watch, shots: int) -> None:
    """Run the join and say how far it is."""
    label = f"Joining {shots} shots, voices, music and captions"
    watch.part("join", label, NOW, "0%")
    watch.log(f"ffmpeg: {label.lower()}, {total:.0f} s of film")
    with tempfile.TemporaryFile("w+") as errors:
        proc = subprocess.Popen(cmd[:-1] + ["-progress", "pipe:1", "-nostats", cmd[-1]], stdout=subprocess.PIPE, stderr=errors, text=True)
        stop = threading.Timer(1500, proc.kill)
        stop.start()
        try:
            for line in proc.stdout:
                found = re.match(r"out_time_us=(\d+)", line)
                if found:
                    watch.part("join", label, NOW, f"{min(int(found[1]) / 1e4 / total, 100):.0f}%")
            code = proc.wait()
        finally:
            stop.cancel()
            proc.stdout.close()
        if code:
            errors.seek(0)
            raise RuntimeError("join failed: " + errors.read()[-1500:])
    watch.part("join", label, DONE)


def louder(film: Path, goal: float = -14.0) -> Path:
    """One pass cannot reach the goal when quiet and loud parts alternate: measure the result, then lift it under a limiter."""
    heard = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(film), "-vn", "-af", "ebur128", "-f", "null", "-"], capture_output=True, text=True).stderr
    now = re.findall(r"I:\s+(-?[\d.]+) LUFS", heard)
    if not now or not 0.5 < goal - float(now[-1]) < 20:
        return film
    part = film.with_name("louder-" + film.name)
    done = subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(film), "-c:v", "copy", "-af",
                           f"volume={goal - float(now[-1]):.2f}dB,aresample=192000,alimiter=limit=0.8:attack=3:release=80:level=false,aresample=48000",
                           "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(part)], capture_output=True, text=True)
    if done.returncode:
        log.warning("kept the quieter sound: %s", done.stderr[-300:])
        part.unlink(missing_ok=True)
        return film
    return part.replace(film)


def timeline(plan: dict, parts: dict) -> list[dict]:
    """The real length of each shot: the voice decides, the plan decides when nobody speaks."""
    shots, at = [], 0.0
    for s in plan["shots"]:
        p = parts[s["n"]]
        mouth = s["kind"] == "talk" and p.get("clip")  # the lips start with the clip
        lead = 0.12 if p.get("voice") and not mouth else 0
        words_ = p.get("words") or []
        end = max(words_[-1][2] if words_ else 0, 0)
        dur = lead + end + 0.3 if p.get("voice") else s["seconds"]
        if p.get("voice") and s["kind"] != "talk":
            dur = max(dur, s["seconds"])
        dur = round(dur * 24) / 24
        cut = None
        if mouth and dur > 2.6:  # go closer on the word nearest the middle
            cut = min((b for _, b, _ in words_[1:]), key=lambda b: abs(b - dur * 0.45), default=None)
            cut = round(cut * 24) / 24 if cut and 0.8 < cut < dur - 0.8 else None
        shots.append({**s, **p, "at": at, "dur": dur, "lead": lead, "cut": cut})
        at += dur
    return shots


STEPS = ["Characters", "Pictures", "Voices", "Moving shots", "Music and sounds", "Putting it together"]


def make(plan: dict, folder: Path, thread: Path, voices: dict, number: int, watch: Watch) -> tuple[Path, list[int]]:
    """The whole film. Returns it, and the shots that had to stay still pictures."""
    lost = draw(plan, folder, thread, watch)
    if lost:
        raise Trouble(f"I couldn't draw shot {', '.join(map(str, lost))}. Change what happens there, or press Make the film to try again.")
    stills = {int(k): Path(v) for k, v in json.loads((folder / "pictures.json").read_text()).items()}
    cast = {c["name"]: c for c in plan["cast"]}
    fallback = next(iter(voices.values()), None)
    kinds = {s["n"]: s for s in plan["shots"]}
    talking = [s["n"] for s in plan["shots"] if s["line"]]
    if talking and not fallback:
        raise Trouble("No voice is set up yet, so I can't make a film where people speak.")

    def say(n: int):
        s = kinds[n]
        voice = voices.get((cast.get(s["who"]) or {}).get("voice", "")) or fallback
        return speak(s["line"], s["how"], voice["voice_id"], folder)

    watch.step(2)
    lines = gather(say, talking, watch, lambda n: f"{kinds[n]['who'] or 'Voice'}  \u201c{kinds[n]['line']}\u201d", f"the voice model ({SPEECH})", workers=3)
    if any(v is None for v in lines.values()):
        raise Trouble("The voices didn't answer. Press Make the film to try again: the pictures are kept.")
    watch.step(3)
    clips = gather(lambda n: moving(plan, kinds[n], stills[n], lines[n][0] if n in lines else None, folder), list(kinds), watch,
                   lambda n: short(kinds[n]), "the video model", workers=10)
    watch.step(4)
    parts = {n: {"still": stills[n], "clip": clips[n], **({"voice": lines[n][0], "words": lines[n][1]} if n in lines else {})} for n in kinds}
    shots = timeline(plan, parts)
    total = sum(s["dur"] for s in shots)
    wanted = [i for i, s in enumerate(shots) if s["sound"]]
    score = plan["music"] + f". Instrumental film score, {round(total)} seconds, starts at once."
    effects = gather(lambda i: sound(shots[i]["sound"], shots[i]["dur"], folder) if i >= 0 else sound(score, total, folder, True),
                     wanted + ([-1] if plan["music"] else []), watch, lambda i: f"Sound  {shots[i]['sound']}" if i >= 0 else f"Music  {plan['music']}",
                     "the sound model", workers=4)
    for i in wanted:
        shots[i]["effect"] = effects[i]
    watch.step(5)
    film = join(plan, shots, effects.get(-1), folder, folder / f"film-{number}.mp4", watch=watch)
    return film, [n for n, c in clips.items() if c is None and kinds[n]["kind"] != "screen"]

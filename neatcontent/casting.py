"""Private Slack controls for opt-in, versioned ensemble productions.

The operator stages one local project. Neither a model nor a chat message
may set the cast, audience, consent records or director.
"""

from __future__ import annotations

import hashlib
import json
import logging
import re
import secrets
import shutil
import tempfile
import threading
from pathlib import Path

from . import crew, feedback, filmkit, jobs, people

PREFIX = "neatcontent_film_cast_"
LOCK = threading.RLock()
log = logging.getLogger(__name__)


def root(home):
    return Path(home) / "team-cast"


def project(home):
    spec = json.loads((Path(home) / "team-film.json").read_text())
    cast = spec["cast"]
    ids = {m["id"] for m in cast}
    if not 1 <= len(cast) == len(ids) <= 24 or not all(re.fullmatch(r"[UW][A-Z0-9]+", u) for u in ids):
        raise ValueError("Invalid team members")
    if spec["director"] not in ids or not spec["audience"].strip():
        raise ValueError("Missing director or audience")
    return spec


def record(home, user):
    path = root(home) / user / "record.json"
    return json.loads(path.read_text()) if path.exists() else {}


def save(home, user, state):
    folder = root(home) / user
    folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    temp = folder / "record.tmp"
    temp.write_text(json.dumps(state))
    temp.replace(folder / "record.json")


def digest(data):
    return hashlib.sha256(json.dumps(data, sort_keys=True).encode()).hexdigest()


def card(bot, channel, thread, user, text, buttons=()):
    blocks = [{"type": "section", "text": {"type": "plain_text", "text": text}}]
    if buttons:
        blocks.append(
            {
                "type": "actions",
                "elements": [
                    feedback.button(PREFIX + cmd, label, feedback.draft_value(user, f"{channel}:{token}"))
                    for cmd, label, token in buttons
                ],
            }
        )
    bot.client.chat_postMessage(channel=channel, thread_ts=thread, text=text, blocks=blocks)


def existing(home, user):
    """Only offer the owner's exact sheet. Ambiguous legacy caches require a redraw."""
    key = people.of(home, user)
    if not key:
        return None
    member = people.known(home)[key]
    files = [
        p
        for p in people.folder(home).glob(key + "-*.png")
        if not p.is_symlink() and p.is_file() and (not member.get("sheet") or member["sheet"] == p.name)
    ]
    if len(files) == 1:
        return files[0], member.get("looks", "")


def profile(bot, channel, thread, user):
    state = record(bot.home, user)
    if state.get("drawing"):
        card(bot, channel, thread, user, "Your drawing is in the film queue.")
        return
    if preview := state.get("preview"):
        bot.client.files_upload_v2(
            channel=channel,
            thread_ts=thread,
            file_uploads=[{"file": str(root(bot.home) / user / "preview.png"), "filename": "preview.png"}],
        )
        card(
            bot,
            channel,
            thread,
            user,
            "Keep this drawing for team films? Each script needs a separate yes.",
            [
                (cmd, label, preview)
                for cmd, label in (("keep", "Use it"), ("draw", "Draw again"), ("discard", "Discard preview"))
            ],
        )
        return
    text = "Your team avatar is saved. " if state.get("sheet") else ""
    member = next(m for m in project(bot.home)["cast"] if m["id"] == user)
    if member.get("wears_glasses"):
        text += "Choose a drawing without sunglasses. We add them in the first portrait and remove them in the second. "
    text += (
        "Drawing sends your Slack profile photo to the film providers for a private preview. "
        "You choose whether to save it. This does not authorize a film or voice. "
        "DM “team film” to review your part."
    )
    version = digest(state)
    actions = [("draw", "Draw my avatar", version)]
    if existing(bot.home, user):
        actions.append(("reuse", "Preview existing avatar", version))
    if state.get("sheet"):
        actions.append(("remove", "Remove my avatar", version))
    card(bot, channel, thread, user, text, actions)


def intercept(bot, event):
    command = event.get("text", "").strip().casefold()
    user, channel = event.get("user"), event["channel"]
    if (
        command not in ("my avatar", "team film")
        or not user
        or not channel.startswith("D")
        or not (Path(bot.home) / "team-film.json").exists()
    ):
        return False
    thread = event.get("thread_ts") or event["ts"]
    try:
        spec = project(bot.home)
        if user not in {m["id"] for m in spec["cast"]}:
            card(bot, channel, thread, user, "You’re not on this team film’s cast list.")
        elif command == "my avatar":
            profile(bot, channel, thread, user)
        else:
            review(bot, channel, thread, user, spec)
    except (OSError, ValueError, TypeError, KeyError):
        card(bot, channel, thread, user, "The team film setup needs attention. Ask the director to check it.")
    return True


def press(bot, channel, thread, user, action, key):
    from . import app, film

    owner_channel, _, token = key.partition(":")
    if (
        not user
        or not (Path(bot.home) / "team-film.json").is_file()
        or not app.may_ask(user)
        or not channel.startswith("D")
        or channel != owner_channel
    ):
        return
    with LOCK:
        spec = project(bot.home)
        if user not in {m["id"] for m in spec["cast"]}:
            return
        state = record(bot.home, user)
        folder = root(bot.home) / user
        preview = state.get("preview")
        if action in ("approve", "decline", "render"):
            decision(bot, channel, thread, user, spec, action, token)
            return
        if state.get("drawing") or token != (preview or digest(state)):
            return
        if action == "reuse" and not preview:
            if found := existing(bot.home, user):
                path, looks = found
                folder.mkdir(mode=0o700, parents=True, exist_ok=True)
                shutil.copyfile(path, folder / "preview.png")
                save(bot.home, user, dict(state, preview=secrets.token_hex(16), preview_looks=looks))
                profile(bot, channel, thread, user)
            return
        if action == "draw":
            if not filmkit.ready():
                card(bot, channel, thread, user, "The drawing provider is unavailable.")
                return
            version = secrets.token_hex(16)
            save(bot.home, user, {**state, "drawing": version})
            try:
                film.queue(bot, "cast", user, channel, thread, 0, extra={"drawing": version})
            except Exception:
                save(bot.home, user, state)
                raise
            card(bot, channel, thread, user, "Your private preview is queued.")
            return
        if action == "remove" and state.get("sheet"):
            shutil.rmtree(folder)
            card(
                bot,
                channel,
                thread,
                user,
                "Removed your team avatar and team film approval. Prior Slack uploads remain.",
            )
            return
        if not preview or action not in ("keep", "discard"):
            return
        if action == "keep":
            (folder / "preview.png").replace(folder / "avatar.png")
            state = {"sheet": preview, "looks": state["preview_looks"]}
        else:
            (folder / "preview.png").unlink(missing_ok=True)
            del state["preview"], state["preview_looks"]
        save(bot.home, user, state)
        card(
            bot,
            channel,
            thread,
            user,
            "Saved. DM “team film” to review your part." if action == "keep" else "Preview discarded.",
        )


def draw(bot, job, token):
    folder = root(bot.home) / job.user
    if record(bot.home, job.user).get("drawing") != token:
        return
    with tempfile.TemporaryDirectory(dir=folder) as tmp:
        faces = people.Faces(bot, {"self": job.user})
        faces.folder = Path(tmp)
        photo = faces.photo("self")
        result = crew.run("looks", f"The photo: {photo}", Path(tmp), job, bot.home, 120, runner=bot.runner)
        looks = (result or {}).get("looks", "").strip()[:200]
        if not looks:
            raise ValueError("No clear face")
        member = next(m for m in project(bot.home)["cast"] if m["id"] == job.user)
        if member.get("wears_glasses"):
            looks += ". For the removable sunglasses gag, draw both views without sunglasses. Eyes visible."
        sheet = filmkit.avatar("self", looks, faces)
        with LOCK:
            state = record(bot.home, job.user)
            if state.get("drawing") != token:
                return
            sheet.replace(folder / "preview.png")
            del state["drawing"]
            save(bot.home, job.user, dict(state, preview=token, preview_looks=looks))
    profile(bot, job.channel, job.thread, job.user)


def work(bot, job):
    from . import app

    order = {}
    try:
        order = json.loads(job.text)
        if not app.may_ask(job.user) or job.user not in {m["id"] for m in project(bot.home)["cast"]}:
            if order.get("render"):
                (root(bot.home) / ("render-" + order["render"])).unlink(missing_ok=True)
            return
        if "drawing" in order:
            draw(bot, job, order["drawing"])
        else:
            render(bot, job, order["render"])
    except Exception as error:  # noqa: BLE001 - queued jobs must be closed even on provider errors
        log.warning("team film stopped: %s", type(error).__name__)
        card(
            bot,
            job.channel,
            job.thread,
            job.user,
            "Stopped. Check your photo and DM “my avatar” or reopen “team film” for the current status.",
        )
    finally:
        if "drawing" in order:
            with LOCK:
                state = record(bot.home, job.user)
                if state.get("drawing") == order["drawing"]:
                    del state["drawing"]
                    save(bot.home, job.user, state)
        bot.forget(job)


def readiness(home, spec):
    """Bind each yes to script, audience, proof, approved drawing and actual voice."""
    from . import app, film
    from .ensemble import validate

    validate(spec)
    voices = film.voices(home)
    media = {}
    for shot in spec["shots"]:
        if proof := shot.get("proof"):
            file = Path(home) / "team-footage" / proof
            media[proof] = hashlib.sha256(file.read_bytes()).hexdigest() if file.is_file() else ""
    version = digest([spec, media])
    owners = {}
    for voice in voices.values():
        if (
            voice.get("agreement")
            and voice.get("slack")
            and owners.setdefault(voice["voice_id"], voice["slack"]) != voice["slack"]
        ):
            raise ValueError("Ambiguous voice owner")
    rows = {}
    for m in spec["cast"]:
        user = m["id"]
        state = record(home, user)
        picture = root(home) / user / "avatar.png"
        voice = None
        speaks = any(s.get("speaker") == user for s in spec["shots"]) and spec["audio"] == "voice"
        if speaks:
            voice = next((v for v in voices.values() if v.get("slack") == user and v.get("agreement")), None)
        art = hashlib.sha256(picture.read_bytes()).hexdigest() if picture.exists() else None
        token = digest([version, user, state.get("sheet"), state.get("looks"), art, voice, state.get("epoch")])
        if not app.may_ask(user):
            status = "needs bot access"
        elif not state.get("sheet") or not art:
            status = "needs an avatar"
        elif speaks and not voice:
            status = "needs an agreed voice"
        elif not all(media.values()):
            status = "waiting for the demo recording"
        elif token == state.get("approval"):
            status = "ready"
        else:
            status = "review needed"
        rows[user] = {
            "token": token,
            "name": m["name"],
            "status": status,
            "voice": voice,
            "looks": state.get("looks"),
            "picture": picture,
        }
    return rows


def permit(rows):
    if all(r["status"] == "ready" for r in rows.values()):
        return digest([r["token"] for r in rows.values()])
    return ""


def review(bot, channel, thread, user, spec):
    rows = readiness(bot.home, spec)
    mine = rows[user]
    director = spec["director"]
    intro = (
        f"{spec['title']} • {spec['audience']}\nPrivate draft goes to {rows[director]['name']}. "
        "No publishing. Send “my avatar” for drawing controls.\n"
        f"Your part as {mine['name']} • {'your recorded voice' if mine['voice'] else 'no personal audio'}."
    )
    detail = []
    at = 0
    for s in spec["shots"]:
        if user in s["players"] or user == director:
            line = f"{at:g}–{at + s['seconds']:g}s  {s['see']}"
            if s.get("camera"):
                line += "\n" + s["camera"]
            if s.get("line"):
                line += f"\n{rows[s['speaker']]['name']} — “{s['line']}”"
            if s.get("text"):
                line += f"\nOn screen — {s['text']}"
            detail.append(line)
        at += s["seconds"]
    if user == director:
        detail.extend(f"{r['name']} • {r['status']}" for r in rows.values())
    text = intro
    for line in detail:
        if len(text) + len(line) > 2600:
            card(bot, channel, thread, user, text)
            text = ""
        text += "\n\n" + line
    actions = []
    if mine["status"] == "review needed":
        actions.append(("approve", "Approve my part", mine["token"]))
    if record(bot.home, user).get("approval"):
        actions.append(("decline", "Withdraw", mine["token"]))
    if user == director and (version := permit(rows)):
        actions.append(("render", "Render private draft", version))
        text += "\nRendering uses paid credits."
    card(bot, channel, thread, user, text + "\nYour status • " + mine["status"], actions)


def decision(bot, channel, thread, user, spec, action, token):
    from . import film

    rows = readiness(bot.home, spec)
    mine = rows[user]
    state = record(bot.home, user)
    if action == "render":
        if user != spec["director"] or not token or token != permit(rows):
            return
        lock = root(bot.home) / ("render-" + token)
        try:
            lock.touch(exist_ok=False)
        except FileExistsError:
            card(bot, channel, thread, user, "Already queued or delivered for these approvals.")
            return
        try:
            film.queue(bot, "cast", user, channel, thread, 0, extra={"render": token})
        except Exception:
            lock.unlink(missing_ok=True)
            raise
        card(bot, channel, thread, user, "The private team film is queued.")
        return
    if token != mine["token"]:
        card(bot, channel, thread, user, "That review expired. DM “team film” for the latest version.")
        return
    if action == "decline":
        state.pop("approval", None)
        state["epoch"] = secrets.token_hex(16)
    elif mine["status"] == "review needed":
        state["approval"] = token
    else:
        return
    save(bot.home, user, state)
    review(bot, channel, thread, user, spec)


def render(bot, job, token):
    from . import ensemble, film, live

    lock = root(bot.home) / ("render-" + token)
    if not lock.is_file() or lock.read_text() == "sent":
        return
    watch = None
    try:
        spec = project(bot.home)
        rows = readiness(bot.home, spec)
        if job.user != spec["director"] or not token or permit(rows) != token:
            raise ValueError("Approval changed")
        folder = jobs.plain_dir(root(bot.home) / token)
        watch = live.Message(bot.client, job.channel, job.thread, "Making the team film", film.STEPS)
        result = ensemble.make(bot, job, spec, rows, folder, watch)
        with LOCK:
            if permit(readiness(bot.home, project(bot.home))) != token:
                raise ValueError("Approval changed")
            notes = list(result["wrong"]) + list(result.get("hints", []))
            if result["stills"]:
                notes.append("Some motion shots are stills. Check the edit.")
            bot.client.files_upload_v2(
                channel=job.channel,
                thread_ts=job.thread,
                initial_comment="Private team draft. Check every face and line before sharing. "
                + " ".join(notes)[:600],
                file_uploads=[{"file": str(result["film"]), "filename": "team-film.mp4"}],
            )
            lock.write_text("sent")
        watch.step(len(film.STEPS))
        watch.finish("Private draft delivered")
    except Exception:
        if watch is not None:
            watch.finish()
        if lock.read_text() != "sent":
            lock.unlink(missing_ok=True)
        raise

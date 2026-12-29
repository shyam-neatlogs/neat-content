"""Opt-in film briefs and checks shared by the plan card and renderer."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

FORMATS = ("team", "lesson", "product", "event", "skit")
FIELDS = ("format", "presentation", "audience", "audio", "script_mode")


def brief(doc: dict) -> dict:
    if not any(k in doc for k in FIELDS):
        return {}  # keep plans from before the brief working
    purpose = doc.get("format") if doc.get("format") in FORMATS else "product"
    default = {"team": "badges", "skit": "illustrated"}.get(purpose, "screens")
    audience = doc.get("audience")
    return {"format": purpose, "presentation": doc.get("presentation") if doc.get("presentation") in
            ("screens", "badges", "illustrated") else default,
            "audience": " ".join(audience.split())[:100] if isinstance(audience, str) else "",
            "audio": "captions" if doc.get("audio") == "captions" else "voice",
            "script_mode": "exact" if doc.get("script_mode") == "exact" else "rewrite"}


def editorial(plan: dict) -> bool:
    return plan.get("presentation") in ("screens", "badges")


def check(plan: dict, faces: dict, voices: dict, stock: dict) -> str:
    """Validate before looking up cached media as well as before new paid work."""
    silent = plan.get("audio") == "captions"
    cast = {c["name"]: c for c in plan["cast"]}
    if len({n.casefold() for n in cast}) != len(plan["cast"]):
        return "Give each speaker a distinct name."
    for c in cast.values():
        person = c.get("person")
        if c.get("unavailable") or person and person not in faces:
            return f"{c['name']} isn't on the approved team list. Change the cast first."
        if person:
            registered = faces[person].get("name", "").casefold()
            if registered.strip() and c["name"].casefold() not in (registered, registered.split()[0], person):
                return f"Use the registered name for {person} before requesting their approval."
        elif any(c["name"].casefold() in (key, row.get("name", "").casefold()) for key, row in faces.items()):
            return f"Select the approved person for {c['name']} or choose a distinct narrator."
    for s in plan["shots"]:
        if editorial(plan) and s["kind"] in ("talk", "action") and not s.get("wants"):
            return "Use a real screen or a card here. Choose an illustrated film for drawn scenes."
        if not s["line"]:
            continue
        c = cast.get(s["who"])
        if not c:
            return f"Choose a speaker for shot {s['n']} before making it."
        if silent:
            continue
        person, voice = c.get("person"), c["voice"]
        entry = voices.get(voice, {})
        if person:
            owner = faces[person].get("slack")
            valid = voice == person and entry.get("agreement") and entry.get("slack", owner) == owner
        else:
            valid = voice in stock
        if not valid or not entry.get("voice_id"):
            return f"Check the approved voice for {c['name']} or request captions only."
    return ""


def review_key(plan: dict, member: dict, voice: dict) -> str:
    """A review belongs to this speaker, destination and precise draft, never model output."""
    content = {k: plan.get(k) for k in (*FIELDS, "title", "idea", "cast", "ratio")}
    content["shots"] = [{k: s.get(k) for k in ("who", "line", "how", "file", "headline", "label", "text", "score", "tell", "milestones", "portrait")}
                        for s in plan["shots"]]
    payload = json.dumps([content, member, voice if plan.get("audio") == "voice" else {}], sort_keys=True)
    return hashlib.sha256(payload.encode()).hexdigest()


def approvals(plan: dict, folder: Path, number: int, team: dict, voices: dict) -> dict:
    """Only the bot writes in this folder, outside the writer's thread sandbox."""
    if not plan.get("format"):
        return {}
    result = {}
    for c in plan["cast"]:
        person = c.get("person")
        if person and person in team:
            member = team[person]
            digest = review_key(plan, member, voices.get(person, {}))
            result[member["slack"]] = (c["name"], folder / f"review-{number}-{digest}")
    return result

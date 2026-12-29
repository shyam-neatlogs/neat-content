"""The teammates who may appear in films as drawn characters, and their Slack profile photos.

<home>/people/people.json lists them: {"shyam": {"name": "Shyam", "slack": "U1", "looks": "messy hair, big headphones, ..."}}.
Only people on this list are ever drawn after a real photo. A photo is fetched once; the avatar made from it is reused in every film.
"""
from __future__ import annotations

import json
import re
import threading
import urllib.parse
import urllib.request
from pathlib import Path


def folder(home: Path) -> Path:
    return Path(home) / "people"


def known(home: Path) -> dict:
    try:
        doc = json.loads((folder(home) / "people.json").read_text())
    except (OSError, ValueError):
        return {}
    return {k: v for k, v in doc.items() if re.fullmatch(r"[a-z]{2,30}", k) and isinstance(v, dict) and v.get("slack")}


LOCK = threading.Lock()


def of(home: Path, slack: str) -> str:
    """The key of a teammate by their Slack ID, when they are on the list."""
    return next((k for k, v in known(home).items() if v["slack"] == slack), "")


def new_key(home: Path, name: str, slack: str) -> str:
    base = re.sub(r"[^a-z]", "", (name.split() or [""])[0].lower())[:24] or "teammate"
    base = base if len(base) > 1 else base + "x"
    taken = {k for k, v in known(home).items() if v["slack"] != slack}
    for path in folder(home).glob("asking-*.json"):
        try:  # somebody else is looking at their drawing right now
            taken |= {json.loads(path.read_text())["key"]} if path.stem != f"asking-{slack}" else set()
        except (OSError, ValueError, KeyError, TypeError):
            pass
    try:  # a key is also the name of a voice: nobody gets the voice of another person
        taken |= {k for k, v in json.loads((Path(home) / "voices.json").read_text()).items() if of(home, slack) != k and (not isinstance(v, dict) or v.get("slack") != slack)}
    except (OSError, ValueError, AttributeError):
        pass
    return next(k for k in [base] + [base + c for c in "bcdefghijklmnopqrstuvwxyz"] if k not in taken)


def add(home: Path, key: str, name: str, slack: str, looks: str, sheet: str = "") -> None:
    """Called only after that person pressed the button themself."""
    with LOCK:
        path = folder(home) / "people.json"
        try:
            doc = json.loads(path.read_text())
        except FileNotFoundError:
            doc = {}
        doc[key] = {"name": name, "slack": slack, "looks": looks, "agreed": "pressed Use it in Slack"}
        if sheet:
            doc[key]["sheet"] = sheet
        path.parent.mkdir(parents=True, exist_ok=True)
        part = path.with_suffix(".part")
        part.write_text(json.dumps(doc, indent=1))
        part.replace(path)


def drop(home: Path, slack: str) -> None:
    """They do not want to be in films any more."""
    with LOCK:
        path = folder(home) / "people.json"
        try:
            doc = json.loads(path.read_text())
        except (OSError, ValueError):
            return
        part = path.with_suffix(".part")
        part.write_text(json.dumps({k: v for k, v in doc.items() if not (isinstance(v, dict) and v.get("slack") == slack)}, indent=1))
        part.replace(path)


class Faces:
    """Gives the film maker a teammate's profile photo."""

    def __init__(self, bot, asking: dict | None = None):
        """asking: {key: slack id} of somebody who asked to be drawn and has not said yes to the drawing."""
        self.client, self.home, self.folder, self.asking = bot.client, bot.home, folder(bot.home), asking or {}

    def photo(self, key: str) -> Path:
        self.folder.mkdir(parents=True, exist_ok=True)
        out = self.folder / f"{key}-photo.jpg"
        if not out.exists():
            profile = self.client.users_info(user=self.asking.get(key) or known(self.home)[key]["slack"])["user"].get("profile", {})
            url = next(profile[k] for k in ("image_1024", "image_512", "image_192") if profile.get(k))
            host = urllib.parse.urlparse(url)
            if host.scheme != "https" or not re.fullmatch(r"([a-z0-9-]+\.)*(slack-edge\.com|slack\.com|gravatar\.com)", host.hostname or ""):
                raise ValueError("the profile photo is not on Slack")
            with urllib.request.urlopen(url, timeout=60) as resp:
                data = resp.read(10_000_000)
            from io import BytesIO
            from PIL import Image
            part = out.with_suffix(".part")
            with Image.open(BytesIO(data)) as img:
                img.convert("RGB").save(part, "JPEG", quality=95)
            part.replace(out)
        return out

"""The teammates who may appear in films as drawn characters, and their Slack profile photos.

<home>/people/people.json lists them: {"shyam": {"name": "Shyam", "slack": "U1", "looks": "messy hair, big headphones, ..."}}.
Only people on this list are ever drawn after a real photo. A photo is fetched once; the avatar made from it is reused in every film.
"""
from __future__ import annotations

import json
import re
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


class Faces:
    """Gives the film maker a teammate's profile photo."""

    def __init__(self, bot):
        self.client, self.home, self.folder = bot.client, bot.home, folder(bot.home)

    def photo(self, key: str) -> Path:
        out = self.folder / f"{key}-photo.jpg"
        if not out.exists():
            profile = self.client.users_info(user=known(self.home)[key]["slack"])["user"].get("profile", {})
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

"""What films somebody likes. A press on Like or Approve under a film keeps how that film was made: its cut, its look, its pace, its sound.
The next film starts from there. Only the person's own presses count, and `forget my taste` deletes it.
"""
from __future__ import annotations

import json
import logging
import re
import time
from pathlib import Path

from . import jobs

log = logging.getLogger("neatcontent.taste")
KEEP = 12
ABOUT = re.compile(r"\b(?:film|video|reel|clip|shot|scene|cut|caption|subtitle|music|sound|voice|effect|transition|animation|zoom|colou?r|picture|character|avatar)s?\b", re.I)


def path_of(home: Path, user: str) -> Path:
    return Path(home) / "taste" / f"{jobs.safe(user)}.json"


def films(home: Path, user: str) -> list[dict]:
    try:
        doc = json.loads(path_of(home, user).read_text())
        return [f for f in doc if isinstance(f, dict)] if isinstance(doc, list) else []
    except (OSError, ValueError):
        return []


def keep(home: Path, user: str, key: str, plan: dict) -> None:
    """One liked film, newest first. The same film is kept once, as it was at the last press."""
    shots = plan.get("shots") or []
    row = {"key": key, "on": time.strftime("%Y-%m-%d"), "title": plan.get("title", ""), "kind": plan.get("format") or "story", "ratio": plan.get("ratio", ""), "seconds": round(plan.get("seconds") or 0),
           "pace": round((plan.get("seconds") or 0) / max(len(shots), 1), 1), "cut": (plan.get("edit") or {}).get("style", ""), "drawn": plan.get("style", "")[:80], "feel": plan.get("feel", "")[:160],
           "music": plan.get("music", "")[:160], "captions": (plan.get("captions") or {}).get("size", 1) if (plan.get("captions") or {}).get("show", True) else "none"}
    path = path_of(home, user)
    jobs.plain_dir(path.parent)
    new = path.with_suffix(".tmp")
    new.write_text(json.dumps([row] + [f for f in films(home, user) if f.get("key") != key][:KEEP - 1], indent=1))
    new.replace(path)


def forget(home: Path, user: str) -> None:
    path_of(home, user).unlink(missing_ok=True)


def of(bot, user: str) -> str:
    """Their taste in films, as text for the one who plans or cuts the next one. Empty: we do not know it yet."""
    rows = [f"- \u201c{f.get('title')}\u201d ({f.get('on')}): {f.get('kind')}, {f.get('ratio')}, {f.get('seconds')} s, a new shot every {f.get('pace')} s, cut `{f.get('cut') or 'usual'}`, drawn: {f.get('drawn')}. "
            f"Music: {f.get('music') or 'none'}. Captions: {f.get('captions')}." + (f" Feel: {f['feel']}." if f.get("feel") else "") for f in films(bot.home, user)[:5]]
    rules = [r["rule"] for r in bot.store.rules(user) if ABOUT.search(r["rule"])][-8:]
    if not rows and not rules:
        return ""
    return ("\n\nThis person's own taste in films. What they ask for now comes first, then their rules, then this. Our quality rules always stay. Never copy a film they had: same taste, new idea.\n" +
            ("Rules they confirmed:\n" + "\n".join(f"- {r}" for r in rules) + "\n" if rules else "") + ("Films of theirs they liked:\n" + "\n".join(rows) if rows else ""))

"""Writes to a person's voice folder. Only this code writes there: the agent can read it, never change it.
Rules arrive here only after the person pressed Remember."""
from __future__ import annotations

import json
import re
import time
from pathlib import Path

NEVER = r"\b(no|never|not|don'?t|do not|without|stop|avoid|hate)\b.*"
# A confirmed rule in plain words that a script can also check: (id, what the rule says, what breaks it).
CHECKS = [
    ("no-emoji", NEVER + r"\bemoji", "[\U0001F300-\U0001FAFF\u2600-\u27BF]", "an emoji"),
    ("no-smiley", NEVER + r"\bsmil", r"(?<!\w)[:;]-?[)(PD|](?!\w)", "a text smiley"),
    ("no-hashtag", NEVER + r"\bhashtag", r"(?<![\w&/])#[A-Za-z]\w*", "a hashtag"),
    ("no-em-dash", NEVER + r"\b(em[- ]?dash|dashes)", "\u2014", "an em dash"),
    ("no-exclamation", NEVER + r"\bexclamation", "!", "an exclamation mark"),
]


def today() -> str:
    return time.strftime("%Y-%m-%d", time.gmtime())


def folder_of(home: Path, user: str) -> Path:
    return Path(home) / "personas" / re.sub(r"[^A-Za-z0-9._-]", "_", user)[:64]


def ensure(home: Path, user: str, name: str) -> Path:
    """The person's folder; a first rule from someone with no saved posts starts one."""
    folder = folder_of(home, user)
    folder.mkdir(parents=True, exist_ok=True)
    if not (folder / "profile.json").exists():
        (folder / "profile.json").write_text(json.dumps({
            "name": name or user, "slack_user": user, "status": "rules only", "consent": "given in Slack",
            "source": "rules they confirmed in Slack", "built": today(), "limits": {}}, indent=1))
    return folder


def changelog(folder: Path, line: str) -> None:
    with open(folder / "CHANGELOG.md", "a") as fh:
        fh.write(f"- {today()}: {line}\n")


def checks_for(rules: list[str]) -> list[dict]:
    out = []
    for rule in rules:
        for rule_id, says, pattern, what in CHECKS:
            if re.search(says, rule, re.I) and rule_id not in [r["id"] for r in out]:
                out.append({"id": rule_id, "pattern": pattern, "flags": "", "severity": "error",
                            "message": f'Found {what}. Their own rule: "{rule}". Remove it.'})
    return out


def write_rules(folder: Path, rules: list[dict]) -> None:
    """rules.md and lint.json always mirror the active rules in the store: no hand edits to drift."""
    (folder / "rules.md").write_text("".join(f"- {r['rule']} (confirmed {r['at'][:10]})\n" for r in rules))
    (folder / "lint.json").write_text(json.dumps({"rules": checks_for([r["rule"] for r in rules])}, indent=1))


def save_contrast(folder: Path, platform: str, thread: str, first: str, final: str, said: list[str]) -> Path:
    """What a machine draft got wrong for this person, in their own words, for the next draft to read."""
    out = folder / "contrast" / re.sub(r"[^a-z0-9_-]", "_", platform.lower())[:32]
    out.mkdir(parents=True, exist_ok=True)
    path = out / f"{today()}-{re.sub(r'[^A-Za-z0-9]', '_', thread)[:40]}.md"
    notes = "\n".join(f"- {s}" for s in said) or "- (no words, only another round)"
    path.write_text(f"--- {today()} · first machine draft, rejected:\n{first.strip()}\n\n"
                    f"What they said:\n{notes}\n\nWhat they approved:\n{final.strip()}\n")
    return path

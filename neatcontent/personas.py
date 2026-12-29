"""Writes to a person's voice folder. Only this code writes there: the agent can read it, never change it.
Rules arrive here only after the person pressed Remember."""
from __future__ import annotations

import json
import re
import time
from pathlib import Path

# "never" close to the thing, in the same clause. A rule we fail to read is still shown to the writer
# in rules.md; a rule we over-read ("no more than one hashtag", "I don't mind emojis") would fail good
# drafts, so when in doubt there is no check.
NEVER = (r"\b(?:no|never|don'?t|do not|doesn'?t|does not|without|stop|avoid|hate|drop|skip|remove)\b"
         r"(?!\s+(?:mind|more than|only|be shy|care))(?:[ \t]+(?!and\b|but\b|or\b)[\w'\u2019-]+){0,3}[ \t]+")
# A confirmed rule in plain words that a script can also check: (id, what the rule says, what breaks it).
CHECKS = [
    ("no-emoji", NEVER + r"emoji", "[\U0001F300-\U0001FAFF\u2600-\u27BF]", "an emoji"),
    ("no-smiley", NEVER + r"smil", r"(?<!\w)[:;]-?[)(PD|](?!\w)", "a text smiley"),
    ("no-hashtag", NEVER + r"hashtag", r"(?<![\w&/])#[A-Za-z]\w*", "a hashtag"),
    ("no-em-dash", NEVER + r"(?:em[- ]?dash|dashes)", "\u2014", "an em dash"),
    ("no-exclamation", NEVER + r"exclamation", "!", "an exclamation mark"),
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


NEGATIONS = re.compile(r"\b(?:no|never|don'?t|do not|doesn'?t|does not|without|stop|avoid|hate|drop|skip|remove|"
                       r"forget|miss|omit|leave out)\b", re.I)


def checks_for(rules: list[str]) -> list[dict]:
    out = []
    for rule in rules:
        for rule_id, says, pattern, what in CHECKS:
            found = re.search(says, rule, re.I)
            if found and len(NEGATIONS.findall(found.group(0))) >= 2:
                continue  # "never post without hashtags" asks for them
            if found and rule_id not in [r["id"] for r in out]:
                out.append({"id": rule_id, "pattern": pattern, "flags": "", "severity": "error",
                            "message": f'Found {what}. Their own rule: "{rule}". Remove it.'})
    return out


def write_rules(folder: Path, rules: list[dict]) -> None:
    """rules.md and lint.json always mirror the active rules in the store: no hand edits to drift."""
    (folder / "rules.md").write_text("".join(
        f"- {' '.join(str(r['rule']).split())} (confirmed {r['at'][:10]})\n" for r in rules))
    (folder / "lint.json").write_text(json.dumps({"rules": checks_for([r["rule"] for r in rules])}, indent=1))


def save_liked(folder: Path, platform: str, thread: str, body: str) -> None:
    """A draft they liked: its angle and shape worked. The next draft sees the latest few."""
    out = folder / "liked" / re.sub(r"[^a-z0-9_-]", "_", platform.lower())[:32]
    out.mkdir(parents=True, exist_ok=True)
    (out / f"{today()}-{re.sub(r'[^A-Za-z0-9]', '_', thread)[:40]}.md").write_text(body.strip() + "\n")


def save_contrast(folder: Path, platform: str, thread: str, first: str, final: str, said: list[str]) -> Path:
    """What a machine draft got wrong for this person, in their own words, for the next draft to read."""
    out = folder / "contrast" / re.sub(r"[^a-z0-9_-]", "_", platform.lower())[:32]
    out.mkdir(parents=True, exist_ok=True)
    path = out / f"{today()}-{re.sub(r'[^A-Za-z0-9]', '_', thread)[:40]}.md"
    notes = "\n".join(f"- {s}" for s in said) or "- (no words, only another round)"
    path.write_text(f"--- {today()} · first machine draft, rejected:\n{first.strip()}\n\n"
                    f"What they said:\n{notes}\n\nWhat they approved:\n{final.strip()}\n")
    return path

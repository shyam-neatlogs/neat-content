"""Rich replies: Claude may write ./out/<n>/reply.json to ask for a decision with buttons, or to
offer a rule to remember.

{
  "choices": [
    {"label": "Blunt", "note": "One line, the uncomfortable truth", "then": "Go with the blunt angle ..."},
    {"label": "Story", "then": "Go with the story angle ..."}
  ],
  "remember": ["I never use emojis"]
}

Up to 5 choices. `then` is what the bot does when the asker clicks (a new round in the same thread).
The file is written by the model, so it is read strictly: only these keys, only these types. It can
not bring Slack blocks of its own: every button and image in a thread is built by our code.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

MAX_CHOICES = 5
MAX_BYTES = 100_000
ACTION = "neatcontent_choice"


def text(value, limit: int) -> str:
    return value.strip()[:limit] if isinstance(value, str) else ""


def rule_text(value) -> str:
    """A rule the person will be asked to confirm: one plain line. Anything that could make Slack show
    something other than what is saved (a link with its own label, a second line) is not offered."""
    if not isinstance(value, str) or re.search(r"[<>\n\r\x00-\x08\x0b-\x1f\x7f]", value.strip()):
        return ""
    return re.sub(r"\s+", " ", value).strip()[:400]


def load(out_dir: Path) -> dict:
    path = out_dir / "reply.json"
    try:
        if path.is_symlink() or not path.is_file() or path.stat().st_size > MAX_BYTES:
            return {}
        doc = json.loads(path.read_text())
    except (OSError, ValueError):
        return {}
    if not isinstance(doc, dict):
        return {}
    choices = []
    for c in (doc.get("choices") if isinstance(doc.get("choices"), list) else [])[:MAX_CHOICES]:
        if isinstance(c, dict) and text(c.get("label"), 70) and text(c.get("then"), 1900):
            choices.append({"label": text(c["label"], 70), "then": text(c["then"], 1900),
                            "note": text(c.get("note"), 300), "image": text(c.get("image"), 200)})
    remember = [rule_text(r) for r in (doc.get("remember") if isinstance(doc.get("remember"), list) else []) if rule_text(r)]
    cleaned = {"question": text(doc.get("question"), 2900), "choices": choices, "remember": remember[:2]}
    hint = doc.get("voice_hint")
    if isinstance(hint, dict):
        cleaned["voice_hint"] = {"style": text(hint.get("style"), 30), "evidence": text(hint.get("evidence"), 180)}
    return cleaned


def short(label: str) -> str:
    """'A · Stacked' -> 'Stacked': the number replaces any letter or number the label starts with."""
    return re.sub(r"^\s*(?:[A-Za-z]|\d+)\s*[·.:)\-]\s*", "", label).strip() or label


def owner_of(block_id: str) -> str:
    """Who may press the buttons of a decision message: the person the options were written for."""
    head, _, owner = str(block_id or "").partition("|")
    return owner if head == ACTION else ""


def message(doc: dict, file_ids: dict[str, str], owner: str = "") -> tuple[str, list[dict]]:
    """Minimal decision message: each option as a numbered image, one row of numbered buttons.
    file_ids maps an image file name to its Slack file id."""
    names = [f"{i} · {short(c['label'])}" for i, c in enumerate(doc["choices"], 1)]
    text = "Pick one: " + "  ".join(names) + ". Or reply with the number."
    blocks: list[dict] = []
    for name, c in zip(names, doc["choices"]):
        fid = file_ids.get(Path(c["image"]).name) if c["image"] else None
        if fid:
            blocks.append({"type": "image", "slack_file": {"id": fid}, "alt_text": name,
                           "title": {"type": "plain_text", "text": name[:2000]}})
    blocks.append({"type": "actions", "block_id": f"{ACTION}|{owner}"[:255], "elements": [
        {"type": "button", "action_id": f"{ACTION}_row_{i}", "text": {"type": "plain_text", "text": name[:75]},
         "value": c["then"]}
        for i, (name, c) in enumerate(zip(names, doc["choices"]))]})
    blocks.append({"type": "context", "elements": [{"type": "mrkdwn", "text": "Or reply with the number, or say what to change."}]})
    return text, blocks[:50]


def images(doc: dict) -> set[str]:
    return {Path(c["image"]).name for c in doc.get("choices", []) if c.get("image")}


def picked(blocks: list[dict], who: str, label: str) -> list[dict]:
    """The decision message after a click: same content, buttons replaced by who picked what."""
    kept = []
    for b in blocks or []:
        if b.get("type") == "actions":
            continue
        b = {k: v for k, v in b.items() if k != "accessory"}
        kept.append(b)
    kept.append({"type": "context", "elements": [{"type": "mrkdwn", "text": f":point_right: {who} picked *{label}*"}]})
    return kept[:50]

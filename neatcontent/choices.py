"""Rich replies: Claude may write ./out/<n>/reply.json to ask for a decision with buttons.

{
  "question": "Which direction should I take?",
  "choices": [
    {"label": "A · Quiet", "image": "a.png", "note": "Soft borders, one accent",
     "then": "Go with A · Quiet and build the full empty state"},
    {"label": "B · Paper", "image": "b.png", "then": "Go with B · Paper ..."}
  ],
  "blocks": [ ...optional extra Slack blocks (alert, table, markdown)... ]
}

Up to 5 choices. `then` is what the bot does when someone clicks (a new round in the same thread).
"""
from __future__ import annotations

import json
import re
from pathlib import Path

MAX_CHOICES = 5
ACTION = "neatcontent_choice"


def load(out_dir: Path) -> dict:
    path = out_dir / "reply.json"
    try:
        doc = json.loads(path.read_text())
    except (OSError, ValueError):
        return {}
    if not isinstance(doc, dict):
        return {}
    choices = []
    for c in (doc.get("choices") or [])[:MAX_CHOICES]:
        if isinstance(c, dict) and c.get("label") and c.get("then"):
            choices.append({"label": str(c["label"])[:70], "then": str(c["then"])[:1900],
                            "note": str(c.get("note", ""))[:300], "image": str(c.get("image", ""))})
    blocks = doc.get("blocks") if isinstance(doc.get("blocks"), list) else []
    remember = [str(r).strip()[:400] for r in doc.get("remember") or [] if str(r).strip()] \
        if isinstance(doc.get("remember"), list) else []
    return {"question": str(doc.get("question", ""))[:2900], "choices": choices, "blocks": blocks[:20],
            "remember": remember[:2]}


def short(label: str) -> str:
    """'A · Stacked' -> 'Stacked': the number replaces any letter or number the label starts with."""
    return re.sub(r"^\s*(?:[A-Za-z]|\d+)\s*[·.:)\-]\s*", "", label).strip() or label


def message(doc: dict, file_ids: dict[str, str]) -> tuple[str, list[dict]]:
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
    blocks.append({"type": "actions", "elements": [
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

"""Rich replies: Claude may write ./out/<n>/reply.json to ask for a decision with buttons, or to
offer a rule to remember.

{
  "choices": [
    {"label": "Blunt", "note": "One line, the uncomfortable truth", "then": "Go with the blunt angle ..."},
    {"label": "Story", "then": "Go with the story angle ..."}
  ],
  "remember": ["I never use emojis"]
}

or, when more than one thing is open before anything can be made:

{"questions": [{"question": "Where will it be posted?", "options": ["LinkedIn, wide", "Reels, tall"]}]}

Up to 5 choices, or up to 3 questions with 2 to 4 answers each, the recommended one first. `then` is what the bot does when the asker clicks (a new round in the same thread).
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
PICK, GO = "neatcontent_ask_pick", "neatcontent_ask_go"
ASKS = r"^neatcontent_ask_"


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
    cleaned["questions"] = questions(doc.get("questions"))
    return cleaned


def questions(value) -> list[dict]:
    out = []
    for q in (value if isinstance(value, list) else [])[:3]:
        if isinstance(q, dict) and text(q.get("question"), 200) and isinstance(q.get("options"), list):
            options = list(dict.fromkeys(text(o, 74) for o in q["options"] if text(o, 74)))[:4]
            if len(options) > 1:
                out.append({"question": text(q["question"], 200), "options": options})
    return out


def ask(found: list[dict], owner: str) -> tuple[str, list[dict]]:
    """All open questions in one message, the recommended answers already chosen: one press is enough."""
    plain = lambda t: {"type": "plain_text", "text": t, "emoji": True}
    blocks = []
    for i, q in enumerate(found):
        options = [{"text": plain(o), "value": str(n)} for n, o in enumerate(q["options"])]
        blocks += [{"type": "section", "text": plain(q["question"])},
                   {"type": "actions", "block_id": f"{PICK}|{i}", "elements": [{"type": "radio_buttons", "action_id": f"{PICK}_{i}", "options": options, "initial_option": options[0]}]}]
    blocks += [{"type": "actions", "block_id": f"{GO}|{owner}"[:255], "elements": [{"type": "button", "style": "primary", "action_id": GO, "text": plain("Go on"), "value": owner}]},
               {"type": "context", "elements": [plain("Or just answer here in your own words.")]}]
    return " ".join(q["question"] for q in found), blocks


def answers(body: dict) -> list[tuple[str, str]]:
    """What is chosen in a question message when they press Go on. The questions come from the message we sent."""
    values = (body.get("state") or {}).get("values") or {}
    asked, out = "", []
    for b in (body.get("message") or {}).get("blocks") or []:
        if b.get("type") == "section":
            asked = (b.get("text") or {}).get("text", "")
        elif str(b.get("block_id", "")).startswith(PICK + "|"):
            radio = b["elements"][0]
            chosen = ((values.get(b["block_id"]) or {}).get(radio["action_id"]) or {}).get("selected_option") or radio["initial_option"]
            out.append((asked, chosen["text"]["text"]))
    return out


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

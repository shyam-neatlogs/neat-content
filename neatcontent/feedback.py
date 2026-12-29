"""The buttons under a draft and what each press does. Slack block shapes live here; the Bot calls in."""
from __future__ import annotations

import json

APPROVE, REVISE, BAD = "neatcontent_fb_approve", "neatcontent_fb_revise", "neatcontent_fb_bad"
WHY = "neatcontent_why_"
RULE_SAVE, RULE_SKIP, RULE_UNDO = "neatcontent_rule_save", "neatcontent_rule_skip", "neatcontent_rule_undo"
PATTERN = r"^neatcontent_(fb|why|rule)_"

ASK_CHANGE = "What should change? Reply here in the thread and I'll redo it."
ASK_WHY = "What's off? Pick one, or tell me in your own words."
# What the person sees on the button -> what the next round is told.
REASONS = [
    ("Doesn't sound like me", "It does not sound like me. Read my real posts again and rewrite it the way I would say it."),
    ("Wrong or made-up facts", "Something in it is wrong or made up. Keep only what the thread or the company facts "
                               "support, and tell me the one detail you need from me."),
    ("Too long", "It is too long. Cut it hard and keep only the one point."),
    ("Too salesy", "It reads like an ad. Rewrite it with no selling; mention the product once at most."),
]


def button(action_id: str, label: str, value: str, style: str = "") -> dict:
    out = {"type": "button", "action_id": action_id, "text": {"type": "plain_text", "text": label}, "value": value[:1900]}
    if style:
        out["style"] = style
    return out


def note(text: str) -> dict:
    return {"type": "context", "elements": [{"type": "mrkdwn", "text": text[:2900]}]}


def draft_buttons(job_key: str) -> list[dict]:
    return [{"type": "actions", "elements": [button(APPROVE, "Approve", job_key, "primary"),
                                             button(REVISE, "Revise", job_key), button(BAD, "Not right", job_key)]}]


def why_blocks(job_key: str) -> list[dict]:
    return [{"type": "section", "text": {"type": "mrkdwn", "text": ASK_WHY}},
            {"type": "actions", "elements": [button(f"{WHY}{i}", label, job_key) for i, (label, _) in enumerate(REASONS)]}]


def remember_blocks(user: str, rule: str) -> list[dict]:
    value = json.dumps({"u": user, "r": rule[:400]})
    return [{"type": "section", "text": {"type": "mrkdwn", "text": f"Remember this for next time?\n>{rule[:400]}"}},
            {"type": "actions", "elements": [button(RULE_SAVE, "Remember", value, "primary"), button(RULE_SKIP, "No", value)]}]


def saved_blocks(name: str, rule: str, rule_id: int) -> list[dict]:
    return [{"type": "section", "text": {"type": "mrkdwn", "text": f":white_check_mark: Saved for {name}:\n>{rule}"}},
            {"type": "actions", "elements": [button(RULE_UNDO, "Undo", str(rule_id))]}]


def without_buttons(blocks: list[dict], line: str) -> list[dict]:
    """The same message after a press: buttons replaced by one line saying what happened."""
    kept = [b for b in blocks or [] if b.get("type") not in ("actions", "context_actions")]
    return (kept + [note(line)])[:50]

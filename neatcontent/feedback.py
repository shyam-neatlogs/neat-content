"""The buttons under a draft and what each press does. Slack block shapes live here; the Bot calls in."""
from __future__ import annotations

import re

APPROVE, LIKE, BAD = "neatcontent_fb_approve", "neatcontent_fb_like", "neatcontent_fb_bad"
REVISE = "neatcontent_fb_revise"  # opens a box to type in
VIEW = "neatcontent_feedback_box"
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


FILM_REASONS = [
    ("Weak story", "The story of the film does not work. Keep the subject and write a stronger one: a clearer problem in the first "
                   "second, a real turn, and an honest ending. Only keep a joke if it helps. Write the whole new plan."),
    ("Looks wrong", "The film does not look right. Keep the story and the words, and change what we see: places, light, framing, action."),
    ("Voice or sound is off", "The words or the sound are off. Keep the pictures word for word, and rewrite the lines, how they are said, the "
                              "sounds and the music."),
    ("Too long", "The film is too long. Cut it by a third and keep the best shots word for word."),
]


def reasons_for(value: str) -> list[tuple[str, str]]:
    return FILM_REASONS if owner_and_job(value)[1].startswith("film:") else REASONS


def button(action_id: str, label: str, value: str, style: str = "") -> dict:
    out = {"type": "button", "action_id": action_id, "text": {"type": "plain_text", "text": label}, "value": value[:1900]}
    if style:
        out["style"] = style
    return out


def note(text: str) -> dict:
    return {"type": "context", "elements": [{"type": "mrkdwn", "text": text[:2900]}]}


def draft_value(owner: str, job_key: str) -> str:
    """What every button under a draft carries: whose draft it is, and which one."""
    return f"{owner}|{job_key}"


def owner_and_job(value: str) -> tuple[str, str]:
    owner, _, job_key = str(value or "").partition("|")
    return owner, job_key


def said(ask: str) -> str:
    """What the person said in a round, for the record. A button press is kept as its label: the
    instruction we attach to it is ours, not theirs."""
    pressed = re.match(r"\((picked [^)]*|feedback on the last draft: [^)]*)\)", ask or "")
    return f"({pressed.group(1)})" if pressed else (ask or "")[:500]


def draft_buttons(value: str, more: list | tuple = ()) -> list[dict]:
    return [{"type": "actions", "elements": [button(APPROVE, "Approve", value, "primary"), button(LIKE, "👍 Like", value),
                                             button(BAD, "👎 Dislike", value), button(REVISE, "Give feedback", value), *more]}]


def why_blocks(job_key: str) -> list[dict]:
    return [{"type": "section", "text": {"type": "mrkdwn", "text": ASK_WHY}},
            {"type": "actions", "elements": [button(f"{WHY}{i}", label, job_key) for i, (label, _) in enumerate(reasons_for(job_key))]
             + [button(REVISE, "Something else", job_key)]}]


def liked(blocks: list[dict]) -> list[dict]:
    """The same message once it is liked: a line saying so, and the other buttons stay."""
    out = []
    for b in blocks or []:
        if b.get("type") == "actions":
            out.append(note("👍 You liked this one."))
            b = {**b, "elements": [e for e in b["elements"] if e.get("action_id") not in (LIKE, BAD)]}
        out.append(b)
    return out[:50]


def box(channel: str, thread: str, value: str, title: str = "Give feedback") -> dict:
    """The window where someone types what should change. It carries where to answer and whose draft it is."""
    return {"type": "modal", "callback_id": VIEW, "private_metadata": "\n".join([channel, thread, value])[:2900],
            "title": {"type": "plain_text", "text": title}, "submit": {"type": "plain_text", "text": "Send feedback"},
            "close": {"type": "plain_text", "text": "Cancel"},
            "blocks": [{"type": "input", "block_id": "words", "label": {"type": "plain_text", "text": "What should change?"},
                        "element": {"type": "plain_text_input", "action_id": "words", "multiline": True, "max_length": 2000,
                                    "focus_on_load": True,
                                    "placeholder": {"type": "plain_text", "text": "Shorter. Open with the number. Drop the last line."}}}]}


def remember_blocks(rule_id: int, rule: str) -> list[dict]:
    """The question about a rule waiting in the store. The buttons carry only its number: whose rule
    it is and what it says are read from the store when someone presses."""
    value = str(rule_id)
    return [{"type": "section", "text": {"type": "plain_text", "emoji": False,
                                          "text": f"Remember this for next time?\n\u201c{rule[:400]}\u201d"}},
            {"type": "actions", "elements": [button(RULE_SAVE, "Remember", value, "primary"), button(RULE_SKIP, "No", value)]}]


def saved_blocks(name: str, rule: str, rule_id: int) -> list[dict]:
    return [{"type": "section", "text": {"type": "plain_text", "emoji": True,
                                          "text": f":white_check_mark: Saved for {name}:\n\u201c{rule}\u201d"[:2900]}},
            {"type": "actions", "elements": [button(RULE_UNDO, "Undo", str(rule_id))]}]


def without_buttons(blocks: list[dict], line: str) -> list[dict]:
    """The same message after a press: buttons replaced by one line saying what happened."""
    kept = [b for b in blocks or [] if b.get("type") not in ("actions", "context_actions")]
    return (kept + [note(line)])[:50]

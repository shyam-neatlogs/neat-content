"""Pilot for owner-reviewed work context and learning from revisions.

Use the existing Slack ID and store. Only confirmed, scoped entries cross the
boundary into the writer's read-only persona directory.
"""

from __future__ import annotations

import json
import logging
import os
import re
import time

from . import choices, feedback, jobs, personas

log = logging.getLogger(__name__)
PREFIX = "neatcontent_learn_"
ACCEPT, DECLINE, REVERT = (PREFIX + name for name in ("accept", "decline", "revert"))
PLATFORMS = ("x", "linkedin", "blog")
KINDS = ("orig", "reply", "quote")
SCHEMA = """
create table if not exists writing_turns (
 id integer primary key, user text, channel text, thread text, job text,
 parent text, format text, complete integer, suggestion text,
 unique(user,channel,thread,job));
create table if not exists edit_patterns (
 user text, channel text, thread text, platform text, format text, habit text,
 primary key(user,channel,thread,platform,format,habit));
create table if not exists voice_reviews (
 id integer primary key autoincrement, user text, source text, created real,
 payload text, status text, unique(user,source));
"""
HELP = (
    "Tell me more about you in a DM, one line at a time, only what is safe to share:\n"
    "\u2022 My audience: who you write for\n"
    "\u2022 My expertise: topics you know\n"
    "\u2022 My perspective: a belief in your own words\n"
    "\u2022 My work: what I do | one sentence in my own words, when you have no posts yet\n"
    "I show you exactly what I would save before I save it. My voice lists it."
)


def enabled():
    return os.environ.get("NEATCONTENT_ENGINE") == "1"


def init(store):
    from . import briefs, outcomes, suggestions

    store.run(lambda db: db.executescript(SCHEMA + outcomes.SCHEMA + suggestions.SCHEMA + briefs.SCHEMA))
    store.add_column("stories", "detected", "integer default 0")
    store.add_column("stories", "audience", "text default 'topics'")
    store.add_column("voice_reviews", "accepted", "real")


def validate_background(*values):
    if not all(
        isinstance(s, str) and s.strip() and len(s) <= 300 and choices.rule_text(s) == s.strip() for s in values
    ):
        raise ValueError("Give a topic and your own sentence, one line each, up to 300 characters each.")
    if re.search(r"(?i)https?://|\b(?:api[_ -]?key|password|bearer|token)\b|[\w.+-]+@[\w.-]+\.", " ".join(values)):
        raise ValueError("Remove links, email addresses and credentials. Use a short public-safe summary.")


def work_entry(work, example):
    validate_background(work, example)
    return {"work": work.strip(), "example": example.strip()}


def label(item):
    if "dimension" in item:
        return f"Your {item['dimension']}: {item['value']}"
    if "work" in item:
        return f"Your work: {item['work']}\nIn your words: {item['example']}"
    where = {"x": "X", "linkedin": "LinkedIn", "blog": "blog"}.get(item["platform"], item["platform"])
    what = {"orig": "posts", "reply": "replies", "quote": "quote posts"}.get(item["kind"], item["kind"])
    return f"\u201c{item['style']}\u201d in your {where} {what}"


def actions(user, ident, saved=False):
    value = f"{user}|{ident}"
    buttons = (
        [feedback.button(REVERT, "Undo", value)]
        if saved
        else [feedback.button(ACCEPT, "Remember", value, "primary"), feedback.button(DECLINE, "Skip", value)]
    )
    return {"type": "actions", "elements": buttons}


def current_memory(rows):
    """Most recently accepted opening wins for each format. Keep older choices for undo."""
    result = []
    opening = set()
    audience_saved = False
    for item in rows:
        if item.get("dimension") == "audience":
            if audience_saved:
                continue
            audience_saved = True
        key = (item.get("platform"), item.get("kind"))
        if item.get("style") in ("Lead with the failure", "Open with a question", STATEMENT):
            if key in opening:
                continue
            opening.add(key)
        result.append(item)
    return result


def propose(bot, user, item, source, why=""):
    from .learn import section

    source = str(source)
    with bot.lock:
        if "style" in item:
            active = current_memory([entry for _, entry in entries(bot, user)])
            if item in active:
                return
            if len(current_memory([item, *active])) == len(active):
                why += "\nThis will replace your current opening preference for this format. Undo restores it."
        ident = bot.store.run(
            lambda db: db.execute(
                "insert or ignore into voice_reviews(user,source,created,payload,status) values(?,?,?,?, 'pending') returning id",
                (user, source, time.time(), json.dumps(item)),
            ).fetchone()
        )
    if not ident:
        return
    text = (why + "\n" if why else "") + "Shall I remember this for your next drafts?\n" + label(item)
    try:
        bot.client.chat_postMessage(
            channel=user, text="Shall I remember this for your next drafts?", blocks=[section(text), actions(user, ident[0])]
        )
    except Exception:
        bot.store.run(
            lambda db: db.execute("delete from voice_reviews where id=? and status='pending'", (ident[0],))
        )
        raise


def entries(bot, user):
    rows = bot.store.rows(
        "select id,payload from voice_reviews where user=? and status='saved' order by coalesce(accepted,created) desc,id desc",
        user,
    )
    return [(r["id"], json.loads(r["payload"])) for r in rows]


def decide(bot, user, action, ident, name):
    """Run under the same lock as forget. Stale buttons cannot restore deleted memory."""
    if not ident.isdigit() or len(ident) > 18:
        return None
    with bot.lock:
        rows = bot.store.rows("select * from voice_reviews where id=? and user=?", ident, user)
        expected = "saved" if action == REVERT else "pending"
        if not rows or rows[0]["status"] != expected:
            return None
        row = rows[0]
        keep = action == ACCEPT and time.time() - row["created"] < 7 * 86400
        if keep or action == REVERT:
            folder = personas.ensure(bot.home, user, name)
            memory = [entry for i, entry in entries(bot, user) if i != row["id"]]
            if keep:
                memory.insert(0, json.loads(row["payload"]))
            profile = folder / "profile.json"
            data = json.loads(profile.read_text())
            if data.get("status") in ("rules only", "starter"):
                data["status"] = "starter" if memory else "rules only"
                data["source"] = "reviewed work and preferences" if memory else "rules they confirmed in Slack"
                profile.write_text(json.dumps(data, indent=1))
            tmp = folder / ".reviewed.tmp"
            tmp.write_text(json.dumps(current_memory(memory), ensure_ascii=False))
            tmp.replace(folder / "reviewed.json")
        bot.store.run(
            lambda db: db.execute(
                "update voice_reviews set status=?, payload=?,accepted=? where id=?",
                (
                    "saved" if keep else "removed",
                    row["payload"] if keep else "",
                    time.time() if keep else None,
                    row["id"],
                ),
            )
        )
        return keep


def on_message(bot, user, channel, ts, text):
    from .learn import section

    match = re.fullmatch(r"my work\s*:\s*(.*)", text, re.IGNORECASE | re.DOTALL)
    context = re.fullmatch(r"my (audience|expertise|perspective)\s*:\s*(.*)", text, re.IGNORECASE | re.DOTALL)
    page = re.fullmatch(r"my voice(?: +([1-9][0-9]{0,5}))?", text, re.IGNORECASE)
    if not match and not context and not page:
        return False
    if not channel.startswith("D") and channel != "CLI":
        bot.whisper(channel, "", user, "Please DM me for private voice setup.")
    elif context:
        dimension, value = context[1].lower(), context[2].strip()
        try:
            validate_background(value)
        except ValueError:
            bot.client.chat_postMessage(
                channel=user, text="Give one short public-safe line. Leave out links, contacts and credentials."
            )
        else:
            propose(bot, user, {"dimension": dimension, "value": value}, f"context:{channel}:{ts}")
    elif match:
        work, _, example = match[1].partition("|")
        try:
            item = work_entry(work.strip(), example.strip())
        except ValueError as error:
            bot.client.chat_postMessage(channel=user, text=f"{error} {HELP}")
        else:
            propose(bot, user, item, f"work:{channel}:{ts}")
    else:
        saved = entries(bot, user)
        number = int(page[1] or "1")
        offset = (number - 1) * 8
        more = f" Send my voice {number + 1} to see older updates." if len(saved) > offset + 8 else ""
        bot.client.chat_postMessage(channel=user, text=(f"I remember {len(saved)} thing{'s' if len(saved) > 1 else ''} about how you write, below.{more}" if saved else
                                                        "I write from your own posts and have nothing more saved yet. When you approve a draft you changed, I ask here if I should remember the change.")
                                    + "\n\n" + HELP)
        for ident, item in saved[offset : offset + 8]:
            bot.client.chat_postMessage(
                channel=user, text="Saved voice update", blocks=[section(label(item)), actions(user, ident, True)]
            )
    return True


NEW = re.compile(
    r"^(?:new|another|separate|different) (?:x |linkedin |blog )?(?:post|thread|topic|draft|article)\b",
    re.IGNORECASE,
)
ONCE = re.compile(
    r"\b(?:just (?:for )?(?:now|today|here)|this (?:one|time|post|draft|version)|only here|for now|once)\b",
    re.IGNORECASE,
)
# Editorial intent is scoped to the author's correction. No verbatim draft or opinion
# is promoted from a discussion. These labels are proposals until the owner accepts.
INTENTS = {
    "detail": (
        "Preserve the concrete verification step and what would make it fail",
        r"(?:keep|preserve|include|show|retain|add) (?:the )?(?:technical detail|technical specifics|verification step|actual check|exact test)",
    ),
    "education": (
        "Teach the reader without product promotion",
        r"(?:remove|drop|skip|cut|avoid|lose) (?:the )?(?:product pitch|product plug|sales pitch|product promotion|pitch|promo)",
    ),
    "tradeoff": (
        "Explain the tradeoff behind a decision, including what was given up",
        r"(?:show|explain|include|keep|name) (?:the )?trade[- ]?offs?",
    ),
    "example": (
        "Ground the point in a concrete example before generalizing",
        r"(?:use|show|give|include|add) (?:me )?(?:an? |the )?(?:concrete|specific|real|worked) example",
    ),
    "uncertainty": (
        "State the limits of the evidence and preserve uncertainty",
        r"(?:keep|include|explain|preserve) (?:the )?(?:caveats?|limitations?|uncertainty|qualifications?)",
    ),
    "reader": (
        "Explain the consequence for the reader and what they can do next",
        r"(?:show|tell|explain) (?:me )?(?:what (?:this|it) means for (?:the )?reader|why (?:the )?reader should care)",
    ),
}
REQUEST = re.compile(r"^(?:please |can you |could you |i prefer (?:to )?|i want (?:you )?to )?", re.IGNORECASE)


# Only suggest writing preferences, never turn arbitrary user text into a standing instruction.
STYLE = [
    (r"(?:lead|start|open) with (?:the )?(?:failure|bug|problem|what broke)", "Lead with the failure"),
    (r"(?:no|drop|remove|skip|avoid|never use) hashtags?", "Avoid hashtags"),
    (r"(?:no|drop|remove|skip|avoid|never use) emojis?", "Avoid emoji"),
    (r"(?:less corporate|less salesy|drop the hype|avoid hype)", "Use plain language and avoid hype"),
    (r"(?:shorter|keep it short|use shorter sentences)", "Prefer shorter sentences"),
    (r"(?:use |write in )?lowercase", "Prefer lowercase"),
    (r"(?:use |write in )?first person", "Prefer first person"),
    (r"(?:start|open|lead) with (?:a |the )?question", "Open with a question"),
]


def style(text):
    if ONCE.search(text):
        return ""
    clean = re.sub(
        r"^(?:please |i (?:always |usually )?(?:prefer |want )?)", "", text.strip(), flags=re.IGNORECASE
    )
    for pattern, suggestion in STYLE:
        if re.fullmatch(pattern + r"[.! ]*", clean, re.IGNORECASE):
            return suggestion
    return ""


HINTS = {
    key: label
    for key, (_, label) in zip(
        ("failure", "no_hashtags", "no_emoji", "plain", "short", "lowercase", "first_person", "question"),
        STYLE,
        strict=True,
    )
}


def infer(ask, hint):
    if re.match(
        r"^(?:actually|scratch that|undo|on second thought|ignore (?:my|that|the) (?:last|previous))\b",
        ask,
        re.IGNORECASE,
    ):
        return "reset"
    if ONCE.search(ask):
        return ""
    correction = REQUEST.sub("", ask.strip().lower(), count=1)
    for lesson, pattern in INTENTS.values():
        if re.match(pattern + r"\b", correction):
            return lesson
    direct = style(ask)
    if direct or not isinstance(hint, dict):
        return direct
    evidence = hint.get("evidence")
    if not isinstance(evidence, str) or len(evidence.strip()) < 6 or evidence not in ask:
        return ""
    code = str(hint.get("style"))
    if code in INTENTS:
        if re.search(r"\b(?:don['’]t|ignore|except|without|unless|skip|do not)\b", correction):
            return ""
        # Only infer a less literal paraphrase from a direct editorial request.
        if re.match(
            r"^(?:keep|preserve|include|show|retain|add|explain|cut|remove|drop|give|avoid|use)\b", correction
        ):
            return INTENTS[code][0]
        return ""
    return HINTS.get(code, "")


def record(bot, job, key, result, complete=True, hint=None):
    """Keep ancestry across complete rewrites and turns that only clarify the brief."""
    ask = jobs.clean_ask(job.text)
    scope = (job.user, job.channel, job.thread)
    prev = bot.store.rows(
        "select job,format from writing_turns where user=? and channel=? and thread=? order by id desc limit 1",
        *scope,
    )
    parent = prev[0]["job"] if prev and not NEW.match(ask) else ""
    suggestion = infer(ask, hint)
    if (
        parent
        and not suggestion
        and bot.store.rows(
            "select 1 from events where user=? and channel=? and thread=? and job=? and verdict='approve'",
            *scope,
            parent,
        )
    ):
        parent = ""
    if job.ref:
        links = bot.store.rows("select parent_key from mcp_jobs where id=? and user=?", job.ref, job.user)
        if links:
            parent = links[0]["parent_key"] or ""
    kind = prev[0]["format"] if parent and prev else "orig"
    if job.writing_format:
        kind = job.writing_format
    elif not parent:
        if re.search(r"\b(?:reply|comment)\b", ask, re.IGNORECASE):
            kind = "reply"
        elif re.search(r"\bquote\b", ask, re.IGNORECASE):
            kind = "quote"
    bot.store.run(
        lambda db: db.execute(
            "insert or ignore into writing_turns(user,channel,thread,job,parent,format,complete,suggestion) "
            "values(?,?,?,?,?,?,?,?)",
            (*scope, key, parent, kind, int(complete and result.ok), suggestion),
        )
    )


STATEMENT = "Prefer a statement over a question in the first line"


def measure(bot, user, channel, thread, platform, kind, before, after):
    """Record the direction of an edit once per thread. Never store prose here."""

    def question(t):
        return bool(re.match(r"^[^.!?\n]*\?", t.strip()))

    if question(before) and not question(after):
        habit = STATEMENT
    elif len(before.split()) >= 30 and len(after.split()) <= len(before.split()) * 0.6:
        habit = "Prefer shorter drafts with one central idea"
    else:
        return
    with bot.lock:
        scope = (user, channel, thread, platform, kind, habit)
        bot.store.run(lambda db: db.execute("insert or ignore into edit_patterns values(?,?,?,?,?,?)", scope))
        n = bot.store.rows(
            "select count(*) n from edit_patterns where user=? and platform=? and format=? and habit=?",
            user,
            platform,
            kind,
            habit,
        )[0]["n"]
        if n < 2:
            return
        source = f"pattern:{platform}:{kind}:{habit}"
        item = {"platform": platform, "kind": kind, "style": habit}
        why = f"Your approved edits showed this change in {n} separate threads. Is it a preference?"
    propose(bot, user, item, source, why)


def review(bot, user, channel, thread, key):
    scope = (user, channel, thread)
    rows = bot.store.rows("select * from writing_turns where user=? and channel=? and thread=?", *scope)
    turns = {row["job"]: row for row in rows}
    chain = []
    cursor = key
    while cursor:
        turn = turns.pop(cursor, None)
        if not turn or not turn["complete"]:
            return
        chain.insert(0, turn)
        cursor = turn["parent"]
    if len(chain) < 2:
        return
    saved = bot.store.drafts(*scope)
    drafts = {(d["job"], d["platform"]): d["body"] for d in saved}
    asks = {d["job"]: d["ask"] for d in saved}
    for platform in PLATFORMS:
        if (key, platform) not in drafts:
            continue
        versions = [(i, drafts[t["job"], platform]) for i, t in enumerate(chain) if (t["job"], platform) in drafts]
        if len(versions) < 2 or versions[0][1].strip() == versions[-1][1].strip():
            continue
        edits = chain[versions[0][0] + 1 :]
        # A clarification inherits the next draft's platform. A revision of X
        # never supplies a rule for LinkedIn, even in the same Slack thread.
        lessons = []
        target = False
        for turn in reversed(edits):
            changed = [p for p in PLATFORMS if (turn["job"], p) in drafts]
            if changed:
                target = changed == [platform]
            if turn["suggestion"] == "reset":
                break
            if target and turn["suggestion"] and turn["suggestion"] not in lessons:
                lessons.insert(0, turn["suggestion"])
        if not lessons:
            # A revision of another platform, a retraction, a one-off instruction
            # or a missing turn is not evidence for an inferred preference.
            if all(
                t["job"] in asks
                and not ONCE.search(asks[t["job"]])
                and not t["suggestion"]
                and [p for p in PLATFORMS if (t["job"], p) in drafts] == [platform]
                for t in edits
            ):
                measure(bot, user, channel, thread, platform, chain[-1]["format"], versions[0][1], versions[-1][1])
            continue
        counts = " → ".join(str(len(text.split())) for _, text in versions[-8:])
        times = {1: "once", 2: "twice"}.get(len(edits), f"{len(edits)} times")
        why = f"You changed this draft {times} (words: {counts})."
        for lesson in lessons[-2:]:
            item = {"platform": platform, "kind": chain[-1]["format"], "style": lesson}
            # One review per author, thread, style and format. Count reviewed
            # evidence only, never the number of times a button was clicked.
            marker = json.dumps([platform, chain[-1]["format"], lesson], separators=(",", ":"))
            source = f"edit:{marker}:{channel}:{thread}"
            prior = bot.store.rows(
                "select count(*) n from voice_reviews where user=? and instr(source,?)=1 and source!=?",
                user,
                f"edit:{marker}:",
                source,
            )[0]["n"]
            reason = why + (f" You asked for this in {prior + 1} separate threads." if prior else "")
            propose(bot, user, item, source, reason)

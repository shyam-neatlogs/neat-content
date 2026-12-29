"""Author-reported snapshots. Never fetch a URL or infer voice from popularity."""

from __future__ import annotations

import re
import statistics

from .engine import KINDS

SCHEMA = """
create table if not exists post_outcomes (
 user text, platform text, post_id text, kind text, window text, impressions integer, useful integer,
 primary key(user,platform,post_id,window));
"""
WINDOW = {"type": "string", "enum": ["24h", "7d"]}
KIND = {"type": "string", "enum": list(KINDS)}
PLATFORM = {"type": "string", "enum": ["x", "linkedin"]}
COUNT = {"type": "integer", "minimum": 0, "maximum": 10**10}


def tool(name, description, **fields):
    return {
        "name": name,
        "description": description,
        "inputSchema": {
            "type": "object",
            "required": list(fields),
            "additionalProperties": False,
            "properties": fields,
        },
    }


TOOLS = [
    tool(
        "record_outcome",
        "Record a manual snapshot for one of your own posts. Count substantive outside "
        "questions, examples and corrections only. Replaces that post's snapshot for this time window.",
        url={"type": "string"},
        window=WINDOW,
        kind=KIND,
        impressions=COUNT,
        useful_replies=COUNT,
    ),
    tool(
        "content_sweep",
        "Your discussion results for one format, platform and time window. No raw posts.",
        platform=PLATFORM,
        window=WINDOW,
        kind=KIND,
    ),
]

X = re.compile(r"(?:https?://)?(?:www\.|mobile\.)?(?:twitter|x)\.com/\w+/status/(?P<id>\d{1,25})/?(?:\?.*)?")
LI = re.compile(
    r"(?:https?://)?(?:\w{2,3}\.)?linkedin\.com/(?:feed/update/urn:li:(?P<a>activity|share|ugcPost):|posts/[\w%-]+-(?P<b>activity|share|ugcPost)-)"
    r"(?P<id>\d{1,25})(?:-[\w-]+)?/?(?:\?.*)?"
)


def call(store, user, name, args):
    schema = next(t["inputSchema"] for t in TOOLS if t["name"] == name)
    if set(args) != set(schema["required"]):
        raise ValueError("Supply only the requested fields.")
    for key, spec in schema["properties"].items():
        value = args[key]
        if "enum" in spec and value not in spec["enum"]:
            raise ValueError(f"Unknown {key}.")
        if spec["type"] == "integer" and (type(value) is not int or not 0 <= value <= COUNT["maximum"]):
            raise ValueError(f"Invalid {key}.")
    kind, window = args["kind"], args["window"]
    if name == "record_outcome":
        url = args["url"]
        if not isinstance(url, str) or len(url) > 500:
            raise ValueError("Expected one post URL.")
        match = X.fullmatch(url) or LI.fullmatch(url)
        if not match:
            raise ValueError("Use the link of one X or LinkedIn post.")
        platform = "x" if match.re is X else "linkedin"
        store.run(
            lambda db: db.execute(
                "insert or replace into post_outcomes values(?,?,?,?,?,?,?)",
                (user, platform, match["id"], kind, window, args["impressions"], args["useful_replies"]),
            )
        )
        return {"recorded": True, "platform": platform, "window": window}
    posts = store.rows(
        "select impressions,useful from post_outcomes where user=? and platform=? and kind=? and window=?",
        user,
        args["platform"],
        kind,
        window,
    )
    rates = [1000 * p["useful"] / p["impressions"] for p in posts if p["impressions"]]
    return {
        "post_count": len(posts),
        "comparable": len(rates),
        "enough_history": len(rates) >= 5,
        "median_useful_per_1000": round(statistics.median(rates), 2) if rates else None,
    }

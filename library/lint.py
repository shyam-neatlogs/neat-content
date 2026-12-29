#!/usr/bin/env python3
"""lint: check a draft against the company rules, the platform's limits and the person's own rules.

  lint --platform x|linkedin|blog FILE...

Posts in one file are separated by a line holding only ---. Prints one line per finding and exits 1
when any is an error (errors must be fixed; warnings are judgement calls).
Rules: $NEATCONTENT_PACK/lint.json, plus $NEATCONTENT_PERSONA/lint.json for the person who asked.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path

URL = re.compile(r"https?://\S+")
# Habits measured on a person's real posts (stats.json). One that is rare for them is flagged in a draft.
RARE_BELOW = 20
HABITS = [("emoji_pct", re.compile("[\U0001F300-\U0001FAFF\u2600-\u27BF]"), "an emoji"),
          ("text_smiley_pct", re.compile(r"(?<!\w)[:;]-?[)(PD|](?!\w)"), "a text smiley"),
          ("hashtag_pct", re.compile(r"(?<![\w&/])#[A-Za-z]\w*"), "a hashtag"),
          ("em_dash_pct", re.compile("\u2014"), "an em dash")]
FLAGS = {"i": re.I, "m": re.M, "s": re.S}


def load(path: Path) -> dict:
    try:
        data = json.loads(Path(path).read_text())
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def split_posts(text: str) -> list[str]:
    posts = [p.strip() for p in re.split(r"(?m)^\s*---\s*$", text)]
    return [p for p in posts if p]


def length(post: str) -> int:
    """Characters as the platforms count them: a link is 23 whatever its length."""
    return len(URL.sub("x" * 23, post))


def compiled(rule: dict):
    flags = 0
    for letter in rule.get("flags") or "":
        flags |= FLAGS.get(letter, 0)
    return re.compile(rule["pattern"], flags)


def check(text: str, platform: str, rules: dict, person: dict | None = None) -> list[dict]:
    person = person or {}
    spec = (rules.get("platforms") or {}).get(platform) or {}
    limit = ((person.get("limits") or {}).get(platform) or {}).get("max_chars") or spec.get("max_chars")
    active = ((rules.get("all") or {}).get("rules") or []) + (spec.get("rules") or []) + (person.get("rules") or [])
    found = []
    stats = person.get("stats") or {}
    for n, post in enumerate(split_posts(text), 1):
        for key, pattern, what in HABITS:
            hit = pattern.search(post)
            if hit and key in stats and stats[key] < RARE_BELOW:
                found.append({"severity": "warn", "id": "rare-for-them", "post": n, "match": hit.group(0),
                              "message": f"Only {stats[key]}% of their real posts here have {what}. Take it out; "
                                         "a habit this rare in every draft reads as parody."})
        if limit and length(post) > limit:
            found.append({"severity": "error", "id": "too-long", "post": n, "match": "",
                          "message": f"{length(post)} characters; the limit here is {limit}. Cut it or split it."})
        for rule in active:
            try:
                hit = compiled(rule).search(post)
            except re.error:
                continue  # one bad rule must not hide the others
            if hit:
                found.append({"severity": rule.get("severity", "warn"), "id": rule.get("id", "rule"), "post": n,
                              "match": hit.group(0)[:60], "message": rule.get("message", "")})
    return found


def copied_opening(post: str, ask: str) -> bool:
    """Spot a copied lead without logging the possibly private source text."""
    if re.search(r"\b(verbatim|word for word|exact words|exactly as|keep the opening|start with|open with)\b", ask, re.I):
        return False
    opening = re.findall(r"\w+", post.casefold())[:5]
    source = " ".join(re.findall(r"\w+", ask.casefold()))
    return len(opening) == 5 and " " + " ".join(opening) + " " in " " + source + " "


GENERIC_QUESTION = re.compile(
    r"^(?:would|could|can|does) (?:you|your (?:ai )?(?:agent|system|team)) "
    r"(?:ever )?(?:catch|spot|notice|detect|handle) (?:this|that|it|a false success|the problem|the issue)\?",
    re.I,
)


QUALIFIER = re.compile(r"\b(?:simulat\w+|synthetic|mock(?:ed)?|sandbox)\b", re.I)


ROUTINE = re.compile(
    r"\b(?:i|we) (?:always |usually )?(?:check|run|assert|inspect|play|put|pass|load|isolate|compare|start|book|pin|test|verify)\b",
    re.I,
)


def routine_claim(post, ask):
    """A suggested test can sound like a claim about the author's real work."""
    return any(hit.group().casefold() not in ask.casefold() for hit in ROUTINE.finditer(post))


def copied_passage(post, ask):
    """Find a long verbatim recap hidden behind a fresh hook."""
    if re.search(r"\b(verbatim|word for word|exact words|exactly as|quote|keep the wording)\b", ask, re.I):
        return False
    tokens = re.findall(r"\w+", post.casefold())
    source = re.findall(r"\w+", ask.casefold())
    spans = {tuple(source[i:i + 9]) for i in range(len(source) - 8)}
    return any(tuple(tokens[i:i + 9]) in spans for i in range(len(tokens) - 8))


def main(argv) -> int:
    parser = argparse.ArgumentParser(prog="lint", description="Check a draft before it is shown.")
    parser.add_argument("--platform", required=True)
    parser.add_argument("files", nargs="+")
    args = parser.parse_args(argv)
    pack = Path(os.environ.get("NEATCONTENT_PACK", str(Path(__file__).resolve().parents[1] / "pack")))
    rules = load(pack / "lint.json")
    if not rules:
        print(f"No rules found in {pack / 'lint.json'}.")
        return 2
    persona = os.environ.get("NEATCONTENT_PERSONA", "")
    person = {**load(Path(persona) / "lint.json"), "limits": load(Path(persona) / "profile.json").get("limits"),
              "stats": (load(Path(persona) / "stats.json").get(args.platform) or {}).get("orig")} if persona else {}
    errors = 0
    for name in args.files:
        try:
            text = Path(name).read_text()
        except OSError:
            print(f"{name}: cannot read")
            errors += 1
            continue
        found = check(text, args.platform, rules, person)
        if args.platform in ("x", "linkedin"):
            for n, post in enumerate(split_posts(text), 1):
                if copied_opening(post, os.getenv("NEATCONTENT_ASK", "")):
                    found.append({"severity": "warn", "id": "copied-opening", "post": n,
                                  "message": "Your opening repeats the brief. Lead with the consequence or an "
                                             "actionable check in your own words. Keep evidence and caveats intact."})
                ask = os.getenv("NEATCONTENT_ASK", "")
                if routine_claim(post, ask):
                    found.append({"severity": "warn", "id": "unverified-routine", "post": n,
                                  "message": "Check that the author said they do this, here or earlier in the thread. If not, use "
                                             "a conditional or invitation instead."})
                if copied_passage(post, ask):
                    found.append({"severity": "warn", "id": "copied-passage", "post": n,
                                  "message": "Check for a recap lifted from the brief. Keep exact quotes and terms."})
                # A standalone question makes no report of an observed outcome.
                question_only = bool(re.fullmatch(r"[^.!?\n]+\?", post))
                if QUALIFIER.search(ask) and not QUALIFIER.search(post) and not question_only:
                    found.append({"severity": "warn", "id": "missing-qualification", "post": n,
                                  "message": "Check whether the example was simulated. Preserve that distinction."})
                if GENERIC_QUESTION.match(post):
                    found.append({"severity": "warn", "id": "generic-question", "post": n,
                                  "message": "Name the specific action or failure in your question. "
                                             "Keep the check that distinguishes success from failure."})
        many = len(split_posts(text)) > 1
        for f in found:
            where = f" (post {f['post']})" if many else ""
            quoted = f' Found: "{f["match"]}"' if f.get("match") else ""
            print(f"{f['severity'].upper()} {f['id']}{where}: {f['message']}{quoted}")
        errors += sum(f["severity"] == "error" for f in found)
        if not found:
            print(f"{Path(name).name}: clean")
    print("Fix every ERROR line, then run lint again." if errors else "No errors.")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

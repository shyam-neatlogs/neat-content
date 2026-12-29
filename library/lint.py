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
    for n, post in enumerate(split_posts(text), 1):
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
    person = {**load(Path(persona) / "lint.json"), "limits": load(Path(persona) / "profile.json").get("limits")} if persona else {}
    errors = 0
    for name in args.files:
        try:
            text = Path(name).read_text()
        except OSError:
            print(f"{name}: cannot read")
            errors += 1
            continue
        found = check(text, args.platform, rules, person)
        many = len(split_posts(text)) > 1
        for f in found:
            where = f" (post {f['post']})" if many else ""
            quoted = f' Found: "{f["match"]}"' if f["match"] else ""
            print(f"{f['severity'].upper()} {f['id']}{where}: {f['message']}{quoted}")
        errors += sum(f["severity"] == "error" for f in found)
        if not found:
            print(f"{Path(name).name}: clean")
    print("Fix every ERROR line, then run lint again." if errors else "No errors.")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

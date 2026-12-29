"""Preview one request locally or explicitly send its public-safe fields to Gemini."""

import argparse
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from library import lint
from library.voice import profile
from neatcontent.editorial import compose, issues
from scripts.carbon_bench import Client


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("platform", choices=["x", "linkedin", "blog"])
    parser.add_argument("brief", help="Public-safe source facts, or - to read from stdin")
    parser.add_argument(
        "--preserve",
        action="append",
        default=[],
        help="Require this phrase from the source to survive editing. Repeat for multiple phrases.",
    )
    parser.add_argument("--kind", default="orig", choices=["orig", "reply", "quote"])
    parser.add_argument(
        "--reviewed", type=Path, help="Explicit path to your reviewed.json. No profile is loaded by default."
    )
    parser.add_argument(
        "--send-to-gemini", action="store_true", help="Authorize up to two external requests with these inputs."
    )
    args = parser.parse_args(argv)
    brief = (sys.stdin.read() if args.brief == "-" else args.brief).strip()
    if not brief or len(brief) > 8000:
        parser.error("Provide a nonempty brief up to 8000 characters.")
    items = []
    if args.reviewed:
        if args.reviewed.name != "reviewed.json" or args.reviewed.is_symlink():
            parser.error("Choose your reviewed.json directly.")
        items = json.loads(args.reviewed.read_text())
    writer = profile(items, args.platform, args.kind, brief)
    writer["guidance"] = (
        "Use approved opinions as perspective only. For a suggested experiment say I would or try. "
        "Never change a possible explanation into an observed event. Avoid describing a personal "
        "routine unless the brief confirms it. Ask one plain question if evidence is too thin. "
        "If writing an X post, keep it below 280 characters. No formulaic opening."
    )
    task = {"id": 1, "platform": args.platform, "format": args.kind, "brief": brief}
    if args.preserve:
        if any(not item.strip() or item.casefold() not in brief.casefold() for item in args.preserve):
            parser.error("Required wording must occur in the source.")
        task["preserve"] = args.preserve
    if not args.send_to_gemini:
        print(
            "Preview only. No requests sent. With --send-to-gemini, Google receives these fields plus editorial guidance, then proposed alternatives for editing."
        )
        print(json.dumps({"writer": writer, "task": task}, indent=2, ensure_ascii=False))
        return
    request = Client(os.environ.get("GEMINI_KEY", ""), 2)
    result = compose([task], writer, request)[1]
    print("Clarification" if result["choice"] == "ask" else "Draft for review")
    print(result["text"])
    if result["choice"] != "ask":
        print("\nEditor ·", result["critique"])
        if lint.routine_claim(result["text"], brief):
            print("Check · Confirm any personal routine. Describe proposed tests as suggestions.")
        for issue in issues(task, result["text"]):
            print("Check ·", issue)


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Build one person's voice folder from saved posts: verbatim samples, measured stats, a held-out set.

  build_persona.py --home ~/neat-content/data --user U123 --name "Ajay" \\
      --x posts.txt --x-replies replies.txt --linkedin li.txt [--persona-md habits.md] [--holdout 10]

The newest originals on each platform are held out (home/holdout/<user>/) for blind tests: the
writer never reads them. Reposts are dropped. Nothing here calls a model.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from neatcontent.samples import *  # noqa: E402,F401,F403


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--home", required=True)
    parser.add_argument("--user", required=True, help="Slack user ID")
    parser.add_argument("--name", required=True)
    parser.add_argument("--x")
    parser.add_argument("--x-replies")
    parser.add_argument("--linkedin")
    parser.add_argument("--persona-md")
    parser.add_argument("--holdout", type=int, default=10)
    parser.add_argument("--source", default="saved posts")
    a = parser.parse_args()
    as_path = lambda v: Path(v).expanduser() if v else None
    folder = build(Path(a.home).expanduser(), a.user, a.name, as_path(a.x), as_path(a.x_replies), as_path(a.linkedin),
                   a.holdout, a.source, as_path(a.persona_md))
    stats = json.loads((folder / "stats.json").read_text())
    for platform, kinds in stats.items():
        print(platform, {k: v["posts"] for k, v in kinds.items()})
    print("written:", folder)


if __name__ == "__main__":
    main()

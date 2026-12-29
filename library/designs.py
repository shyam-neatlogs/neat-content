#!/usr/bin/env python3
"""designs: the bot's library of finished designs, kept on the instance disk (~/library).

  designs list [--limit 20]                 newest first
  designs find WORDS...                     by title, tags, ask and notes
  designs show SLUG                         details, versions and paths
  designs checkout SLUG [--to work/design.facet]   copy the latest .facet to edit it
  designs save SLUG --file work/design.facet --title "..." [--tags a,b] [--preview p.png] [--note "..."]
                                            add or update; the previous .facet is kept as a version

Each design: ~/library/SLUG/{design.facet, preview.png, meta.json, versions/N.facet}.
The Slack job sets DESIGNBOT_CHANNEL, DESIGNBOT_THREAD and DESIGNBOT_ASK, so `save` records where it came from.
"""
import argparse
import json
import os
import re
import shutil
import sys
import time
from pathlib import Path

LIB = Path(os.environ.get("DESIGNBOT_LIBRARY", str(Path.home() / "library")))


def now():
    return time.strftime("%Y-%m-%d %H:%M", time.gmtime()) + " UTC"


def slug_ok(slug):
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]{1,60}", slug or ""):
        raise SystemExit("A slug is lowercase words joined by hyphens, like button-states-2x2.")
    return slug


def load(slug):
    path = LIB / slug / "meta.json"
    if not path.is_file():
        raise SystemExit(f"No design called {slug}. Try: designs find WORDS")
    return json.loads(path.read_text())


def all_designs():
    out = []
    for meta in sorted(LIB.glob("*/meta.json")):
        try:
            out.append(json.loads(meta.read_text()))
        except ValueError:
            continue
    return sorted(out, key=lambda m: m.get("updated", ""), reverse=True)


def line(m):
    tags = ", ".join(m.get("tags", []))
    return f"{m['slug']}  |  {m.get('title', '')}  |  {m.get('updated', '')}  |  v{m.get('version', 1)}" + \
           (f"  |  {tags}" if tags else "")


def cmd_list(args):
    rows = all_designs()[: args.limit]
    print("\n".join(line(m) for m in rows) if rows else "The library is empty.")


def words(text):
    return set(re.findall(r"[a-z0-9]+", (text or "").lower()))


def cmd_find(args):
    query = words(" ".join(args.words))
    scored = []
    for m in all_designs():
        title, tags = words(m.get("title")), words(" ".join(m.get("tags", [])))
        rest = words(" ".join([m["slug"]] + [h.get("ask", "") + " " + h.get("note", "") for h in m.get("history", [])]))
        score = 3 * len(query & title) + 3 * len(query & tags) + len(query & rest)
        if score:
            scored.append((score, m))
    scored.sort(key=lambda s: (-s[0], s[1].get("updated", "")))
    print("\n".join(line(m) for _, m in scored[:10]) if scored else "Nothing matches. Try other words or: designs list")


def cmd_show(args):
    m = load(slug_ok(args.slug))
    folder = LIB / m["slug"]
    print(line(m))
    print(f"file: {folder / 'design.facet'}")
    if (folder / "preview.png").is_file():
        print(f"preview: {folder / 'preview.png'}")
    for h in m.get("history", [])[-10:]:
        print(f"- v{h['version']} {h['at']}: {h.get('note') or h.get('ask', '')[:120]}")


def cmd_checkout(args):
    m = load(slug_ok(args.slug))
    dest = Path(args.to)
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(LIB / m["slug"] / "design.facet", dest)
    preview = LIB / m["slug"] / "preview.png"
    print(f"Copied {m['slug']} v{m.get('version', 1)} to {dest}" +
          (f". Its last preview: {preview}" if preview.is_file() else ""))


def cmd_save(args):
    slug = slug_ok(args.slug)
    src = Path(args.file)
    if not src.is_file() or src.suffix != ".facet":
        raise SystemExit("--file must be an existing .facet file.")
    folder = LIB / slug
    meta_path = folder / "meta.json"
    if meta_path.is_file():
        m = json.loads(meta_path.read_text())
        version = m.get("version", 1) + 1
        (folder / "versions").mkdir(exist_ok=True)
        shutil.copyfile(folder / "design.facet", folder / "versions" / f"{version - 1}.facet")
    else:
        if not args.title:
            raise SystemExit("A new design needs --title.")
        folder.mkdir(parents=True)
        m = {"slug": slug, "created": now(), "history": []}
        version = 1
    tmp = folder / "design.facet.tmp"
    shutil.copyfile(src, tmp)
    tmp.replace(folder / "design.facet")
    if args.preview:
        shutil.copyfile(args.preview, folder / "preview.png")
    if args.title:
        m["title"] = args.title
    if args.tags:
        m["tags"] = sorted({t.strip().lower() for t in args.tags.split(",") if t.strip()})
    m.update(version=version, updated=now())
    m["history"].append({"version": version, "at": m["updated"], "note": args.note or "",
                         "ask": os.environ.get("DESIGNBOT_ASK", "")[:500],
                         "channel": os.environ.get("DESIGNBOT_CHANNEL", ""),
                         "thread": os.environ.get("DESIGNBOT_THREAD", "")})
    meta_tmp = folder / "meta.json.tmp"
    meta_tmp.write_text(json.dumps(m, indent=1))
    meta_tmp.replace(meta_path)
    print(f"Saved {slug} v{version}")


def main(argv=None):
    p = argparse.ArgumentParser(prog="designs", description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("list"); s.add_argument("--limit", type=int, default=20); s.set_defaults(fn=cmd_list)
    s = sub.add_parser("find"); s.add_argument("words", nargs="+"); s.set_defaults(fn=cmd_find)
    s = sub.add_parser("show"); s.add_argument("slug"); s.set_defaults(fn=cmd_show)
    s = sub.add_parser("checkout"); s.add_argument("slug"); s.add_argument("--to", default="work/design.facet")
    s.set_defaults(fn=cmd_checkout)
    s = sub.add_parser("save"); s.add_argument("slug"); s.add_argument("--file", required=True)
    s.add_argument("--title"); s.add_argument("--tags"); s.add_argument("--preview"); s.add_argument("--note")
    s.set_defaults(fn=cmd_save)
    args = p.parse_args(argv)
    LIB.mkdir(parents=True, exist_ok=True)
    args.fn(args)


if __name__ == "__main__":
    main(sys.argv[1:])

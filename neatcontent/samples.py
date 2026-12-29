"""A person's saved posts on disk: verbatim samples, measured numbers, and the held-out set. No model here."""
from __future__ import annotations

import json
import re
import shutil
import statistics
import time
from pathlib import Path

X_HEAD = re.compile(r"^## (\d{4}-\d\d-\d\d) \d\d:\d\d (\w+) v(\d+) l(\d+) r(\d+) rt(\d+) b(\d+) \[.*?\] (\d+)")
LI_HEAD = re.compile(r"^## (\d{4}-\d\d-\d\d) by .*? l(\d+) c(\d+) s(\d+) .*?REPOST=(True|False) (\S+)")
EMOJI = re.compile("[\U0001F300-\U0001FAFF\u2600-\u27BF]")
SMILEY = re.compile(r"(?<!\w)[:;]-?[)(P|D]")


def blocks(path: Path):
    head, lines = None, []
    for line in path.read_text().splitlines():
        if line.startswith("## "):
            if head:
                yield head, lines
            head, lines = line, []
        elif head:
            lines.append(line)
    if head:
        yield head, lines


def parse_x(path: Path) -> list[dict]:
    posts = []
    for head, lines in blocks(path):
        m = X_HEAD.match(head)
        if not m:
            continue
        quoted = " ".join(l.strip()[3:].strip() for l in lines if l.lstrip().startswith(">>"))
        text = "\n".join(l for l in lines if not l.lstrip().startswith(">>")).strip()
        if not text or m.group(2) not in ("orig", "quote", "reply"):
            continue
        posts.append({"platform": "x", "date": m.group(1), "kind": m.group(2), "views": int(m.group(3)),
                      "likes": int(m.group(4)), "id": m.group(8), "text": text, "quoted": quoted,
                      "url": f"https://x.com/i/status/{m.group(8)}"})
    return posts


def parse_linkedin(path: Path) -> list[dict]:
    posts = []
    for head, lines in blocks(path):
        m = LI_HEAD.match(head)
        text = "\n".join(lines).strip()
        if not m or m.group(5) == "True" or not text:
            continue  # a repost is someone else's words
        url = m.group(6)
        found = re.search(r"activity-(\d+)", url)
        posts.append({"platform": "linkedin", "date": m.group(1), "kind": "orig", "likes": int(m.group(2)),
                      "comments": int(m.group(3)), "id": found.group(1) if found else url.rstrip("/").rsplit("/", 1)[-1],
                      "text": text, "quoted": "", "url": url})
    return posts


def first_letter(text: str) -> str:
    return next((c for c in text if c.isalpha()), "")


def measure(posts: list[dict]) -> dict:
    if not posts:
        return {}
    texts = [p["text"] for p in posts]
    pct = lambda test: round(100 * sum(1 for t in texts if test(t)) / len(texts))
    counts = [len(t.split()) for t in texts]
    return {"posts": len(posts), "median_words": round(statistics.median(counts)), "longest_words": max(counts),
            "starts_lowercase_pct": pct(lambda t: first_letter(t).islower()),
            "no_final_punctuation_pct": pct(lambda t: URL_TAIL.sub("", t).rstrip()[-1:] not in ".!?"),
            "emoji_pct": pct(lambda t: bool(EMOJI.search(t))), "text_smiley_pct": pct(lambda t: bool(SMILEY.search(t))),
            "hashtag_pct": pct(lambda t: bool(re.search(r"#\w", t))), "em_dash_pct": pct(lambda t: "\u2014" in t),
            "list_pct": pct(lambda t: bool(re.search(r"(?m)^\s*(\d+[./)]|[-•→])\s", t)))}


URL_TAIL = re.compile(r"\s*https?://\S+\s*$")


def write_sample(folder: Path, post: dict) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    head = {"platform": post["platform"], "kind": post["kind"], "date": post["date"],
            "words": len(post["text"].split()), "likes": post.get("likes", 0), "views": post.get("views", 0),
            "origin": "own", "url": post["url"]}
    body = "---\n" + "\n".join(f"{k}: {v}" for k, v in head.items()) + "\n---\n" + post["text"] + "\n"
    if post.get("quoted"):
        body += "\n[quoted post]\n" + post["quoted"] + "\n"
    (folder / f"{post['date']}-{post['id']}.md").write_text(body)


def read_folder(folder: Path, platform: str) -> list[dict]:
    """The posts already saved for a person, enough of each to measure."""
    out = []
    for path in sorted((folder / "samples" / platform).glob("*.md")):
        head, _, body = path.read_text().removeprefix("---\n").partition("\n---\n")
        kind = re.search(r"(?m)^kind: (\w+)$", head)
        out.append({"kind": kind.group(1) if kind else "orig", "text": body.partition("\n\n[quoted post]\n")[0].strip()})
    return out


def add(home: Path, user: str, posts: list[dict]) -> int:
    """Add a person's own posts to what is already saved, then measure everything again. Nothing saved
    is lost, and a post held out for a blind test stays held out. Returns how many posts are new."""
    folder, held = Path(home) / "personas" / user, Path(home) / "holdout" / user
    new = 0
    for p in posts:
        file = f"{p['date']}-{p['id']}.md"
        if (held / p["platform"] / file).exists():
            continue
        new += not (folder / "samples" / p["platform"] / file).exists()
        write_sample(folder / "samples" / p["platform"], p)
    stats = {}
    for platform in ("x", "linkedin"):
        saved = read_folder(folder, platform)
        stats[platform] = {k: measure([p for p in saved if p["kind"] == k]) for k in ("orig", "quote", "reply")
                           if any(p["kind"] == k for p in saved)}
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "stats.json").write_text(json.dumps(stats, indent=1))
    return new


def build(home: Path, user: str, name: str, x_posts: Path | None = None, x_replies: Path | None = None,
          linkedin_posts: Path | None = None, holdout: int = 10, source: str = "", persona_md: Path | None = None) -> Path:
    home = Path(home)
    folder = home / "personas" / user
    held = home / "holdout" / user
    posts = (parse_x(x_posts) if x_posts else []) + (parse_x(x_replies) if x_replies else []) \
        + (parse_linkedin(linkedin_posts) if linkedin_posts else [])
    # Hold out the newest originals on each platform, then everything else from those days on any
    # platform: a reply, a quote or the same news on the other platform would leak the topic.
    cut = "9999"
    for platform in ("x", "linkedin"):
        originals = sorted((p["date"] for p in posts if p["platform"] == platform and p["kind"] == "orig"), reverse=True)
        if len(originals) > holdout > 0:
            cut = min(cut, originals[holdout - 1])
    stats: dict = {}
    for platform in ("x", "linkedin"):
        # Start clean: a post filed as a sample by an earlier build must not stay readable once it is held out.
        for old in (folder / "samples" / platform, held / platform):
            if old.is_dir() and not old.is_symlink():
                shutil.rmtree(old)
        mine = [p for p in posts if p["platform"] == platform]
        for p in mine:
            write_sample((held if p["date"] >= cut else folder / "samples") / platform, p)
        kept = [p for p in mine if p["date"] < cut]
        stats[platform] = {kind: measure([p for p in kept if p["kind"] == kind]) for kind in ("orig", "quote", "reply")}
        stats[platform] = {k: v for k, v in stats[platform].items() if v}
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "stats.json").write_text(json.dumps(stats, indent=1))
    try:  # what the person set stays: whether they agreed, and their own limits
        before = json.loads((folder / "profile.json").read_text())
    except (OSError, ValueError):
        before = {}
    (folder / "profile.json").write_text(json.dumps({
        "name": name, "slack_user": user, "status": before.get("status", "provisional"),
        "consent": before.get("consent", "pending"), "source": source,
        "built": time.strftime("%Y-%m-%d", time.gmtime()), "limits": before.get("limits") or {}}, indent=1))
    if persona_md:
        (folder / "persona.md").write_text(Path(persona_md).read_text())
    for name_, start in (("rules.md", ""), ("CHANGELOG.md", f"- {time.strftime('%Y-%m-%d')}: built from {source}.\n")):
        if not (folder / name_).exists():
            (folder / name_).write_text(start)
    return folder

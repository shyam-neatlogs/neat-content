#!/usr/bin/env python3
"""Blind test: is the engine's draft the one the person would pick?

  blindtest.py make  --user U123 [--n 20] [--out DIR]     write every held-out post three ways
  blindtest.py score --dir DIR --picks "ABCA-B..."        count the picks per arm (- = none of them)

For each held-out real post (the engine has never read these) a neutral brief is written, then three
drafts from the same model: plain (the brief alone), pasted (the brief plus the person's five newest
posts, what most people do by hand), engine (the bot, exactly as from Slack). sheet.md shows them
unlabelled and shuffled; key.json maps them back; report.md measures each arm against the real posts.
"""
from __future__ import annotations

import argparse
import json
import os
import random
import re
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "library"))
sys.path.insert(0, str(ROOT / "scripts"))
os.environ.setdefault("NEATCONTENT_HOME", str(Path.home() / "neat-content" / "data"))

import build_persona  # noqa: E402
import lint  # noqa: E402
import voice  # noqa: E402

ARMS = ("plain", "pasted", "engine")
NAMES = {"x": "an X post", "linkedin": "a LinkedIn post"}
ABOUT = "{name}, founder of neatlogs (a product for evals, monitoring and debugging of AI agents)"


def post_text(drafts: dict, platform: str, reply: str) -> str:
    """The one post to judge: the draft file's first post, else the first code block of the reply."""
    if drafts.get(platform, "").strip():
        return lint.split_posts(drafts[platform])[0]
    block = re.search(r"```[a-z]*\n(.*?)\n```", reply or "", re.S)
    return block.group(1).strip() if block else ""


def usable(text: str) -> bool:
    """A held-out post is a test item only if it says something a brief can carry (not a bare link)."""
    return len(re.sub(r"https?://\S+|@\w+", "", text).split()) >= 8


def newest(folder: Path, platform: str, n: int) -> list[str]:
    found = sorted(voice.samples(folder, platform, "orig"), key=lambda s: str(s.get("date", "")), reverse=True)
    return [s["text"] for s in found[:n]]


def sheet(items: list[dict], seed: int = 1) -> tuple[str, dict]:
    rng = random.Random(seed)
    key, out = {}, ["# Which one would you post?",
                    "For each brief, pick the version you would post as it is (A, B or C), or - if none.", ""]
    for n, item in enumerate(items, 1):
        order = list(ARMS)
        rng.shuffle(order)
        key[str(n)] = dict(zip("ABC", order))
        out += [f"## {n}. {NAMES.get(item['platform'], item['platform'])}", "", f"Brief: {item['brief']}", ""]
        for letter, arm in zip("ABC", order):
            out += [f"**{letter}**", "", "```", item[arm] or "(no draft)", "```", ""]
    return "\n".join(out), key


def score(key: dict, picks: str) -> dict:
    picks = re.sub(r"[\s,]", "", picks).upper()
    if len(picks) != len(key):
        raise ValueError(f"{len(picks)} picks for {len(key)} briefs: give one letter (or -) per brief")
    out = {arm: 0 for arm in ARMS} | {"none": 0}
    for n, pick in enumerate(picks, 1):
        out[key[str(n)].get(pick, "none")] += 1
    return out


def measured(items: list[dict], lint_rules: dict) -> dict:
    """The same numbers for the real posts and for each arm, plus rule hits per draft."""
    table = {}
    for arm in ("real",) + ARMS:
        posts = [{"text": i[arm]} for i in items if i.get(arm)]
        row = build_persona.measure(posts)
        row["drafts"] = row.pop("posts", 0)
        if arm != "real":
            hits = [lint.check(i[arm], i["platform"], lint_rules) for i in items if i.get(arm)]
            row["rule_hits_per_draft"] = round(sum(len(h) for h in hits) / max(len(hits), 1), 2)
        table[arm] = row
    return table


def report(table: dict, picks: dict | None = None) -> str:
    keys = ["drafts", "median_words", "starts_lowercase_pct", "no_final_punctuation_pct", "emoji_pct",
            "text_smiley_pct", "hashtag_pct", "em_dash_pct", "list_pct", "rule_hits_per_draft"]
    lines = ["# Blind test: measured", "", "| | " + " | ".join(table) + " |", "|---|" + "---|" * len(table)]
    for k in keys:
        lines.append(f"| {k.replace('_pct', ' %').replace('_', ' ')} | " + " | ".join(str(table[a].get(k, "")) for a in table) + " |")
    lines += ["", "real = the held-out posts the person wrote. The closer an arm is to that column, the closer its habits."]
    if picks:
        lines += ["", "## Picks", ""] + [f"- {arm}: {n}" for arm, n in picks.items()]
    return "\n".join(lines) + "\n"


# ---- the parts that call the model ---------------------------------------------------------------
def ask_model(prompt: str, model: str) -> str:
    """One plain answer from Claude with no tools, no settings and no memory of anything else."""
    with tempfile.TemporaryDirectory() as tmp:
        proc = subprocess.run(["claude", "-p", prompt, "--output-format", "json", "--restricted", "--strict-mcp-config",
                               "--permission-mode", "dontAsk", "--max-turns", "1", "--no-session-persistence",
                               "--disable-slash-commands", "--model", model],
                              cwd=tmp, capture_output=True, text=True, timeout=300, stdin=subprocess.DEVNULL)
    try:
        return str(json.loads(proc.stdout.strip().splitlines()[-1]).get("result") or "").strip()
    except (ValueError, IndexError):
        return ""


def strip_fence(text: str) -> str:
    block = re.fullmatch(r"\s*```[a-z]*\n(.*?)\n```\s*", text, re.S)
    return (block.group(1) if block else text).strip()


def one(item: dict, user: str, name: str, folder: Path, home: Path, model: str, stamp: str, number: int) -> dict:
    from neatcontent import jobs
    kind = NAMES[item["platform"]]
    item["brief"] = ask_model(
        "Below is a social post. Write a brief a colleague could hand to a writer who has never seen it: the point "
        "being made and every concrete fact, name, number or link in it. 2 to 4 short plain lines. Do not quote or "
        f"reuse its wording, tone, jokes or structure. Output only the brief.\n\nPost:\n{item['real']}", model)
    base = (f"Write {kind} for {ABOUT.format(name=name)}, to publish under his own name.\n\n"
            f"Brief:\n{item['brief']}\n\nOutput only the post text.")
    item["plain"] = strip_fence(ask_model(base, model))
    pasted = "\n\n---\n\n".join(newest(folder, item["platform"], 5))
    item["pasted"] = strip_fence(ask_model(base + f"\n\nHere are five of his recent posts, for his voice:\n\n{pasted}", model))
    # The thread's name becomes the folder the writer works in, so it is a plain number: a post's id
    # can hold its opening words.
    job = jobs.Job(channel="BLIND", thread=f"{stamp}-{number}", user=user, user_name=name,
                   text=f"{kind}. write one final version, no options.\n{item['brief']}")
    result = jobs.run_job(job, home)
    item["engine"] = post_text(result.drafts, item["platform"], result.reply)
    item["engine_seconds"], item["engine_cost"] = result.seconds, result.cost_usd
    return item


def make(user: str, n: int, out: Path | None, model: str, workers: int) -> Path:
    from neatcontent import jobs
    home = Path(os.environ["NEATCONTENT_HOME"])
    problem = jobs.not_ready(home)
    if problem:
        raise SystemExit(problem)
    folder = home / "personas" / user
    name = json.loads((folder / "profile.json").read_text())["name"]
    stamp = time.strftime("%Y%m%d-%H%M%S")
    out = out or home / "blindtest" / f"{stamp}-{user}"
    out.mkdir(parents=True, exist_ok=True)
    items = []
    for platform in ("x", "linkedin"):
        held = [voice.read_sample(p) for p in sorted((home / "holdout" / user / platform).glob("*.md"), reverse=True)]
        for s in [h for h in held if h.get("kind", "orig") == "orig" and usable(h["text"])][: n // 2]:
            items.append({"id": f"{platform}-{s['id']}", "platform": platform, "real": s["text"], "url": s.get("url", "")})
    os.environ["NEATCONTENT_MODEL"] = model
    with ThreadPoolExecutor(workers) as pool:
        items = list(pool.map(lambda pair: one(pair[1], user, name, folder, home, model, stamp, pair[0]),
                              enumerate(items, 1)))
    text, key = sheet(items, seed=int(stamp[-6:]))
    (out / "sheet.md").write_text(text)
    (out / "key.json").write_text(json.dumps(key, indent=1))
    (out / "items.json").write_text(json.dumps(items, indent=1))
    (out / "report.md").write_text(report(measured(items, lint.load(ROOT / "pack" / "lint.json"))))
    return out


def main() -> None:
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="action", required=True)
    m = sub.add_parser("make")
    m.add_argument("--user", required=True)
    m.add_argument("--n", type=int, default=20)
    m.add_argument("--out")
    m.add_argument("--model", default=os.environ.get("NEATCONTENT_MODEL") or "sonnet")
    m.add_argument("--workers", type=int, default=4)
    s = sub.add_parser("score")
    s.add_argument("--dir", required=True)
    s.add_argument("--picks", required=True)
    a = parser.parse_args()
    if a.action == "make":
        out = make(a.user, a.n, Path(a.out).expanduser() if a.out else None, a.model, a.workers)
        print((out / "report.md").read_text())
        print("sheet:", out / "sheet.md")
    else:
        folder = Path(a.dir).expanduser()
        picks = score(json.loads((folder / "key.json").read_text()), a.picks)
        items = json.loads((folder / "items.json").read_text())
        text = report(measured(items, lint.load(ROOT / "pack" / "lint.json")), picks)
        (folder / "report.md").write_text(text)
        print(text)


if __name__ == "__main__":
    main()

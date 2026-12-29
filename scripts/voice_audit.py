"""Offline audit of one author's posts kit. Read samples in place, emit aggregates only."""

import argparse
import collections
import json
import re
import statistics
import sys
from pathlib import Path
from zipfile import ZipFile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from neatcontent import samples


def audit(path):
    groups = collections.defaultdict(list)
    owners = set()
    with ZipFile(path) as archive:
        for info in archive.infolist():
            match = re.search(r"(?:^|/)personas/([^/]+)/samples/(x|linkedin)/[^/]+\.md$", info.filename)
            if not match or "holdout" in Path(info.filename).parts:
                continue
            owners.add(match[1])
            if len(owners) > 1 or info.file_size > 200_000:
                raise ValueError("Expected one author and bounded samples.")
            raw = archive.read(info).decode()
            head, _, body = raw.removeprefix("---\n").partition("\n---\n")
            meta = dict(line.split(": ", 1) for line in head.splitlines() if ": " in line)
            kind = meta.get("kind", "orig")
            text = body.partition("\n\n[quoted post]\n")[0].strip()
            if not text or kind not in ("orig", "reply", "quote") or meta.get("origin", "own") != "own":
                continue
            groups[f"{match[2]}/{kind}"].append(
                {
                    "text": text,
                    "date": meta.get("date", ""),
                    "likes": int(meta["likes"]) if meta.get("likes", "").isdigit() else None,
                }
            )
    if not groups:
        raise ValueError("No samples found.")
    report = {}
    for key, posts in sorted(groups.items()):
        sizes = sorted(len(p["text"].split()) for p in posts)
        dates = sorted(p["date"] for p in posts)
        likes = [p["likes"] for p in posts if p["likes"] is not None]

        def percent(pattern, posts=posts):
            return round(100 * sum(bool(re.search(pattern, p["text"])) for p in posts) / len(posts))

        report[key] = dict(
            samples.measure(posts),
            first=dates[0],
            last=dates[-1],
            middle_half_words=[sizes[len(sizes) // 4], sizes[3 * len(sizes) // 4]],
            median_likes=statistics.median(likes) if likes else None,
            first_person_pct=percent(r"(?i)\b(i|we|my|our|me|us)\b"),
            question_pct=percent(r"\?"),
            multiline_pct=percent(r"\n"),
        )
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("kit", type=Path)
    print(json.dumps(audit(parser.parse_args().kit), indent=2))

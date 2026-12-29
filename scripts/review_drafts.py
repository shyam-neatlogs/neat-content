"""Make a standalone blind preference review and a separate machine-check report."""

import argparse
import collections
import hashlib
import json
import random
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts.quality_pilot import cases, check


def render(folder):
    pairs = []
    totals = collections.defaultdict(collections.Counter)
    cost = 0
    for case in cases():
        texts = []
        for arm in ("baseline", "personal"):
            file = folder / f"{case['id']}-{arm}.json"
            if not file.is_file():
                raise ValueError(f"Missing draft {file.name}")
            r = json.loads(file.read_text())
            text = r["text"]
            if not text.strip() or r["arm"] != arm or any(r[k] != v for k, v in case.items()):
                raise ValueError(f"Invalid pair {file.name}")
            bucket = totals[arm + " " + case["platform"]]
            cost += r.get("cost") or 0
            bucket["drafts"] += 1
            flags = check(case, text)
            if flags:
                bucket["flagged"] += 1
                bucket.update(flags)
            bucket["copied first five words"] += int(text.lower().startswith("in a simulation we ran"))
            bucket["question in first line"] += int("?" in text.splitlines()[0])
            bucket["first person"] += int(bool(re.search(r"\b(i|my|me|we|our|us)\b", text.lower())))
            texts.append(text)
        pairs.append([case["platform"], case["brief"], *texts])
    return sheet(pairs), {
        "pairs": len(pairs),
        "cost_usd": round(cost, 3),
        "checks": dict(totals),
    }


def compare(old, new):
    """Compare only completed generations at equal brief and personalization settings."""
    pairs = []
    count = collections.Counter()
    for case in cases():
        for arm in ("baseline", "personal"):
            name = f"{case['id']}-{arm}.json"
            texts = []
            for folder in (old, new):
                if not (folder / name).is_file():
                    break
                row = json.loads((folder / name).read_text())
                if row["arm"] != arm or any(row[k] != v for k, v in case.items()):
                    raise ValueError("Cannot compare different cases")
                if not row["text"].strip():
                    break
                texts.append(row["text"])
            if len(texts) == 2:
                pairs.append([case["platform"], case["brief"], *texts])
                for label, text in zip(("before", "after"), texts, strict=True):
                    count[label] += int(text.lower().startswith("in a simulation we ran"))
    if not pairs:
        raise ValueError("No complete comparisons")
    return sheet(pairs, True), {
        "pairs": len(pairs),
        "unpaired": 2 * len(cases()) - len(pairs),
        "copied_leads": dict(count),
    }


def sheet(pairs, revision=False):
    review_id = hashlib.sha256(json.dumps(pairs).encode()).hexdigest()[:14]
    rng = random.Random(review_id)
    if revision:
        rng.shuffle(pairs)
    for platform in ("x", "linkedin"):
        group = [item for item in pairs if item[0] == platform]
        order = [i % 2 for i in range(len(group))]
        rng.shuffle(order)
        for item, swap in zip(group, order, strict=True):
            if swap:
                item[2], item[3] = item[3], item[2]
            item.append(swap)
    page = Path(__file__).with_name("review_drafts.html").read_text()
    if revision:
        page = (
            page.replace("With preference", "After revision")
            .replace("Without ", "Before revision ")
            .replace(
                "The preferences were question openings for X and first person on LinkedIn.",
                "Each pair holds the work sample and preferences constant. The revision changes how the writer opens the post.",
            )
            .replace(
                "20 simulated briefs · 40 drafts",
                "Matched drafts only · The same brief can appear with different preferences",
            )
        )
    payload = json.dumps(pairs).replace("<", "\\u003c")
    return (
        page.replace("of 20", "of " + str(len(pairs)))
        .replace("all 20 decisions", "all decisions")
        .replace("REVIEW_ID", review_id)
        .replace("PAIR_DATA", payload)
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--before", type=Path, help="Compare matching completed drafts with an earlier run")
    opts = parser.parse_args()
    html, report = compare(opts.before, opts.folder) if opts.before else render(opts.folder)
    (opts.folder / "review.html").write_text(html)
    (opts.folder / "checks.json").write_text(json.dumps(report, indent=2))
    print(json.dumps(report, indent=2))

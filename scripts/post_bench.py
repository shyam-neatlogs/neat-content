"""Build a self-contained offline draft checker from one person's local archive."""

import argparse
import json
import re
import statistics
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from library import voice


def describe(rows):
    texts = [r["text"].strip() for r in rows]

    def share(pattern):
        return round(100 * sum(bool(re.search(pattern, t)) for t in texts) / len(rows))

    lengths = [len(t.split()) for t in texts]
    quartiles = statistics.quantiles(lengths, method="inclusive") if len(rows) > 1 else lengths * 3
    return {
        "count": len(rows),
        "median": statistics.median(lengths),
        "low": round(quartiles[0]),
        "high": round(quartiles[2]),
        "lower": share(r"^[a-z]"),
        "question": share(r"^[^.!?\n]*\?"),
        "lines": share(r"\n"),
        "first": share(r"(?i)\b(i|my|me|we|our|us)\b"),
        "tag": share(r"(?<!\w)#\w"),
        "likes": statistics.median(r["likes"] for r in rows),
    }


def summarize(rows, platform):
    rows = list({r["text"].strip(): r for r in rows if r["text"].strip()}.values())
    if len(rows) < 4:
        raise ValueError(f"Need at least four distinct {platform} originals.")

    def top(key):
        ordered = sorted(rows, key=key)
        cutoff = key(ordered[len(rows) * 3 // 4])
        return dict(describe([r for r in ordered if key(r) >= cutoff]), cutoff=cutoff)

    rate = None
    if platform == "x" and all(r.get("views", 0) > 0 for r in rows):
        rate = top(lambda r: 100 * r["likes"] / r["views"])
    return {"all": describe(rows), "high": top(lambda r: r["likes"]), "rate": rate}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("persona", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    stats = {p: summarize(voice.samples(args.persona, p, "orig"), p) for p in ("x", "linkedin")}
    page = Path(__file__).with_suffix(".html").read_text()
    args.output.write_text(
        page.replace("__REFERENCE__", json.dumps(stats, allow_nan=False).replace("<", r"\u003c"))
    )
    print(json.dumps(stats))


if __name__ == "__main__":
    main()

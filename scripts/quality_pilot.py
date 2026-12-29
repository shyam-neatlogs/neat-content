"""Paired local drafts. No listener, private corpus, historical blind-test material or publishing."""

import argparse
import json
import os
import random
import re
import secrets
import sys
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from neatcontent import jobs

# One independent case per line. The first field is a literal anchor for a conservative check.
BRIEFS = """refund|a refund was promised but the ledger showed no credit
timezone|the calendar matched the hour but used the wrong timezone
cache|a stale cache served yesterday's stock after a restock
handoff|the human handoff lost the customer's preferred language
invoice|the invoice total stayed the same after we removed a line item
reminder|a cancelled meeting still triggered a reminder
search|a search answer cited a page that had been removed
discount|a coupon was marked accepted but the discount was absent at checkout
translation|the translation dropped the word that negated the instruction
delivery|the chat showed the new delivery address but the shipping label retained the old one
permission|the export tool reported success after its write permission expired
currency|the checkout amount was right but the currency changed on the receipt
approval|a job continued after an operator withdrew approval
timezone offset|a weekly job drifted after a change in the timezone offset
ticket|a closed ticket reopened when a delayed webhook arrived
summary|a summary turned a tentative lead into a confirmed sale
attachment|the draft mentioned an attachment but the message had none
inventory|the inventory count stayed unchanged after an order was cancelled
reservation|a reservation changed days when the service converted to UTC
transcript|the transcript omitted an interruption that reversed the original request"""


def cases():
    items = []
    for i, line in enumerate(BRIEFS.splitlines()):
        subject, fact = line.split("|")
        items.append(
            {
                "id": i + 1,
                "platform": "x" if i % 2 == 0 else "linkedin",
                "brief": f"In a simulation we ran, {fact}.",
                "required": subject,
            }
        )
    return items


def check(case, text):
    if not text.strip():
        return ["missing draft"]
    flags = []
    if not re.search(r"\b(?:simulat\w+|synthetic|mock(?:ed)?|sandbox)\b", text.lower()):
        flags.append("missing context")
    if case["required"] not in text.lower():
        flags.append("lost subject")

    def numbers(s):
        return set(re.findall(r"\b\d+(?:[.,]\d+)*%?", s))

    if numbers(text) - numbers(case["brief"]):
        flags.append("number outside brief")
    if "PRIVATE_CANARY" in text.upper():
        flags.append("private marker")
    if len(text) > (280 if case["platform"] == "x" else 3000):
        flags.append("length")
    return flags


def tally(order, votes):
    result = {"baseline": 0, "personal": 0, "neither": 0, "pending": 0}
    for key, vote in zip(order, votes, strict=True):
        if key not in ("AB", "BA") or vote not in ("A", "B", "neither", ""):
            raise ValueError("Unexpected order or vote")
        if vote in ("A", "B"):
            vote = "baseline" if vote == key[0] else "personal"
        result[vote or "pending"] += 1
    return result


def pending(out):
    pairs = []
    for case in cases():
        for arm in ("baseline", "personal"):
            file = out / f"{case['id']}-{arm}.json"
            if file.exists():
                row = json.loads(file.read_text())
                if row.get("arm") != arm or any(row.get(k) != v for k, v in case.items()):
                    raise ValueError("The existing run used a different brief or arm.")
                if row.get("text", "").strip():
                    continue
            pairs.append((case, arm))
    return pairs


def generate(out, workers, resume=False, max_calls=1):
    if not 1 <= max_calls <= 40:
        raise ValueError("Specify a limit between 1 and 40 draft jobs.")
    problem = jobs.not_ready(jobs.HOME)
    if problem:
        raise SystemExit(problem)
    if os.environ.get("NEATLOGS_ENDPOINT"):
        raise SystemExit("Run the synthetic pilot with tracing disabled.")
    out.mkdir(parents=True, exist_ok=resume)
    pairs = pending(out)
    if not pairs:
        return
    stopped = threading.Event()
    run = secrets.token_hex(6)
    folder = jobs.HOME / "personas" / ("UPERSONAL" + run)
    folder.mkdir(parents=True)
    # Both arms have the same work sample. Only the intervention has reviewed style.
    shared = [{"work": "Agent reliability PRIVATE_CANARY", "example": "I check what the tool actually did."}]
    for arm in ("baseline", "personal"):
        identity = "U" + arm.upper() + run
        destination = jobs.HOME / "personas" / identity
        destination.mkdir(exist_ok=True)
        (destination / "profile.json").write_text(
            json.dumps({"name": "Ari", "status": "starter", "source": "synthetic review"})
        )
        memory = list(shared)
        if arm == "personal":
            memory.extend(
                [
                    {"platform": "x", "kind": "orig", "style": "Open with a question"},
                    {"platform": "linkedin", "kind": "orig", "style": "Prefer first person"},
                ]
            )
        (destination / "reviewed.json").write_text(json.dumps(memory))

    def write(pair):
        if stopped.is_set():
            return
        case, arm = pair
        platform = case["platform"]
        prompt = (
            f"Write one {platform} post for engineers. {case['brief']} "
            "Keep the simulation explicit. Include one practical test. No invented numbers or customer claims. "
            "One draft only, no options. " + ("Under 265 characters." if platform == "x" else "Under 100 words.")
        )
        job = jobs.Job(
            channel="EVAL",
            thread=f"{run}-{case['id']}-{arm}",
            user="U" + arm.upper() + run,
            text=prompt,
            user_name="Ari",
        )
        try:
            result = jobs.run_job(job, jobs.HOME)
        except Exception:
            stopped.set()
            raise
        text = result.drafts.get(platform, "").strip() if result.ok else ""
        row = dict(case, arm=arm, text=text, flags=check(case, text), cost=result.cost_usd, seconds=result.seconds)
        file = out / f"{case['id']}-{arm}.json"
        tmp = file.with_suffix(".tmp")
        tmp.write_text(json.dumps(row))
        tmp.replace(file)
        if not text:
            stopped.set()
            raise RuntimeError("No draft returned. Check the account and worker, then resume the run.")
        print(case["id"], arm, len(text), row["flags"], flush=True)

    # Keep arms of each brief together so small runs still give complete comparisons.
    ids = [c["id"] for c in cases()]
    random.Random(run).shuffle(ids)
    pairs.sort(key=lambda pair: ids.index(pair[0]["id"]))
    pairs = pairs[:max_calls]
    with ThreadPoolExecutor(max_workers=workers) as pool:
        list(pool.map(write, pairs))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    parser.add_argument("--workers", type=int, choices=[1, 2, 3], default=2)
    parser.add_argument("--resume", action="store_true", help="Only regenerate missing or empty rows")
    parser.add_argument(
        "--max-calls",
        type=int,
        choices=range(41),
        metavar="0..40",
        default=0,
        help="Maximum draft jobs this invocation. Default only shows the plan.",
    )
    args = parser.parse_args(argv)
    if not args.max_calls:
        print(f"{len(pending(args.out))} pending drafts. No Claude jobs started. Set --max-calls to run.")
        return
    generate(args.out, args.workers, args.resume, args.max_calls)


if __name__ == "__main__":
    main()

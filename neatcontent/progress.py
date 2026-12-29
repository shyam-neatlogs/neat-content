"""Turn `step` records (macro / meso / micro intents per call) into one Slack progress message:
the goal on top, each meso step as a branch, each call as a leaf with its intent only."""
from __future__ import annotations

import json
from pathlib import Path

MAX_LEAVES = 12  # per step shown in Slack; older ones fold into a count


def read(path: Path) -> list[dict]:
    try:
        lines = path.read_text().splitlines()
    except OSError:
        return []
    out = []
    for line in lines:
        try:
            out.append(json.loads(line))
        except ValueError:
            continue
    return out


def tree(records: list[dict]) -> tuple[str, list[dict]]:
    """-> (macro, [{"meso": str, "calls": [call...]}]) with calls merged start+done by id."""
    calls: dict[int, dict] = {}
    order: list[int] = []
    for r in records:
        cid = r.get("id")
        if cid not in calls:
            calls[cid] = {}
            order.append(cid)
        calls[cid].update(r)
    macro, steps = "", []
    for n, cid in enumerate(order, 1):
        c = {**calls[cid], "n": n}
        macro = c.get("macro") or macro
        if not steps or steps[-1]["meso"] != c.get("meso"):
            steps.append({"meso": c.get("meso", ""), "calls": []})
        steps[-1]["calls"].append(c)
    return macro, steps


def icon(call: dict) -> str:
    if call.get("event") != "done":
        return ":hourglass_flowing_sand:"
    return ":white_check_mark:" if call.get("code") == 0 else ":x:"


def leaf(call: dict) -> str:
    # Only the person-facing intent: no tools, results, codes or timings.
    return f"{icon(call)} {call.get('micro', '')}"


def blocks(records: list[dict], state: str, seconds: float) -> tuple[str, list[dict]]:
    """state: working | done | failed. Returns (fallback text, blocks)."""
    macro, steps = tree(records)
    head = {"working": ":pencil2: Writing", "done": ":white_check_mark: Done", "failed": ":x: Stopped"}[state]
    out = [{"type": "section", "text": {"type": "mrkdwn",
                                        "text": f"*{head}*" + (f"\n*Goal:* {macro}" if macro else "\n_Reading the thread…_")}}]
    for i, s in enumerate(steps, 1):
        running = any(c.get("event") != "done" for c in s["calls"])
        failed = any(c.get("event") == "done" and c.get("code") not in (0, None) for c in s["calls"])
        mark = ":hourglass_flowing_sand:" if running and state == "working" else (":warning:" if failed else ":white_check_mark:")
        shown = s["calls"][-MAX_LEAVES:]
        hidden = len(s["calls"]) - len(shown)
        lines = [f"{mark} *Step {i:02d} · {s['meso']}*"]
        if hidden:
            lines.append(f"_…and {hidden} earlier_")
        lines += [leaf(c) for c in shown]
        text = "\n".join(lines)
        out.append({"type": "section", "text": {"type": "mrkdwn", "text": text[:2900]}})
    calls = sum(len(s["calls"]) for s in steps)
    out.append({"type": "context", "elements": [{"type": "mrkdwn",
                "text": f"neatcontent · {len(steps)} step{'s' if len(steps) != 1 else ''} · {int(seconds)} s"}]})
    out = out[:49]
    fallback = f"{head}: {macro}" if macro else head
    return fallback, out

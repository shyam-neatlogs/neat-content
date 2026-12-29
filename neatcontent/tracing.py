"""Send one finished design job to Neatlogs as one trace (POST /v1/trace, nested JSON).

What a person sees in Neatlogs:
  root WORKFLOW, named for the goal (macro intent): input = the ask, output = the reply and the files
    CHAIN "Read the thread"            model calls before the first step
    CHAIN "Step 01 · <meso intent>"    one per step of the plan
      LLM  "Think · <model>"           new messages since the last call, the reply, tokens
      TOOL "<micro intent>"            the call's input and its result (images as data URLs)
    CHAIN "Deliver"                    the files posted to Slack

Built from the Claude Code transcript of this job only (records since the job started) and the
`step` progress records. Never sent: system prompts, reminders, thinking, request blobs, email
addresses, anything under ~/.neatcontent-secrets. Tracing never fails a job: every error is logged.
"""
from __future__ import annotations

import base64
import json
import os
import re
import threading
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ENDPOINT = os.environ.get("NEATLOGS_ENDPOINT", "").rstrip("/")
WORKFLOW = os.environ.get("NEATLOGS_WORKFLOW", "neatcontent-test")
TAGS = [t for t in os.environ.get("NEATLOGS_TAGS", "test,neatcontent").split(",") if t]
TEXT_CAP = 100_000  # characters per input/output text: keep it all; the screen trims, the store keeps
IMAGE_CAP = 2_000_000  # bytes of one image sent inline (base64 in the trace; the viewer must draw it)
BODY_CAP = 12_000_000  # whole request; images are dropped first above this

REMINDER = re.compile(r"<system-reminder>.*?</system-reminder>", re.S)
EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
SECRETS = re.compile(r"(xox[abpr]-[A-Za-z0-9-]+|github_pat_\w+|gh[opsu]_\w{20,}|sk-[A-Za-z0-9_-]{20,})")
STEP = re.compile(r"""\bstep\s+(.*?)\s--\s""", re.S)


def clean(text: str, cap: int = TEXT_CAP) -> str:
    text = REMINDER.sub("", text or "")
    text = SECRETS.sub("[secret]", EMAIL.sub("[email]", text)).strip()
    return text if len(text) <= cap else text[:cap] + f"\n… ({len(text) - cap} more characters)"


def iso(ts: str | float | None) -> str | None:
    if ts is None:
        return None
    if isinstance(ts, (int, float)):
        return datetime.fromtimestamp(ts, timezone.utc).isoformat().replace("+00:00", "Z")
    return ts


def transcript_path(session: str, home: Path = Path.home()) -> Path | None:
    hits = list((home / ".claude" / "projects").glob(f"*/{session}.jsonl"))
    return hits[0] if hits else None


def records_since(path: Path, started_iso: str) -> list[dict]:
    out = []
    with open(path) as fh:
        for line in fh:
            try:
                r = json.loads(line)
            except ValueError:
                continue
            if r.get("type") in ("user", "assistant") and not r.get("isSidechain") and not r.get("isMeta") \
                    and (r.get("timestamp") or "") >= started_iso:
                out.append(r)
    return out


def step_intents(command: str) -> dict:
    """--macro/--meso/--micro from a `step ... -- CMD` command line."""
    m = STEP.search(command or "")
    if not m:
        return {}
    found = re.findall(r"""--(macro|meso|micro)\s+(?:"((?:[^"\\]|\\.)*)"|'([^']*)'|(\S+))""", m.group(1))
    return {k: (a or b or c) for k, a, b, c in found}


def result_value(block: dict) -> tuple[str, list[dict]]:
    """A tool_result's text, and its images as {name, data URL}."""
    content = block.get("content")
    texts, images = [], []
    if isinstance(content, str):
        texts.append(content)
    elif isinstance(content, list):
        for part in content:
            if part.get("type") == "text":
                texts.append(part.get("text", ""))
            elif part.get("type") == "image":
                src = part.get("source") or {}
                data = src.get("data") or ""
                mime = src.get("media_type", "image/png")
                size = len(data) * 3 // 4
                images.append({"image": f"{mime}, {size // 1024} KB",
                               "markdown": f"![image {len(images) + 1}](data:{mime};base64,{data})"
                               if src.get("type") == "base64" and size <= IMAGE_CAP else ""})
    return clean("\n".join(texts)), images


def build(job, result, ask: str, records: list[dict], progress: list[dict], started: float,
          revision: str = "") -> dict:
    """The nested trace for one job."""
    macro = next((p.get("macro") for p in reversed(progress) if p.get("macro")), "") or ask[:80]
    results = {}
    for r in records:
        content = (r.get("message") or {}).get("content")
        if r["type"] == "user" and isinstance(content, list):
            for b in content:
                if b.get("type") == "tool_result":
                    results[b.get("tool_use_id")] = (b, r.get("timestamp"), r.get("toolUseResult"))

    chains: list[dict] = [{"name": "Read the thread", "kind": "CHAIN", "children": [],
                           "input": "Read the request and everything said in the thread so far."}]
    meso_seen: dict[str, dict] = {}
    pending: list[dict] = []  # new messages since the last model call
    last_ts = iso(started)
    calls: dict[str, dict] = {}  # message id -> LLM span (a reply spans several records)
    order: list[str] = []
    for r in records:
        msg = r.get("message") or {}
        content = msg.get("content")
        if r["type"] == "user":
            if isinstance(content, str):
                pending.append(f"Request:\n{clean(content)}")
            elif isinstance(content, list):
                for b in content:
                    if b.get("type") == "tool_result":
                        text, images = result_value(b)
                        seen = "; ".join(i["image"] for i in images)
                        pending.append(f"Result:\n{text[:2000]}" + (f"\n(looked at an image: {seen})" if images else ""))
                    elif b.get("type") == "text":
                        pending.append(f"Request:\n{clean(b.get('text', ''))}")
            last_ts = r.get("timestamp") or last_ts
            continue
        mid = msg.get("id") or r.get("uuid")
        if mid not in calls:
            usage = msg.get("usage") or {}
            calls[mid] = {"meta": {"message_id": mid, "request_id": r.get("requestId"), "effort": r.get("effort"),
                                   "claude_code": r.get("version"), "service_tier": (msg.get("usage") or {}).get("service_tier")},
                          "name": f"Think · {msg.get('model', 'model')}", "kind": "LLM", "model": msg.get("model"),
                          "start": last_ts, "end": r.get("timestamp"), "input": pending, "texts": [],
                          "tool_calls": [], "usage": usage, "tools": []}
            order.append(mid)
            pending = []
        call = calls[mid]
        call["end"] = r.get("timestamp") or call["end"]
        call["usage"] = msg.get("usage") or call["usage"]
        if msg.get("stop_reason"):
            call["meta"]["stop_reason"] = msg["stop_reason"]
        for b in content if isinstance(content, list) else []:
            if b.get("type") == "text" and b.get("text", "").strip():
                call["texts"].append(clean(b["text"]))
            elif b.get("type") == "tool_use":
                inp = b.get("input") or {}
                intents = step_intents(inp.get("command", "")) if b.get("name") == "Bash" else {}
                call["tool_calls"].append({"name": b.get("name"), "input": json.loads(clean(json.dumps(inp)) or "{}")
                                           if len(json.dumps(inp)) < TEXT_CAP else {"summary": clean(json.dumps(inp))}})
                res, res_ts, extra = results.get(b.get("id"), ({}, None, None))
                text, images = result_value(res) if res else ("(no result: the run stopped first)", [])
                label = intents.get("micro") or describe(b.get("name"), inp)
                meta = {"tool": b.get("name"), "tool_use_id": b.get("id"), "is_error": bool(res.get("is_error")),
                        **{k: intents[k] for k in ("macro", "meso", "micro") if k in intents}}
                if isinstance(extra, dict):
                    for k in ("stderr", "interrupted", "returnCodeInterpretation", "exitCode", "filePath", "numLines"):
                        if extra.get(k) not in (None, "", False):
                            meta[k] = clean(str(extra[k]), 5000) if isinstance(extra[k], str) else extra[k]
                span = {"name": label, "kind": "TOOL", "metadata": meta,
                        "input": json.loads(clean(json.dumps(inp))) if len(json.dumps(inp)) < TEXT_CAP
                        else {"summary": clean(json.dumps(inp))},
                        "output": text + "".join(f"\n\n{i['markdown'] or 'Image too large to include: ' + i['image']}"
                                                 for i in images),
                        "start": r.get("timestamp"), "end": res_ts or r.get("timestamp"),
                        "status": "ERROR" if res.get("is_error") else "OK"}
                if res.get("is_error"):
                    span["error"] = text[:500] or "tool error"
                call["tools"].append((intents.get("meso"), span))

    current = chains[0]
    for mid in order:
        call = calls[mid]
        # A model call belongs to the step of its first step-wrapped tool call, else to the current one.
        meso = next((m for m, _ in call["tools"] if m), None)
        if meso:
            if meso not in meso_seen:
                meso_seen[meso] = {"name": f"Step {len(meso_seen) + 1:02d} · {meso}", "kind": "CHAIN", "children": [],
                                   "input": f"Goal: {macro}\nThis step: {meso}"}
                chains.append(meso_seen[meso])
            current = meso_seen[meso]
        u = call["usage"]
        prompt = (u.get("input_tokens") or 0) + (u.get("cache_read_input_tokens") or 0) + \
            (u.get("cache_creation_input_tokens") or 0)
        said = "\n\n".join(call["texts"]).strip()
        nxt = [span["name"] for _, span in call["tools"]]
        out = "\n\n".join(x for x in (said, ("Next: " + "; ".join(nxt)) if nxt else "") if x) \
            or "Thought (not recorded)"
        inp = "\n\n".join(reversed(call["input"])) or "(continues the previous call)"
        llm = {"name": call["name"], "kind": "LLM", "model": call["model"], "start": call["start"], "end": call["end"],
               "input": clean(inp, 50_000), "output": clean(out, 20_000),
               "tokens": {"prompt": prompt, "completion": u.get("output_tokens") or 0,
                          "total": prompt + (u.get("output_tokens") or 0)},
               "metadata": {**{k: v for k, v in call["meta"].items() if v},
                            "input_tokens": u.get("input_tokens") or 0,
                            "cache_read_tokens": u.get("cache_read_input_tokens") or 0,
                            "cache_write_tokens": u.get("cache_creation_input_tokens") or 0,
                            "thinking_tokens": (u.get("output_tokens_details") or {}).get("thinking_tokens") or 0,
                            "tool_calls": len(call["tool_calls"])}}
        current["children"].append(llm)
        current["children"] += [span for _, span in call["tools"]]

    files = [{"name": f.name, "size": f.stat().st_size} for f in result.files if f.exists()]
    chains.append({"name": "Deliver", "kind": "CHAIN", "start": iso(started + result.seconds),
                   "end": iso(started + result.seconds),
                   "input": "Post the reply and the files to the thread.",
                   "output": clean(result.reply) + "".join(f"\nPosted: {f['name']} ({f['size'] // 1024} KB)" for f in files)})
    for c in chains:
        kids = c.get("children") or []
        tools = [k["name"] for k in kids if k["kind"] == "TOOL"]
        if kids and "output" not in c:
            failed = sum(1 for k in kids if k.get("status") == "ERROR")
            c["output"] = f"{len(tools)} call{'s' if len(tools) != 1 else ''}" + \
                (f", {failed} refused or failed" if failed else "") + (": " + "; ".join(tools[:12]) if tools else "")
        if kids:
            c.setdefault("start", kids[0].get("start"))
            c.setdefault("end", max((k.get("end") or "") for k in kids) or kids[-1].get("end"))
    chains = [c for c in chains if c.get("children") or c["name"] == "Deliver"]

    session = f"slack:{job.channel}:{job.thread}"
    common = {"neatlogs.workflow_name": WORKFLOW, "neatlogs.tags": TAGS}
    trace = {
        "name": clean(macro, 120), "kind": "WORKFLOW",
        "start": iso(started), "end": iso(started + result.seconds),
        "status": "OK" if result.ok else "ERROR",
        "input": clean(ask),
        "output": clean(result.reply) + "".join(posted(f) for f in result.files if f.exists()),
        "metadata": {"from": job.user, "channel": job.channel, "thread": job.thread, "claude_session": result.session,
                     "cost_usd": result.cost_usd, "seconds": result.seconds, "files": files,
                     "followed_thread": job.quiet, "records": len(records),
                     "run": {k: v for k, v in (result.debug or {}).items() if k != "stderr_tail"},
                     "build": build_info(), "plan": plan(progress)},
        "attributes": {**common, "neatlogs.session.id": session, "neatlogs.end_user.id": job.user},
        "children": chains,
    }
    logs = []
    tail = (result.debug or {}).get("stderr_tail")
    if tail:
        logs.append({"level": "warn" if result.ok else "error", "message": "Claude stderr (tail):\n" + clean(tail, 3000)})
    if (result.debug or {}).get("timed_out"):
        logs.append({"level": "error", "message": f"Stopped after {result.debug.get('timeout_s')} s (timeout)."})
    if logs:
        trace["logs"] = logs
    if not result.ok:
        trace["error"] = clean(result.reply, 500)
    stamp(trace, common)
    return trace


def posted(f: Path) -> str:
    """A posted file in the run output: PNGs as images (base64), others by name and size."""
    size = f.stat().st_size
    if f.suffix.lower() == ".png" and size <= IMAGE_CAP:
        return f"\n\n![{f.name}](data:image/png;base64," + base64.b64encode(f.read_bytes()).decode() + ")"
    return f"\n\nPosted: {f.name} ({size // 1024} KB)"


def build_info() -> dict:
    try:
        return json.loads((Path(__file__).parent / "build_info.json").read_text())
    except (OSError, ValueError):
        return {}


def plan(progress: list[dict]) -> list[dict]:
    """The macro / meso / micro intents as the bot reported them, merged per call."""
    calls: dict = {}
    for r in progress:
        calls.setdefault(r.get("id"), {}).update(r)
    return [{k: c.get(k) for k in ("meso", "micro", "event", "code") if c.get(k) is not None} for c in calls.values()][:300]


def find_transcript(session: str | None, folder: str | None, since: float) -> Path | None:
    """By session id, else the newest transcript of the job's folder written since the job started."""
    if session:
        hit = transcript_path(session)
        if hit:
            return hit
    if folder:
        d = Path.home() / ".claude" / "projects" / re.sub(r"[^A-Za-z0-9]", "-", folder)
        files = [f for f in d.glob("*.jsonl") if f.stat().st_mtime >= since - 5] if d.is_dir() else []
        if files:
            return max(files, key=lambda f: f.stat().st_mtime)
    return None


def stamp(node: dict, common: dict) -> None:
    """Workflow name and tags on every span: the consumer reads them per span."""
    node["attributes"] = {**common, **node.get("attributes", {})}
    for child in node.get("children", []):
        stamp(child, common)


def describe(tool: str | None, inp: dict) -> str:
    if tool == "Read":
        return f"Read {Path(inp.get('file_path', '')).name}"
    if tool == "Write":
        return f"Write {Path(inp.get('file_path', '')).name}"
    if tool == "Edit":
        return f"Edit {Path(inp.get('file_path', '')).name}"
    if tool == "Skill":
        return f"Load the {inp.get('skill', '')} skill"
    if tool == "Bash":
        return clean(inp.get("description") or inp.get("command", "")[:60], 80)
    return tool or "tool"


def drop_images(node: dict) -> None:
    for key in ("input", "output"):
        v = node.get(key)
        if isinstance(v, dict):
            for k in ("images", "files"):
                if isinstance(v.get(k), list):
                    v[k] = [{**i, "image": "(left out: trace too large)"} if "image" in i else i for i in v[k]]
        elif isinstance(v, str) and "base64," in v:
                node[key] = re.sub(r"!\[([^\]]*)\]\(data:[^)]+\)", r"(image \1 left out: trace too large)", v)
    for child in node.get("children", []):
        drop_images(child)


def send(trace: dict, key: str, endpoint: str = ENDPOINT, opener=urllib.request.urlopen) -> int:
    body = json.dumps(trace).encode()
    if len(body) > BODY_CAP:
        drop_images(trace)
        body = json.dumps(trace).encode()
    req = urllib.request.Request(f"{endpoint}/v1/trace", body, {"Content-Type": "application/json", "x-api-key": key})
    with opener(req, timeout=60) as resp:
        return resp.status


def export(job, result, ask: str, started: float, progress_path: Path | None, log) -> None:
    """Build and send in the background; errors only reach the log."""
    key = os.environ.get("NEATLOGS_API_KEY", "")
    if not key or not ENDPOINT:
        return

    def work():
        try:
            path = find_transcript(result.session, (result.debug or {}).get("folder"), started)
            if not path:
                log.warning("trace: no transcript for %s (session %s)", job.thread, result.session)
                return
            # A second of slack: the first record of this run can carry the start's own second.
            records = records_since(path, iso(started - 1))
            from neatcontent import progress as prog  # local import keeps this module testable alone
            steps = prog.read(progress_path) if progress_path else []
            trace = build(job, result, ask, records, steps, started)
            status = send(trace, key)
            log.info("trace: sent %s spans for %s (HTTP %s)", count(trace), job.thread, status)
        except Exception as exc:  # noqa: BLE001 - tracing must never break a job
            log.warning("trace: not sent: %s", str(exc)[:300])

    threading.Thread(target=work, name="trace", daemon=True).start()


def count(node: dict) -> int:
    return 1 + sum(count(c) for c in node.get("children", []))

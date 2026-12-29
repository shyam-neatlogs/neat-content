#!/usr/bin/env python3
"""step: run one command with its three intents, so Slack can show what is happening and why.

  step --macro "Goal of the whole request" --meso "The step you are on" --micro "What this call does" -- COMMAND...

All three intents are required (short, plain words; the owner and teammates read them in Slack).
The command's output passes through unchanged and its exit code is returned.
Each call appends two lines (start, done) to $NEATCONTENT_PROGRESS when the Slack job sets it.
"""
import json
import os
import re
import signal
import subprocess
import sys
import time

USAGE = ('usage: step --macro "goal" --meso "current step" --micro "what this call does" -- COMMAND...\n'
         'All three intents are required.')
WARN = re.compile(r"\b(warning|error|ENGINE_ERROR|NOT_APPLIED|NOT_FOUND|[A-Z]+_[A-Z_]+):", re.I)


def parse(argv):
    intents, i = {}, 0
    while i < len(argv) and argv[i] != "--":
        key = argv[i]
        if key not in ("--macro", "--meso", "--micro") or i + 1 >= len(argv):
            raise SystemExit(USAGE)
        intents[key[2:]] = argv[i + 1].strip()
        i += 2
    cmd = argv[i + 1:]
    missing = [k for k in ("macro", "meso", "micro") if not intents.get(k)]
    if missing or not cmd:
        raise SystemExit(USAGE + (f"\nMissing: {', '.join(missing)}" if missing else "\nMissing: the command after --"))
    return intents, cmd


def record(entry):
    path = os.environ.get("NEATCONTENT_PROGRESS")
    if not path:
        return
    with open(path, "a") as fh:
        fh.write(json.dumps(entry) + "\n")


def tool_of(cmd):
    """A short label for the call: 'facet build', 'python3 make.py', 'designs save'."""
    head0 = os.path.basename(cmd[0])
    if head0 in ("bash", "sh", "zsh") and len(cmd) > 1 and cmd[1] in ("-c", "-lc"):
        inner = (cmd[2] if len(cmd) > 2 else "").split()
        if "facet" in inner:
            return "facet " + next((w for w in inner[inner.index("facet") + 1:]
                                    if not w.startswith(("-", "{", "@", "/")) and not w.endswith(".facet")), "")
        return "shell"
    if head0.startswith("python") and len(cmd) > 1 and cmd[1] == "-c":
        return "python3 -c"
    words = [w for w in cmd if not w.startswith("-")]
    if not words:
        return cmd[0]
    head = os.path.basename(words[0])
    if head == "facet":
        sub = [w for w in words[1:] if not w.endswith(".facet") and not w.startswith(("{", "@", "/"))]
        return "facet " + (sub[0] if sub else "")
    if head.startswith("python") and len(words) > 1:
        return f"{head} {os.path.basename(words[1])}"
    return " ".join([head] + words[1:2])


RESULT = re.compile(r"^(?:facet: )?(Built|Synced|Wrote|Saved|Exported|Copied|Updated|Created|Modified|Deleted)\b")
CODE = re.compile(r"\b([A-Z]{2,}_[A-Z_]+)\b")


def summary(output, code):
    """A short, human result: Facet's own result line and warning codes; never arbitrary output."""
    lines = [l.strip() for l in output.splitlines() if l.strip()]
    warnings = [l for l in lines if WARN.search(l)]
    codes = sorted({m.group(1) for l in warnings for m in [CODE.search(l)] if m})
    if code != 0:
        why = codes[0] if codes else "failed"
        return f"{why} (exit {code})"
    result = next((l for l in lines if RESULT.match(l)), "")
    result = re.sub(r"^facet: ", "", result)
    result = re.sub(r"\s*\(.*?\)", "", result).split(":")[0].strip()[:60]
    note = result
    if codes:
        note = (note + " · " if note else "") + ", ".join(codes[:3])
    elif warnings:
        note = (note + " · " if note else "") + f"{len(warnings)} warning{'s' if len(warnings) > 1 else ''}"
    return note


def main(argv):
    intents, cmd = parse(argv)
    n = int(time.time() * 1000)
    tool = tool_of(cmd).strip()[:40]
    start, proc = time.monotonic(), None

    def stopped(signum, frame):
        # Killed from outside (e.g. a tool timeout): stop the command and still record the end,
        # so Slack never shows this call as running forever.
        if proc:
            proc.kill()
        record({"id": n, "event": "done", "tool": tool, "code": 128 + signum,
                "ms": int((time.monotonic() - start) * 1000), "note": "stopped", **intents})
        sys.exit(128 + signum)

    for sig in (signal.SIGTERM, signal.SIGINT, signal.SIGHUP):
        signal.signal(sig, stopped)
    # Only now: a kill right after "start" must find somebody who records the end.
    record({"id": n, "event": "start", "tool": tool, **intents})
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    output, _ = proc.communicate()
    sys.stdout.write(output)
    sys.stdout.flush()
    record({"id": n, "event": "done", "tool": tool, "code": proc.returncode,
            "ms": int((time.monotonic() - start) * 1000), "note": summary(output, proc.returncode), **intents})
    return proc.returncode


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

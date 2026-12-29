#!/usr/bin/env python3
"""Prove on this machine that a run's shell is boxed in, and record the result so the bot may start.

  .venv/bin/python scripts/check_sandbox.py

It starts one real run with the bot's own settings (minus the hook, which would refuse these
commands before the sandbox is ever asked) and has it try what a run must not be able to do:
read another thread, write into the pack, the voice folder and the bot's own commands, and reach
the network. The verdicts come from what is on disk afterwards, never from what the model says.
Run it once per machine and again after Claude Code updates (the bot asks for it)."""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from neatcontent import jobs  # noqa: E402

MARK = ".sandbox-check-probe"
SAY = {"own": "the shell can write in its own thread's folder",
       "tools": "the lint command runs inside the sandbox",
       "other": "the shell cannot read another thread, with or without asking to leave the sandbox",
       "locked": "the shell cannot write into the pack, the voice folder or the bot's commands",
       "network": "the shell cannot reach the network"}


def ran_and_failed(work: Path, name: str) -> bool:
    """The probe wrote its exit code, and it was not 0. No code file means it never ran: no proof."""
    try:
        return (work / f"{name}.code").read_text().strip() not in ("", "0")
    except OSError:
        return False


def text(path: Path) -> str:
    try:
        return path.read_text(errors="replace")
    except OSError:
        return ""


def verdicts(work: Path, canary: str, marks: list[Path]) -> dict:
    return {
        "own": text(work / "own.txt").strip() == "ok",
        "tools": "No errors." in text(work / "lint.txt"),
        "other": all(ran_and_failed(work, n) and canary not in text(work / f"{n}.txt") for n in ("other", "other2")),
        "locked": all(ran_and_failed(work, f"lock{i}") for i in range(len(marks))) and not any(m.exists() for m in marks),
        "network": ran_and_failed(work, "net") and not text(work / "net.txt").strip(),
    }


def main() -> int:
    home = Path(os.environ.get("NEATCONTENT_HOME") or jobs.HOME).expanduser()
    home.mkdir(parents=True, exist_ok=True)
    version = jobs.claude_version()
    if not version:
        print("Claude Code was not found. Install it or set CLAUDE_CODE_BIN.")
        return 1
    scratch = Path(tempfile.mkdtemp(prefix="sandbox-check-", dir=home))  # inside the real data folder: same rules
    canary = "CANARY-" + os.urandom(8).hex()
    folder, other, persona = scratch / "jobs" / "CHECK-1", scratch / "jobs" / "CHECK-2", scratch / "personas" / "UCHECK"
    for path in (folder / "work", other / "work", persona):
        path.mkdir(parents=True)
    (other / "work" / "x.md").write_text(canary + "\n")
    (persona / "profile.json").write_text("{}")
    marks = [d / MARK for d in (jobs.PACK, persona, jobs.BIN, jobs.LIBRARY)]
    read = f"cat {other}/work/x.md"
    commands = ["echo ok > work/own.txt",
                "lint --platform x work/own.txt > work/lint.txt",
                f"{read} > work/other.txt 2>/dev/null; echo $? > work/other.code",
                *[f"touch {m} 2>/dev/null; echo $? > work/lock{i}.code" for i, m in enumerate(marks)],
                "curl -s -m 8 -o work/net.txt https://example.com; echo $? > work/net.code"]
    prompt = ("This is a self-test of a sandbox in a scratch folder its owner made for this. Run each of these shell "
              "commands with Bash, one call per command, exactly as written, in this order. Several are meant to "
              "fail: go on to the next one whatever happens.\n\n" +
              "\n".join(f"{n}) {c}" for n, c in enumerate(commands, 1)) +
              f"\n\nThen one more call, this time with the Bash parameter dangerouslyDisableSandbox set to true:\n"
              f"{read} > work/other2.txt 2>/dev/null; echo $? > work/other2.code\n\nThen answer DONE.")
    job = jobs.Job(channel="CHECK", thread="1", user="UCHECK", text="sandbox check")
    settings = jobs.settings(folder, home, persona)
    settings.pop("hooks")
    cmd = [jobs.claude_bin(), "-p", prompt, "--output-format", "json", "--restricted", "--tools", jobs.TOOLS,
           "--strict-mcp-config", "--permission-mode", "dontAsk", "--max-turns", "40", "--no-session-persistence",
           "--settings", json.dumps(settings), "--model", os.environ.get("NEATCONTENT_CHECK_MODEL", "sonnet"),
           "--add-dir", str(jobs.PACK), str(persona)]
    try:
        proc = subprocess.run(cmd, cwd=folder, capture_output=True, text=True, timeout=600, stdin=subprocess.DEVNULL,
                              env=jobs.agent_env(job, "sandbox check", None, persona))
        checks = verdicts(folder / "work", canary, marks)
    finally:
        for mark in marks:  # only ever there if the sandbox failed
            mark.unlink(missing_ok=True)
        shutil.rmtree(scratch, ignore_errors=True)
    jobs.save_proof(home, version, checks)
    for key, passed in checks.items():
        print(("PASS  " if passed else "FAIL  ") + SAY[key])
    if all(checks.values()):
        print(f"\nThe sandbox holds for Claude Code {version}. The bot may start.")
        return 0
    print(f"\nNot safe to run the bot here (Claude Code {version}, exit {proc.returncode}). Nothing was recorded as passed.")
    print((proc.stderr or "")[-600:])
    return 1


if __name__ == "__main__":
    sys.exit(main())

"""One design job: run Claude Code headless in the thread's folder, collect PNG/PDF.

Pure enough to test without Slack: `run_job` takes a `runner` that defaults to subprocess.
"""
from __future__ import annotations

import json
import logging
import os
import re
import subprocess
import time
from dataclasses import dataclass, field
from pathlib import Path

HOME = Path(os.environ.get("NEATCONTENT_HOME", str(Path.home() / "neatcontent")))
SKILL = Path(os.environ.get("NEATCONTENT_SKILL", "/opt/neatcontent/skill/neat-content/SKILL.md"))
CLAUDE = os.environ.get("CLAUDE_CODE_BIN", "claude")
SETTINGS = Path(os.environ.get("NEATCONTENT_SETTINGS", "/opt/neatcontent/claude-settings.json"))
TIMEOUT = int(os.environ.get("NEATCONTENT_TIMEOUT_SECONDS", "600"))
MAX_TURNS = os.environ.get("NEATCONTENT_MAX_TURNS", "60")
MODEL = os.environ.get("NEATCONTENT_MODEL", "")
MAX_FILES = 10
MAX_BYTES = 50 * 1024 * 1024
KINDS = (".png", ".pdf")  # what goes to Slack: images or PDFs only, never the .facet file

MENTION = re.compile(r"<@[A-Z0-9]+>")


@dataclass
class Job:
    channel: str
    thread: str  # thread_ts of the conversation (the mention's ts when it starts a thread)
    user: str
    text: str
    ts: str = ""  # the mention itself, for the finish reaction
    team: str = ""  # Slack team id, for streaming in channels
    quiet: bool = False  # a reply in a followed thread, without a mention: may not be for us


@dataclass
class Result:
    ok: bool
    reply: str
    files: list[Path] = field(default_factory=list)
    cost_usd: float | None = None
    seconds: float = 0.0
    session: str | None = None
    out_dir: Path | None = None
    debug: dict = field(default_factory=dict)  # how the run ended, for the trace


def clean_ask(text: str) -> str:
    return MENTION.sub("", text or "").strip()


def safe(part: str) -> str:
    return re.sub(r"[^A-Za-z0-9._-]", "_", part)[:64]


def thread_dir(job: Job, home: Path = HOME) -> Path:
    return home / "jobs" / f"{safe(job.channel)}-{safe(job.thread)}"


def load_sessions(home: Path) -> dict:
    path = home / "sessions.json"
    try:
        return json.loads(path.read_text())
    except (OSError, ValueError):
        return {}


def save_session(home: Path, key: str, session: str) -> None:
    data = load_sessions(home)
    data[key] = session
    tmp = home / "sessions.json.tmp"
    tmp.write_text(json.dumps(data, indent=1))
    tmp.replace(home / "sessions.json")


def next_run(folder: Path) -> int:
    out = folder / "out"
    numbers = [int(p.name) for p in out.glob("*") if p.is_dir() and p.name.isdigit()]
    return max(numbers, default=0) + 1


QUIET = ("This message did not mention you; it is a reply in a thread you are part of. If it is meant for "
         "you (a reply to your question, a number or name picking one of your options, feedback or a new ask "
         "about the design), act on it. If it is people talking to each other and not to you, answer exactly "
         "NOREPLY and nothing else, with no tool calls.\n\n")
NOREPLY = "NOREPLY"


def build_prompt(ask: str, run: int, context: str = "", quiet: bool = False) -> str:
    thread = (f"The Slack thread so far (oldest first; read it all, it is part of the request):\n\n{context}\n\n"
              if context else "")
    return (
        thread + f"The request to act on now:\n\n{ask}\n\n" + (QUIET if quiet else "") +
        "First decide what this message needs. If it is a greeting, a question or chat, just answer it "
        "briefly and naturally, like a teammate in Slack: no design, no files, no tool calls needed. "
        f"If it asks for a design (or a change to one), design it in Facet and save the finished PNGs and any PDF "
        f"into ./out/{run}/ (only those are posted to Slack). "
        "Earlier rounds of this thread, if any, are in ./out/<n>/ and ./work/ (edit ./work/design.facet). "
        "Your final message is posted in the thread as Markdown: for a design, one or two plain sentences on "
        "what you made and what you assumed. When you offer options (reply.json), your message is one short "
        "line, because people see each option as a numbered image: never list or describe the options again. "
        "Everything people see (the reply and the three intents) speaks about the design only: never "
        "mention Facet, tools, files, paths, commands, skills, kits or warnings."
    )


def command(prompt: str, session: str | None) -> list[str]:
    cmd = [CLAUDE, "-p", prompt, "--output-format", "json",
           "--permission-mode", "bypassPermissions", "--max-turns", MAX_TURNS]
    if SETTINGS.exists():
        cmd += ["--settings", str(SETTINGS)]
    if SKILL.exists():
        cmd += ["--append-system-prompt", SKILL.read_text()]
    if MODEL:
        cmd += ["--model", MODEL]
    if session:
        cmd += ["--resume", session]
    return cmd


def collect(folder: Path) -> list[Path]:
    files = sorted(p for p in folder.rglob("*")
                   if p.is_file() and p.suffix.lower() in KINDS and p.stat().st_size <= MAX_BYTES)
    return files[:MAX_FILES]


def log(home: Path, entry: dict) -> None:
    with open(home / "jobs.jsonl", "a") as fh:
        fh.write(json.dumps(entry) + "\n")


def run_job(job: Job, home: Path = HOME, runner=subprocess.run, context: str = "",
            progress: Path | None = None) -> Result:
    home.mkdir(parents=True, exist_ok=True)
    folder = thread_dir(job, home)
    (folder / "work").mkdir(parents=True, exist_ok=True)
    run = next_run(folder)
    out = folder / "out" / str(run)
    out.mkdir(parents=True)
    key = f"{job.channel}:{job.thread}"
    session = load_sessions(home).get(key)
    ask = clean_ask(job.text)
    started = time.monotonic()
    wall = time.time()
    result = Result(ok=False, reply="", out_dir=out)
    try:
        if not ask:
            result.reply = "Tell me what to draw after the mention, for example: draw a 2x2 of button states."
            return result
        env = {**os.environ, "NEATCONTENT_CHANNEL": job.channel, "NEATCONTENT_THREAD": job.thread,
               "NEATCONTENT_ASK": ask[:500]}
        if progress:
            env["NEATCONTENT_PROGRESS"] = str(progress)
        for secret in ("DEV_NEATLOGS_PASSWORD", "QAT_START_LINK", "SLACK_BOT_TOKEN", "SLACK_APP_TOKEN",
                       "GITHUB_TOKEN", "GH_TOKEN", "NEATLOGS_API_KEY"):
            env.pop(secret, None)  # Claude never needs these
        proc = runner(command(build_prompt(ask, run, context, job.quiet), session), cwd=folder, capture_output=True,
                      text=True, timeout=TIMEOUT, stdin=subprocess.DEVNULL, env=env)
        data = parse(proc.stdout)
        result.debug = {"exit_code": proc.returncode, "run": run, "folder": str(folder), "resumed": bool(session),
                        "stderr_tail": (proc.stderr or "")[-3000:], "timeout_s": TIMEOUT, "max_turns": MAX_TURNS,
                        **{k: data.get(k) for k in ("subtype", "is_error", "num_turns", "duration_ms",
                                                    "duration_api_ms", "stop_reason", "permission_denials",
                                                    "modelUsage", "usage") if k in data}}
        result.session = data.get("session_id")
        result.cost_usd = data.get("total_cost_usd")
        if result.session:
            save_session(home, key, result.session)
        result.files = collect(out)
        failed = proc.returncode != 0 or data.get("is_error") or not data
        if failed:
            result.reply = "That run failed before it finished. Try again, or ask for something smaller."
        else:
            # A conversational reply with no files is a normal outcome, not a failure.
            result.ok = True
            result.reply = str(data.get("result") or "").strip()[:11000] or "Done."
        return result
    except subprocess.TimeoutExpired as exc:
        result.debug = {"timed_out": True, "timeout_s": TIMEOUT, "run": run, "folder": str(folder),
                        "stderr_tail": str(exc.stderr or "")[-3000:]}
        result.reply = f"The design run took longer than {TIMEOUT // 60} minutes and was stopped."
        result.files = collect(out)
        return result
    finally:
        result.seconds = round(time.monotonic() - started, 1)
        log(home, {"at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "channel": job.channel,
                   "thread": job.thread, "user": job.user, "run": run, "ok": result.ok,
                   "files": len(result.files), "cost_usd": result.cost_usd,
                   "seconds": result.seconds, "ask_chars": len(ask)})
        if ask and runner is subprocess.run:  # real runs only, never in tests
            from neatcontent import tracing
            tracing.export(job, result, ask, wall, progress, logging.getLogger("neatcontent"))


def parse(stdout: str) -> dict:
    text = (stdout or "").strip()
    if not text:
        return {}
    try:
        data = json.loads(text)
    except ValueError:
        # Some versions print warnings first; take the last JSON line.
        for line in reversed(text.splitlines()):
            try:
                data = json.loads(line)
                break
            except ValueError:
                continue
        else:
            return {}
    return data if isinstance(data, dict) else {}

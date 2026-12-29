"""One content job: run Claude Code headless in the thread's folder, collect the files to post.

Pure enough to test without Slack: `run_job` takes a `runner` that defaults to subprocess.
"""
from __future__ import annotations

import json
import logging
import os
import re
import subprocess
import threading
import time
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]  # the repo on a laptop, /opt/neatcontent on the server
HOME = Path(os.environ.get("NEATCONTENT_HOME", str(Path.home() / "neatcontent")))
SKILL = Path(os.environ.get("NEATCONTENT_SKILL", str(ROOT / "skill" / "neat-content" / "SKILL.md")))
PACK = Path(os.environ.get("NEATCONTENT_PACK", str(ROOT / "pack")))  # company facts, voice, platform rules
HOOK = Path(os.environ.get("NEATCONTENT_HOOK", str(ROOT / "library" / "require_step.py")))
BIN = Path(os.environ.get("NEATCONTENT_BIN", str(ROOT / "bin")))  # `step` and the other commands
CLAUDE = os.environ.get("CLAUDE_CODE_BIN", "claude")
TOOLS = "Read,Write,Edit,Glob,Grep,Bash"
TIMEOUT = int(os.environ.get("NEATCONTENT_TIMEOUT_SECONDS", "600"))
MAX_TURNS = os.environ.get("NEATCONTENT_MAX_TURNS", "60")
MODEL = os.environ.get("NEATCONTENT_MODEL", "")
MAX_FILES = 10
MAX_BYTES = 50 * 1024 * 1024
KINDS = (".md", ".txt", ".png", ".pdf", ".mp4")  # what goes to Slack; working files stay in ./work/
# Names that mark a secret. Claude's own sign-in (ANTHROPIC_*, CLAUDE_*) is the only exception.
SECRET_NAME = re.compile(r"TOKEN|SECRET|PASSWORD|PASSWD|CREDENTIAL|API_KEY|PRIVATE_KEY|DATABASE_URL|_DSN$|QAT_START_LINK")
KEEP_NAME = re.compile(r"^(ANTHROPIC_|CLAUDE_)")

MENTION = re.compile(r"<@[A-Z0-9]+>")


@dataclass
class Job:
    channel: str
    thread: str  # thread_ts of the conversation (the mention's ts when it starts a thread)
    user: str
    text: str
    user_name: str = ""  # what people call the requester; filled in by the listener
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
    drafts: dict = field(default_factory=dict)  # platform -> the text written this run (work/<platform>.md)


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


SESSIONS = threading.Lock()  # more than one run may finish at once (the blind test, later more workers)


def save_session(home: Path, key: str, session: str) -> None:
    with SESSIONS:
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
         "about the draft), act on it. If it is people talking to each other and not to you, answer exactly "
         "NOREPLY and nothing else, with no tool calls.\n\n")
NOREPLY = "NOREPLY"


def persona_dir(home: Path, user: str) -> Path | None:
    """The asker's voice folder, when one has been built for them. Keyed by Slack user ID."""
    folder = Path(home) / "personas" / safe(user)
    return folder if user and (folder / "profile.json").exists() else None


def build_prompt(ask: str, run: int, context: str = "", quiet: bool = False, requester: str = "",
                 user: str = "", persona: Path | None = None) -> str:
    thread = (f"The Slack thread so far (oldest first; read it all, it is part of the request):\n\n{context}\n\n"
              if context else "")
    voice = (f"A personal voice is set up for them in {persona}: load it with the voice command before "
             "you write, and write as them." if persona else
             "No personal voice is set up for them, so write in the company voice from the pack.")
    who = f"Asked by: {requester or user} (Slack ID {user}). {voice}\n\n" if user or requester else ""
    who += f"The pack (company facts, company voice, platform rules) is the folder {PACK}.\n\n"
    return (
        thread + f"The request to act on now:\n\n{ask}\n\n" + who + (QUIET if quiet else "") +
        "First decide what this message needs. If it is a greeting, a question or chat, just answer it "
        "briefly and naturally, like a teammate in Slack: no files, no tool calls needed. "
        "If it asks for a post, a thread, a blog, a script or a change to one, write it as your skill says. "
        "A short piece goes in your final message, each post in its own code block so it can be copied as is. "
        f"A long piece (a blog, a script, a set of posts) is saved as Markdown into ./out/{run}/ "
        "(the files there are posted to Slack) with a two-line summary in your message. "
        "Earlier rounds of this thread, if any, are in ./out/<n>/ and ./work/. "
        "Your final message is posted in the thread as Markdown. When you offer options (reply.json), your "
        "message is one short line, because people see the options as buttons. "
        "Everything people see (the reply and the three intents) speaks about the writing only: never "
        "mention tools, files, paths, commands, skills or warnings."
    )


def settings(folder: Path) -> dict:
    """What this one run may do: read (the file tools are confined to the folder and --add-dir),
    write only inside the thread's folder, and run shell commands only through the step hook, sandboxed."""
    return {
        "hooks": {"PreToolUse": [{"matcher": "Bash", "hooks": [
            {"type": "command", "command": f"python3 {HOOK}"}]}]},
        "permissions": {"allow": ["Read", "Glob", "Grep", f"Edit(/{folder}/**)", f"Write(/{folder}/**)", "Bash"]},
        "sandbox": {"enabled": True},
    }


def command(prompt: str, session: str | None, folder: Path, extra_dirs: tuple = ()) -> list[str]:
    cmd = [CLAUDE, "-p", prompt, "--output-format", "json",
           "--restricted", "--tools", TOOLS, "--strict-mcp-config", "--permission-mode", "dontAsk",
           "--max-turns", MAX_TURNS, "--settings", json.dumps(settings(folder))]
    if SKILL.exists():
        cmd += ["--append-system-prompt", SKILL.read_text()]
    if MODEL:
        cmd += ["--model", MODEL]
    if session:
        cmd += ["--resume", session]
    cmd += ["--add-dir", str(PACK), *[str(d) for d in extra_dirs]]  # last: it takes several values
    return cmd


def agent_env(job: Job, ask: str, progress: Path | None, persona: Path | None = None) -> dict:
    """The environment Claude runs in: ours, minus anything that looks like a secret."""
    env = {k: v for k, v in os.environ.items() if KEEP_NAME.match(k) or not SECRET_NAME.search(k)}
    env.update(NEATCONTENT_CHANNEL=job.channel, NEATCONTENT_THREAD=job.thread, NEATCONTENT_USER=job.user,
               NEATCONTENT_ASK=ask[:500], PATH=str(BIN) + os.pathsep + env.get("PATH", ""))
    env["NEATCONTENT_PACK"] = str(PACK)
    env.pop("NEATCONTENT_PERSONA", None)
    if persona:
        env["NEATCONTENT_PERSONA"] = str(persona)
    if progress:
        env["NEATCONTENT_PROGRESS"] = str(progress)
    return env


def drafts_since(work: Path, since: float) -> dict:
    """The drafts this run wrote or changed, by platform (the file's name)."""
    out = {}
    for path in sorted(work.glob("*.md")):
        if path.stat().st_mtime >= since - 1 and path.stat().st_size <= 200_000:
            out[path.stem.lower()] = path.read_text()
    return out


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
    key = f"{job.channel}:{job.thread}:{job.user}"  # one session per thread and person: voices never mix
    session = load_sessions(home).get(key)
    ask = clean_ask(job.text)
    started = time.monotonic()
    wall = time.time()
    result = Result(ok=False, reply="", out_dir=out)
    try:
        if not ask:
            result.reply = "Tell me what to write after the mention, for example: write an X post about replay."
            return result
        persona = persona_dir(home, job.user)
        prompt = build_prompt(ask, run, context, job.quiet, job.user_name, job.user, persona)
        proc = runner(command(prompt, session, folder, (persona,) if persona else ()), cwd=folder,
                      capture_output=True, text=True, timeout=TIMEOUT, stdin=subprocess.DEVNULL,
                      env=agent_env(job, ask, progress, persona))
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
        result.drafts = drafts_since(folder / "work", wall)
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
        result.reply = f"That run took longer than {TIMEOUT // 60} minutes and was stopped."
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

"""Listen to a Claude run while it works and write down, in plain words, what it is doing.

The notes go to the same progress file `step` writes to, so Slack shows them the same way. A film plan
shows up shot by shot while it is being written. Only our own words and the shots of the plan are
shown: never thinking, tool input or output.
"""
from __future__ import annotations

import json
import os
import signal
import subprocess
import tempfile
import threading
from pathlib import Path

GUIDES = {"film.md": "Read how we make films", "company.md": "Read what neatlogs does and may claim", "voice.md": "Read how neatlogs sounds",
          "x.md": "Read what works on X", "linkedin.md": "Read what works on LinkedIn", "blog.md": "Read what makes a good blog"}

PACK = {"screens": "Look at our real product screens", "docs": "Read our documentation", "skills": "Read a video skill", "platforms": "Read what works on each platform"}


def field(partial: str, name: str) -> str:
    """The text of one field from tool input that is still arriving."""
    at = partial.find(f'"{name}"')
    start = partial.find('"', partial.find(":", at)) + 1 if at >= 0 else 0
    if not start:
        return ""
    raw = partial[start:]
    end = 0
    while end < len(raw) and raw[end] != '"':
        step = 6 if raw[end:end + 2] == "\\u" else 2 if raw[end] == "\\" else 1
        if end + step > len(raw):
            break
        end += step
    try:
        return json.loads(f'"{raw[:end]}"', strict=False)
    except ValueError:
        return ""


def shots(plan: str, name: str = "tell") -> list[str]:
    """What happens in each shot that is complete so far."""
    out, at = [], 0
    while (at := plan.find(f'"{name}"', at)) >= 0:
        rest = plan[at:]
        close = rest.find(":")
        if close < 0:
            break  # its text has not arrived yet
        try:
            text, _ = json.JSONDecoder().raw_decode(rest[close + 1:].lstrip())
        except ValueError:
            break  # still being written
        if isinstance(text, str):
            out.append(" ".join(text.split()))
        at += len(name)
    return out


class Ear:
    def __init__(self, progress: Path, quiet: bool = False, film: bool = False, mark: str = "h", again: bool = False):
        self.progress, self.film, self.mark, self.again = progress, film, mark, again  # again: there is a film or a plan already
        self.silent = quiet  # an untagged reply may not be for us: nothing is shown until something is written
        self.blocks: dict = {}
        self.count, self.told, self.last = 0, 0, ""

    def note(self, meso: str, micro: str) -> None:
        if self.silent or self.last == meso + micro:
            return
        self.last = meso + micro
        self.count += 1
        base = {"id": f"{self.mark}{self.count}", "tool": "", "meso": meso, "micro": micro, **({"macro": "Change the film" if self.again else "Plan the film"} if self.film else {})}
        with open(self.progress, "a") as fh:
            fh.write(json.dumps({**base, "event": "start"}) + "\n" + json.dumps({**base, "event": "done", "code": 0, "ms": 0}) + "\n")

    def hear(self, said: dict) -> None:
        event = said.get("event") or {}
        kind, index = event.get("type"), event.get("index")
        if kind == "content_block_start":
            block = event.get("content_block") or {}
            self.blocks[index] = {"name": block.get("name", ""), "text": ""}
            if block.get("type") == "thinking" and self.film:
                self.note("Editor: look at what you want different", "Find the smallest change that does it") if self.again else self.note("Script: work out the story", "Find the idea, the turn and the ending" if not self.told else "Check the plan once more")
        elif kind == "content_block_delta" and index in self.blocks:
            block = self.blocks[index]
            block["text"] += (event.get("delta") or {}).get("partial_json") or ""
            if block["name"] == "Write":
                self.writing(block["text"])
        elif kind == "content_block_stop" and index in self.blocks:
            block = self.blocks.pop(index)
            path = field(block["text"], "file_path")
            name, ours = Path(path).name, next((said for part, said in PACK.items() if f"/pack/{part}/" in path), "")
            if block["name"] == "Read" and name.startswith("film-") and name.endswith(".jpg"):
                self.note("Editor: look at what you want different", "Look at every shot of the film")
            elif block["name"] == "Read" and ours:
                self.note("Read the guides", ours)
            elif block["name"] == "Read":
                self.note("Read the guides" if name in GUIDES else "Read what is in this thread", GUIDES.get(name, "Read an earlier version" if name.endswith((".json", ".md")) else "Look at the file you sent"))
            elif block["name"] == "Edit":
                self.silent = False
                self.note("Make your changes", "Change the plan" if name == "film.json" else "Change the draft")

    def writing(self, partial: str) -> None:
        name = Path(field(partial, "file_path")).name
        if not name or '"content"' not in partial:
            return
        self.silent = False
        if name == "change.json":
            seen = shots(field(partial, "content"), "why")
            for text in seen[self.told:]:
                self.note("Editor: change only what you named", text[:150])
            self.told = max(self.told, len(seen))
            return
        if name != "film.json":
            if name.endswith(".md"):
                self.note("Write the draft", "Write it out")
            return
        seen = shots(field(partial, "content"))
        if len(seen) < self.told:
            self.told = 0  # written again from the start
        for n in range(self.told, len(seen)):
            text = seen[n] if len(seen[n]) <= 110 else seen[n][:110].rsplit(" ", 1)[0] + "\u2026"
            self.note("Script: write the film, shot by shot", f"Shot {n + 1}: {text}")
        self.told = len(seen)


def run(cmd: list[str], ear: Ear, cwd: Path, env: dict, timeout: int) -> subprocess.CompletedProcess:
    """Like subprocess.run for a `claude -p` command, but listening while it works. stdout is the last line: the result."""
    at = cmd.index("--output-format")
    cmd = cmd[:at] + ["--output-format", "stream-json", "--verbose", "--include-partial-messages"] + cmd[at + 2:]
    late = threading.Event()
    with tempfile.TemporaryFile("w+") as errors:
        proc = subprocess.Popen(cmd, cwd=cwd, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=errors, text=True, start_new_session=True)

        def everything():
            """The run and whatever it started: a child left behind would hold the pipe open and we would wait for ever."""
            try:
                os.killpg(proc.pid, signal.SIGKILL)
            except (ProcessLookupError, PermissionError):
                proc.kill()

        def stop():
            late.set()
            everything()

        timer = threading.Timer(timeout, stop)
        timer.start()
        result = ""
        try:
            for line in proc.stdout:
                try:
                    event = json.loads(line)
                    if event.get("type") == "result":  # more lines can follow it
                        result = line
                    else:
                        ear.hear(event)
                except Exception:  # showing progress must never stop the work
                    pass
            code = proc.wait()
        finally:
            timer.cancel()
            if proc.poll() is None:
                everything()
            proc.stdout.close()
        errors.seek(0)
        said = errors.read()
    if late.is_set():
        raise subprocess.TimeoutExpired(cmd, timeout, stderr=said)
    return subprocess.CompletedProcess(cmd, code, result, said)

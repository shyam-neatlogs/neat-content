#!/usr/bin/env python3
"""Claude Code PreToolUse hook (Bash): the shell runs two commands only, each through `step` with
its three intents:

  step --macro ".." --meso ".." --micro ".." -- voice show --platform x [--topic ".."] [--kind orig] [--long] [-n 5]
  step --macro ".." --meso ".." --micro ".." -- lint --platform x work/x.md [more files in this folder]

Everything else is refused (exit 2): other programs, anything joined on with ; & | < >, anything the
shell would expand ($, backticks, globs, ~), and any path outside the thread's folder. Looking at
files is the job of the Read, Glob and Grep tools, which are confined to the right folders."""
import json
import re
import shlex
import sys

MESSAGE = ('The shell runs only these two commands here, one per call, nothing joined on:\n'
           '  step --macro "<goal of the whole request>" --meso "<the step you are on>" --micro "<what this call does>" '
           '-- voice show --platform x --topic "<topic>"\n'
           '  step --macro "..." --meso "..." --micro "..." -- lint --platform x work/x.md\n'
           'Use plain words in the quotes (no $, backticks or backslashes). To look at files use Read, Glob and '
           'Grep; to write them use Write and Edit.')
NEVER = set("$`\\\n\r")  # expanded even inside double quotes, or a second line
OUTSIDE = set(";&|<>(){}*?[]~!#")  # only safe inside quotes
PLATFORM = re.compile(r"[a-z]{1,20}")
PATH = re.compile(r"[A-Za-z0-9_][A-Za-z0-9._-]*(/[A-Za-z0-9_][A-Za-z0-9._-]*)*")
VOICE = {"--platform": PLATFORM, "--topic": re.compile(r"[^-].{0,200}|", re.S),
         "--kind": re.compile(r"orig|quote|reply"), "-n": re.compile(r"\d{1,2}")}


def plain(command):
    """True when the shell would read this exactly as shlex does: no expansion, nothing joined on."""
    quote = ""
    for ch in command:
        if ch in NEVER:
            return False
        if quote:
            if ch == quote:
                quote = ""
        elif ch in "'\"":
            quote = ch
        elif ch in OUTSIDE:
            return False
    return not quote


def voice_ok(words):
    if words[:1] != ["show"]:
        return False
    seen, i = set(), 1
    while i < len(words):
        key = words[i]
        if key == "--long" and key not in seen:
            i += 1
        elif key in VOICE and key not in seen and i + 1 < len(words) and VOICE[key].fullmatch(words[i + 1]):
            i += 2
        else:
            return False
        seen.add(key)
    return "--platform" in seen


def lint_ok(words):
    return (len(words) >= 3 and words[0] == "--platform" and bool(PLATFORM.fullmatch(words[1]))
            and all(PATH.fullmatch(w) and ".." not in w.split("/") for w in words[2:]))


def allowed(command):
    if not plain(command):
        return False
    try:
        words = shlex.split(command)
    except ValueError:
        return False
    if words[:1] != ["step"] or "--" not in words:
        return False
    cut = words.index("--")
    intents, inner = words[1:cut], words[cut + 1:]
    keys = intents[0::2]
    if len(intents) != 6 or sorted(keys) != ["--macro", "--meso", "--micro"] or not all(v.strip() for v in intents[1::2]):
        return False
    if inner[:1] == ["voice"]:
        return voice_ok(inner[1:])
    if inner[:1] == ["lint"]:
        return lint_ok(inner[1:])
    return False


def main():
    try:
        data = json.load(sys.stdin)
    except ValueError:
        return 0
    if data.get("tool_name") != "Bash":
        return 0
    tool_input = data.get("tool_input") or {}
    if tool_input.get("dangerouslyDisableSandbox") or tool_input.get("run_in_background"):
        print("Commands here always run in the sandbox and in the foreground.", file=sys.stderr)
        return 2
    if allowed(str(tool_input.get("command", ""))):
        return 0
    print(MESSAGE, file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())

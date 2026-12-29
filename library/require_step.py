#!/usr/bin/env python3
"""Claude Code PreToolUse hook (Bash): every command that does work must go through `step` with
its three intents. Read-only looks (ls, cat, grep, ...) pass. Exit 2 blocks the call and tells
Claude how to wrap it."""
import json
import re
import sys

READ_ONLY = {"ls", "cat", "head", "tail", "grep", "rg", "find", "wc", "file", "pwd", "echo", "sed",
             "awk", "sort", "uniq", "jq", "stat", "du", "tree", "which", "date", "mkdir", "true",
             "test", "[", "diff", "less", "cd", "cp", "mv", "rm", "touch", "chmod"}
# Paths and names that hold secrets on the server or on a laptop running the bot.
SECRET = re.compile(r"\.neatcontent-secrets|\.config/(secrets|gh)|\.ssh/|\.aws/|\.env\b|\.netrc|security\s+find-|"
                    r"--show-token|auth token|\b[A-Z0-9_]*(TOKEN|API_KEY|PASSWORD|SECRET)[A-Z0-9_]*\b")
MESSAGE = ('Run this through step so Slack can show it:\n'
           '  step --macro "<goal of the whole request>" --meso "<the step you are on>" '
           '--micro "<what this call does>" -- <command>\n'
           'Keep the same macro for the whole request; change meso when you move to a new step.')


def first_words(command):
    for part in re.split(r"&&|\|\||;|\n|\|", command):
        words = part.strip().split()
        while words and re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*=\S*", words[0]):
            words = words[1:]  # VAR=value prefixes
        if words:
            yield words[0]


def allowed(command):
    words = list(first_words(command))
    if not words:
        return True
    if words[0] == "step":
        return True
    return all(w == "step" or w.split("/")[-1] in READ_ONLY for w in words)  # a look, then a step, is fine


def is_browser_look(command: str) -> bool:
    """agent-browser snapshot/get/screenshot only look; they need no step."""
    parts = command.split()
    return bool(parts) and parts[0] == "agent-browser" and any(
        p in ("snapshot", "get", "screenshot", "tab") for p in parts[1:8]) and not any(c in command for c in ";&|")


def main():
    try:
        data = json.load(sys.stdin)
    except ValueError:
        return 0
    if data.get("tool_name") != "Bash":
        return 0
    command = (data.get("tool_input") or {}).get("command", "")
    if SECRET.search(command):
        print("That holds a secret. Never read, print or forward it.", file=sys.stderr)
        return 2
    if allowed(command) or is_browser_look(command.strip()):
        return 0
    print(MESSAGE, file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())

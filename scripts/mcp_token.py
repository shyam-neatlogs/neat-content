#!/usr/bin/env python3
"""Make (or revoke) one person's token for the MCP server.

  .venv/bin/python scripts/mcp_token.py --user U123            make a token, valid 30 days
  .venv/bin/python scripts/mcp_token.py --user U123 --revoke   end every token of theirs

The token is written to a file only its owner can read and is never printed. The command to
connect Claude Code reads it from that file."""
from __future__ import annotations

import argparse
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from neatcontent import jobs, mcp  # noqa: E402
from neatcontent.store import Store  # noqa: E402


class Holder:  # the Api only needs the store here
    def __init__(self, home: Path):
        self.store = Store(home)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--user", required=True, help="Slack user ID")
    parser.add_argument("--home", default=os.environ.get("NEATCONTENT_HOME") or str(jobs.HOME))
    parser.add_argument("--dir", default=str(Path.home() / ".config" / "secrets" / "neat-content"))
    parser.add_argument("--port", default=os.environ.get("NEATCONTENT_MCP_PORT") or "8765")
    parser.add_argument("--days", type=float, default=30)
    parser.add_argument("--revoke", action="store_true")
    a = parser.parse_args(argv)
    if not re.fullmatch(r"[A-Z0-9]{2,20}", a.user):
        print("--user is a Slack user ID, like U0123ABCD.")
        return 1
    api = mcp.Api(Holder(Path(a.home).expanduser()))
    folder = Path(a.dir).expanduser()
    path = folder / f"mcp-{a.user}.token"
    if a.revoke:
        api.revoke(a.user)
        path.unlink(missing_ok=True)
        print(f"Every token of {a.user} is ended.")
        return 0
    folder.mkdir(parents=True, exist_ok=True)
    folder.chmod(0o700)
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w") as fh:
        fh.write(api.new_token(a.user, a.days) + "\n")
    path.chmod(0o600)
    print(f"Token for {a.user} saved in {path} (valid {a.days:g} days, readable only by you).")
    print("Connect Claude Code with:\n")
    print(f'  claude mcp add --transport http neat-content http://127.0.0.1:{a.port}/mcp '
          f'--header "Authorization: Bearer $(cat {path})"')
    return 0


if __name__ == "__main__":
    sys.exit(main())

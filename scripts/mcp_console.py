#!/usr/bin/env python3
"""Run the MCP server without Slack, to try it from Claude Code on this machine.

  NEATCONTENT_HOME=~/neat-content/data .venv/bin/python scripts/mcp_console.py --port 8765

What the bot would post in Slack is printed here instead. Make a token first with
scripts/mcp_token.py. The same jobs, voices, checks and sandbox as the Slack bot."""
from __future__ import annotations

import argparse
import logging
import os
import sys
import threading
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
from ask import Console  # noqa: E402
from neatcontent import app, engine, jobs, mcp  # noqa: E402


class PilotConsole(Console):
    """Private single-user console. Keep review buttons in the CLI journal, never in another brief."""

    def __init__(self, names, history):
        super().__init__(names, history)
        self.threads = {}

    def chat_postMessage(self, **kw):
        ret = super().chat_postMessage(**kw)
        thread = kw.get("thread_ts") or ret["ts"]
        self.threads.setdefault((kw.get("channel"), thread), []).append(
            {"user": "BOT", "bot_id": "B1", "ts": ret["ts"], "text": kw.get("text", "")})
        return ret

    def conversations_replies(self, **kw):
        return {"messages": list(self.threads.get((kw["channel"], kw["ts"]), []))}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=int(os.environ.get("NEATCONTENT_MCP_PORT") or 8765))
    a = parser.parse_args()
    logging.basicConfig(level=logging.INFO, stream=sys.stdout, format="%(asctime)s %(levelname)s %(message)s")
    home = Path(os.environ.get("NEATCONTENT_HOME") or jobs.HOME).expanduser()
    problem = jobs.not_ready(home)
    if problem:
        print(problem)
        return 1
    (home / "cli").mkdir(parents=True, exist_ok=True)
    if engine.enabled() and len(app.allowed_users() or ()) != 1:
        parser.error("Set NEATCONTENT_ALLOWED_USERS to a single local user ID for the pilot console.")
    console = PilotConsole if engine.enabled() else Console
    bot = app.Bot(console({}, home / "cli" / "mcp-console.jsonl"), home)
    bot.me = "BOT"
    bot.local_console = True
    server = mcp.serve(mcp.Api(bot), a.port)
    threading.Thread(target=bot.worker, daemon=True, name="jobs").start()
    print(f"MCP on http://127.0.0.1:{a.port}/mcp (Ctrl-C to stop)", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())

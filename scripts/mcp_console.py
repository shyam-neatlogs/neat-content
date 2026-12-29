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
from neatcontent import app, jobs, mcp  # noqa: E402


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
    bot = app.Bot(Console({}, home / "cli" / "mcp-console.jsonl"), home)
    bot.me = "BOT"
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

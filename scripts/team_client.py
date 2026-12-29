"""Connect to a provisioned private endpoint without saving the personal bearer in Claude config."""

import argparse
import getpass
import json
import os
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path
from urllib.parse import urlsplit


def config(url):
    parts = urlsplit(url)
    if (
        not parts.hostname
        or parts.username is not None
        or parts.password is not None
        or parts.path != "/mcp"
        or parts.query
        or parts.fragment
        or not re.fullmatch(r"[A-Za-z0-9.\-:\[\]]+", parts.netloc)
        or (parts.scheme != "https" and not (parts.scheme == "http" and parts.hostname in ("127.0.0.1", "::1")))
    ):
        raise ValueError("Use a private HTTPS /mcp URL or a loopback HTTP tunnel.")
    return {
        "mcpServers": {
            "neat-content": {
                "type": "http",
                "url": url,
                "headers": {"Authorization": "Bearer ${NEAT_CONTENT_TOKEN}"},
            }
        }
    }


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def verify(url, token, expected):
    config(url)
    if not re.fullmatch(r"nc_[a-zA-Z0-9_-]{32,100}", token):
        raise ValueError("Expected a personal neat-content token.")
    request = urllib.request.Request(
        url,
        data=json.dumps(
            {"id": 1, "jsonrpc": "2.0", "method": "tools/call", "params": {"name": "whoami", "arguments": {}}}
        ).encode(),
        headers={"Content-Type": "application/json", "Authorization": "Bearer " + token},
    )
    try:
        with urllib.request.build_opener(NoRedirect).open(request, timeout=10) as response:
            result = json.loads(response.read(4096))["result"]
            owner = json.loads(result["content"][0]["text"])["slack_id"]
    except (OSError, ValueError, KeyError, TypeError, IndexError):
        raise ValueError("Could not confirm identity. Check the route, engine switch and token.") from None
    if owner != expected:
        raise ValueError("This token belongs to another Slack account.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--endpoint", default="http://127.0.0.1:8765/mcp")
    parser.add_argument("--user", required=True)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    try:
        settings = config(args.endpoint)
        if not sys.stdin.isatty():
            raise ValueError("Use an interactive terminal for your personal token.")
        token = getpass.getpass("Personal token for the approved endpoint (hidden) ")
        verify(args.endpoint, token, args.user)
    except ValueError as error:
        parser.error(str(error))
    if args.check:
        print("Personal MCP identity verified.")
        return
    os.chdir(Path(__file__).resolve().parents[1] / "clients" / "claude")
    os.execvpe(
        "claude",
        ["claude", "--strict-mcp-config", "--mcp-config", json.dumps(settings)],
        dict(os.environ, NEAT_CONTENT_TOKEN=token),
    )


if __name__ == "__main__":
    main()

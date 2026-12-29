#!/bin/sh
# Run the listener on a laptop. Socket Mode opens an outbound connection, so no public address is needed.
# Tokens come from a private file and are never printed.
set -eu
ROOT=$(cd "$(dirname "$0")/.." && pwd)
ENVFILE="${NEATCONTENT_ENV:-$HOME/.config/secrets/neat-content/slack.env}"
if [ ! -f "$ENVFILE" ]; then
  echo "Missing $ENVFILE. Create it with SLACK_BOT_TOKEN=... and SLACK_APP_TOKEN=... (see README.md)." >&2
  exit 1
fi
case "$(stat -f %Lp "$ENVFILE" 2>/dev/null || stat -c %a "$ENVFILE")" in
  600|400) ;;
  *) echo "$ENVFILE must be readable only by you: chmod 600 \"$ENVFILE\"" >&2; exit 1 ;;
esac
set -a; . "$ENVFILE"; set +a
export NEATCONTENT_HOME="${NEATCONTENT_HOME:-$HOME/neat-content/data}"
export NEATCONTENT_MODEL="${NEATCONTENT_MODEL:-sonnet}"
# On a laptop the runs use the owner's Claude sign-in, so only named people may ask. Slack user IDs, comma-separated.
: "${NEATCONTENT_ALLOWED_USERS:?Set NEATCONTENT_ALLOWED_USERS in $ENVFILE (Slack user IDs, comma-separated)}"
export NEATCONTENT_ALLOWED_USERS
mkdir -p "$NEATCONTENT_HOME"
cd "$ROOT"
exec .venv/bin/python -m neatcontent.app

#!/bin/bash
# Started (backgrounded) by ~/.agent37/hooks/post-restart.sh on every container start.
# Copies the baked skills into ~/.claude/skills, then keeps the Slack listener running.
set -u
HOME_DIR="${HOME:-/home/node}"
LOG_DIR="$HOME_DIR/neatcontent/logs"
mkdir -p "$LOG_DIR" "$HOME_DIR/.claude/skills"
for s in /opt/neatcontent/skills/*/ /opt/neatcontent/skill/*/; do
  name="$(basename "$s")"
  rm -rf "$HOME_DIR/.claude/skills/$name"
  cp -R "$s" "$HOME_DIR/.claude/skills/$name"
done

# The bot's memory: lasting preferences the owner states in Slack. Created once, kept on the disk.
MEM="$HOME_DIR/neatcontent/memory.md"
if [ ! -f "$MEM" ]; then
  printf '# What the owner has told the neat-content bot to remember\n\nOne dated line each. Newest last.\n\n' > "$MEM"
fi
mkdir -p "$HOME_DIR/library"

# Dev sign-in: keep it in a private file for dev-signin, out of the environment Claude sees.
if [ -n "${DEV_NEATLOGS_PASSWORD:-}" ]; then
  mkdir -p -m 700 "$HOME_DIR/.neatcontent-secrets"
  ( umask 077; {
      echo "DEV_NEATLOGS_URL=${DEV_NEATLOGS_URL:-https://dev.neatlogs.com}"
      echo "DEV_NEATLOGS_EMAIL=${DEV_NEATLOGS_EMAIL:-}"
      echo "DEV_NEATLOGS_PASSWORD=${DEV_NEATLOGS_PASSWORD}"
    } > "$HOME_DIR/.neatcontent-secrets/dev.env" )
fi
if [ -n "${QAT_START_LINK:-}" ]; then
  mkdir -p -m 700 "$HOME_DIR/.neatcontent-secrets"
  ( umask 077; printf '%s\n' "$QAT_START_LINK" > "$HOME_DIR/.neatcontent-secrets/qat-start-link" )
fi
# GitHub: a fine-grained, read-only token. gh keeps it; git reads through gh; Claude never sees the env.
if [ -n "${GITHUB_TOKEN:-}" ]; then
  printf '%s' "$GITHUB_TOKEN" | GITHUB_TOKEN= gh auth login --hostname github.com --git-protocol https --with-token \
    && gh auth setup-git --hostname github.com >/dev/null 2>&1 \
    || echo "gh sign-in failed" >> "$LOG_DIR/listener.log"
fi
unset DEV_NEATLOGS_PASSWORD QAT_START_LINK GITHUB_TOKEN

# The browser for agent-browser and Facet's page capture.
nohup /opt/neatcontent/boot/browser.sh >/dev/null 2>&1 &

# One listener only.
exec 9>"$HOME_DIR/neatcontent/listener.lock"
flock -n 9 || { echo "listener already running"; exit 0; }

export DISABLE_TELEMETRY=1 DISABLE_ERROR_REPORTING=1 CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC=1
export AGENT_BROWSER_EXECUTABLE_PATH=/usr/bin/chromium
cd /opt/neatcontent || exit 1
fails=0
while true; do
  start=$(date +%s)
  /opt/neatcontent/venv/bin/python -m neatcontent.app >>"$LOG_DIR/listener.log" 2>&1
  code=$?
  echo "$(date -u +%FT%TZ) listener exited $code" >>"$LOG_DIR/listener.log"
  if [ $(( $(date +%s) - start )) -gt 300 ]; then fails=0; else fails=$((fails + 1)); fi
  sleep $(( fails < 6 ? 5 * (fails + 1) : 60 ))
done

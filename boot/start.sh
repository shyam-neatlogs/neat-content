#!/bin/bash
# Started (in the background) by ~/.agent37/hooks/post-restart.sh on every boot of the machine.
# Keeps one Slack listener running. The listener itself refuses to start until the Slack tokens are
# set and the sandbox check has passed on this machine; the log says which is missing.
set -u
HOME_DIR="${HOME:-/home/node}"
export NEATCONTENT_HOME="${NEATCONTENT_HOME:-$HOME_DIR/neatcontent}"
export NEATCONTENT_MODEL="${NEATCONTENT_MODEL:-sonnet}"
LOG_DIR="$NEATCONTENT_HOME/logs"
mkdir -p "$LOG_DIR"

# One listener only.
exec 9>"$NEATCONTENT_HOME/listener.lock"
flock -n 9 || { echo "listener already running"; exit 0; }

# Claude Code must stay on the version the sandbox check passed on.
export DISABLE_AUTOUPDATER=1 DISABLE_TELEMETRY=1 DISABLE_ERROR_REPORTING=1 CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC=1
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

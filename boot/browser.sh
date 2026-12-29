#!/bin/bash
# A headless Chromium with a kept profile, on 127.0.0.1:9222, for agent-browser and `facet react dom --attach`.
# Started by start.sh; restarted if it dies. The profile (cookies of the dev sign-in) lives on the disk.
set -u
HOME_DIR="${HOME:-/home/node}"
PROFILE="$HOME_DIR/designbot/chrome"
LOG="$HOME_DIR/designbot/logs/chrome.log"
mkdir -p "$PROFILE"
exec 8>"$HOME_DIR/designbot/chrome.lock"
flock -n 8 || exit 0
while true; do
  rm -f "$PROFILE/SingletonLock"
  /usr/bin/chromium --headless=new --no-sandbox --disable-dev-shm-usage --disable-gpu \
    --remote-debugging-address=127.0.0.1 --remote-debugging-port=9222 \
    --remote-allow-origins=http://127.0.0.1:9222 \
    --user-data-dir="$PROFILE" --no-first-run --no-default-browser-check \
    --window-size=1440,900 about:blank >>"$LOG" 2>&1
  echo "$(date -u +%FT%TZ) chromium exited $?" >>"$LOG"
  sleep 5
done

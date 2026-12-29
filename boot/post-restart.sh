#!/bin/bash
# Installed at ~/.agent37/hooks/post-restart.sh by `agent37.py setup`.
# Runs synchronously at boot (300 s limit), so the listener is backgrounded.
nohup /opt/neatcontent/boot/start.sh >/dev/null 2>&1 &
exit 0

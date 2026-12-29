#!/bin/bash
# Installed at ~/.agent37/hooks/post-restart.sh by `agent37.py setup`.
# Runs at every boot with a five-minute limit, so the listener is started in the background.
nohup /opt/neatcontent/boot/start.sh >/dev/null 2>&1 &
exit 0

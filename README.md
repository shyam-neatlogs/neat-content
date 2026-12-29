# neat-content bot

A Slack bot that writes posts, threads, blogs and scripts in the voice of the person who asked.
Built the same way as designbot: a Slack Socket Mode listener that runs headless Claude Code once per request.

## Run it on a laptop

1. Create the Slack app from `slack-app-manifest.yaml` (the steps are at the top of that file).
2. Save the tokens in a private file:

       mkdir -p ~/.config/secrets/neat-content && chmod 700 ~/.config/secrets/neat-content
       printf 'SLACK_BOT_TOKEN=\nSLACK_APP_TOKEN=\nNEATCONTENT_ALLOWED_USERS=\n' > ~/.config/secrets/neat-content/slack.env
       chmod 600 ~/.config/secrets/neat-content/slack.env

   Open the file in an editor and fill in the three values. `NEATCONTENT_ALLOWED_USERS` is a comma-separated
   list of Slack user IDs.
3. `python3.12 -m venv .venv && .venv/bin/pip install -r requirements.txt`
4. `scripts/run-local.sh`

State (threads, sessions, personas, logs) lives in `~/neat-content/data`.

## What a run may do

Each request runs `claude -p` in the thread's own folder with `--restricted`, no connectors or plugins,
writes limited to that folder, and shell commands sandboxed and allowed only through `step`.
Secrets are removed from its environment.

## Tests

    .venv/bin/python -B -m unittest discover -s tests -t . -q

## Not adapted yet

`Dockerfile`, `context.py`, `agent37.py` and `boot/` are the designbot deploy files with names changed.
They still refer to design-tool parts and are reworked when the bot moves to its server.

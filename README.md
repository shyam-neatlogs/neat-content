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
4. `.venv/bin/python scripts/check_sandbox.py` (see "Checking the sandbox" below; the bot will not start without it)
5. `scripts/run-local.sh`

State (threads, sessions, personas, logs) lives in `~/neat-content/data`.

## What a run may do

Each request runs `claude -p` in the thread's own folder. Three layers keep it there:

- **File tools** (Read, Write, Edit, Glob, Grep): `--restricted` confines them to the thread's folder, the
  pack and the asker's voice folder. They write only in the thread's folder. No connectors, plugins or skills.
- **Shell**: a hook (`library/require_step.py`) lets exactly two commands through, `voice` and `lint`, each
  wrapped in `step`, with nothing joined on and no path outside the thread's folder.
- **Sandbox** under the shell: it cannot be switched off, cannot read the home folder or the bot's data
  (other threads, other people's voices, held-out posts), cannot write into the pack, the voice folder or the
  bot's own commands, and has no network.

The run's environment is a short allow-list (PATH, HOME, locale, proxy, Claude's own sign-in). The bot's
tokens never reach it. `reply.json` (written by the model) is read strictly and cannot carry Slack blocks:
every button in a thread is built by the bot, carries who it belongs to, and works only for that person.

## Checking the sandbox

    .venv/bin/python scripts/check_sandbox.py

One real run with the bot's own settings tries to read another thread, write into the pack, the voice
folder and the commands, and reach the network. The verdicts are read from disk, not from what the model
says. The result is saved in the data folder with the Claude Code version; the bot refuses to start
without a pass for the version installed, so run it again after Claude Code updates. It costs a few cents.

## Use it from Claude Code (MCP)

Set `NEATCONTENT_MCP_PORT` in the env file to serve the same bot at `http://127.0.0.1:<port>/mcp`
(this machine only). Each person uses their own token; a token is tied to their Slack ID, stored hashed
and valid for 30 days. The draft also arrives in their Slack DM.

## Tests

    .venv/bin/python -B -m unittest discover -s tests -t . -q

## Not adapted yet

`Dockerfile`, `context.py`, `agent37.py` and `boot/` are the designbot deploy files with names changed.
They still refer to design-tool parts and are reworked when the bot moves to its server.

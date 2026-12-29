# neat-content bot

A Slack bot that writes posts, threads, blogs and scripts in the voice of the person who asked.
Built the same way as designbot: a Slack Socket Mode listener that runs headless Claude Code once per request.

**Picking this up? Start with [HANDOVER.md](HANDOVER.md):** current status, every component, what is left and how to do it.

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

## On the server (Agent 37)

The bot runs on one small always-on Linux machine, signed in with a Claude account. The code is baked into a
private image under `/opt/neatcontent`, owned by root; the home folder is the disk and holds the bot's data
(`~/neatcontent`). The machine can reach Slack and Claude and nothing else, and has no public ports.

    export AGENT37_KEY_FILE=<private file with the workspace key>
    python3 -IB context.py                 # packs the files git tracks; prints the sha256
    python3 -IB agent37.py build SHA256    # free; a few minutes
    python3 -IB agent37.py create          # about $5 a month
    python3 -IB agent37.py login ID        # opens the machine's terminal: run `claude auth login` there
    python3 -IB agent37.py setup ID        # boot hook, tools, listener loop
    python3 -IB agent37.py voice ID USER   # copies one person's voice folder up
    python3 -IB agent37.py check ID        # tests and the real sandbox check, on the machine
    python3 -IB agent37.py slack ID        # Slack tokens from slack.env, then restarts

Do not run the listener on a laptop and on the server with the same Slack tokens: Slack would split the
messages between them. To ship a change: commit, `context.py`, `build`, `update ID REV`, `check ID`.
The Claude Code version is pinned in the `Dockerfile` and does not update itself.

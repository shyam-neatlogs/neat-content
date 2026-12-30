# Neat Content

**Turn a product update into a post or a short film in Slack.** An engineer can share the facts once, ask for a draft in their own voice and revise it in the same thread. The author decides what to publish.

Built by **Shyam Balanagu and Abhinav Pangaria** for the December 2026 neatlogs hackathon.

[Watch the hosted teaser on X](https://x.com/BalanaguShyam/status/2138214853680693755) · [Watch Inside neatlogs on X](https://x.com/BalanaguShyam/status/2138248537033109851) · [See the alternate ending on Drive](https://drive.google.com/file/d/17SkbVJPcQS-KPjolP_1RQfAakgz1qkwf/view?usp=drivesdk) (neatlogs accounts)

## Try the hosted pilot

Approved teammates can DM **Neat Content** in Slack or mention the app in a channel it has joined. For a first test, use a public fact about your own work.

> Write an X post about the Slack bot we built. We asked it to make a teaser about itself. Keep it under 280 characters.

Reply in the thread with “Start with the joke and cut the last sentence.” Check the facts, edit the draft and publish it yourself. A personal writing profile belongs to the Slack requester. The company voice is the fallback when no profile is available.

**Access is restricted.** If the bot declines your request, ask a pilot maintainer for access. The [team guide](TEAM-PILOT.md) also covers optional features that depend on deployment settings.

## What we measured

### One Slack thread reached publication

In the [hosted pilot thread](https://neatlogs.slack.com/archives/C0D0M6YHDKP/p1798623617588229) (private), Abhinav requested a ten-second teaser, approved the plan, then asked for launch copy. Shyam joined the same thread and asked for his version. The wording matches the [published teaser post](https://x.com/BalanaguShyam/status/2138214853680693755).

| Step | Elapsed time from Slack timestamps |
| --- | ---: |
| Plan approval to uploaded teaser | 4 min 26 s |
| Request to first X draft | 12.9 s |
| Tone change to revised draft | 11.4 s |
| Shyam’s request to personalized draft | 12.8 s |

Both requesters were builders. This single run included a visual retry and a fallback to a still for one shot. These timings exclude human review and describe that run only.

### Writing quality across 16 matched briefs

We ran the same model on seven X briefs and nine LinkedIn briefs for one author. We checked all 48 drafts against the same [writing rules](pack/lint.json).

| Method | Total rule flags | Median draft length |
| --- | ---: | ---: |
| Plain Claude | 22 | 132 words |
| Claude with five writing examples | 14 | 102 words |
| Neat Content | 5 | 54 words |

Neat Content produced **77% fewer flags than plain Claude** and **64% fewer than the five-example baseline**. The author's held-out posts had a median length of 40 words. Rule flags count automated warnings and errors. Human preference and editing time remain unmeasured.

The December 29 comparison used 15 distinct source texts across 16 briefs. See the [comparison script](scripts/blindtest.py) and [checker](library/lint.py). The source posts, profiles and individual evaluations stay outside Git.

## How it works

```mermaid
flowchart TD
    A[Slack DM or mention] --> B[Hosted listener and access check]
    B --> C[Thread context and requester profile]
    C --> D[Draft and check writing rules]
    D --> E[Review and revise in Slack]
    E --> F[Author publishes manually]
    C --> G[Research and script]
    G --> H[Human approves film plan]
    H --> I[Render and review shots]
    I --> J[Deliver film in Slack]
    K[Prepared launch thread] --> L[Local worker and approved clips]
    L --> M[Assemble selected ending and verify file]
    M --> J
```

The [Slack app](neatcontent/app.py) routes requests to the [writing worker](neatcontent/jobs.py) or [film workflow](TEAM.md). The film workflow can reuse completed shots, review the result and retry a problem shot. A [screen-led walkthrough](FILM-PILOT.md) is another supported format.

**Inside neatlogs used a separate local renderer.** In the [prepared project thread](https://neatlogs.slack.com/archives/C0D0M6YHDKP/p1798623823774689) (private), one approved brief selected pre-produced footage. The worker assembled and uploaded the original in 111 seconds. A follow-up selected the prepared Water Break ending and delivered the revision in 117 seconds. Both figures include upload and exclude the original production of the footage.

The [local worker](neatcontent/prepared_slack.py) reads one thread. The [renderer](neatcontent/prepared.py) combines the clips, audio and captions and checks both media streams before upload. Running it requires the private media described in the [prepared film guide](PREPARED-FILM.md). A GitHub push leaves the hosted deployment unchanged.

## Development

See the [engineering handover](HANDOVER.md) for the December 29 implementation notes and the [local pilot guide](LOCAL-PILOT.md) for testing without a Slack listener. Use a different Slack app for local development if the hosted listener is active.

## Run it on a laptop

1. Create the Slack app from `slack-app-manifest.yaml` (the steps are at the top of that file).
2. Create the private settings file once. If it already exists, keep it and edit it in place.

       mkdir -p ~/.config/secrets/neat-content && chmod 700 ~/.config/secrets/neat-content
       test -e ~/.config/secrets/neat-content/slack.env || printf 'SLACK_BOT_TOKEN=\nSLACK_APP_TOKEN=\nNEATCONTENT_ALLOWED_USERS=\n' > ~/.config/secrets/neat-content/slack.env
       chmod 600 ~/.config/secrets/neat-content/slack.env

   Open the file in an editor and fill in the three values. `NEATCONTENT_ALLOWED_USERS` is a comma-separated
   list of Slack user IDs.
3. `python3.12 -m venv .venv && .venv/bin/pip install -r requirements.txt`
4. `.venv/bin/python scripts/check_sandbox.py` (see "Checking the sandbox" below; the bot will not start without it)
5. `scripts/run-local.sh`

State (threads, sessions, personas, logs) lives in `~/neat-content/data`.

## What a run may do

The writing worker runs `claude -p` in the thread's own folder. Three layers keep it there:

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
(`~/neatcontent`). The machine has no public ports. The [deployment helper](agent37.py) lists the allowed outbound hosts for Slack, Claude, media and profile services.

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

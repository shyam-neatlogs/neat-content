# Try the writing engine locally

The pilot uses Claude Code, one local identity and the existing drafting worker. No Slack listener, Slack credentials or Agent 37 access are needed. Real drafts and the sandbox check use your Claude account. The Python test suite uses fake Slack and scripted drafts.

## Run a first post

Run these from the checkout root with uv, Python 3.12 and a signed-in Claude Code installation. The sandbox proof already exists on the test laptop. Run the first command for a fresh checkout or when the gate requires it.

```sh
scripts/local-pilot check
scripts/local-pilot start
```

In another terminal at the same root, run `scripts/local-pilot client`. Each launch creates a one-day local token. This opens Claude Code in the isolated client project with the local MCP configuration. You can start with the following synthetic examples.

| In Claude Code | What happens |
|---|---|
| `/learn-voice I test retries. I’d tell a teammate to count what was saved.` | Preview one work topic and one sentence. Approve the exact transfer. Inspect the review card in the server terminal. |
| `/burst X post for engineers. Our simulated retry created two bookings for one request. The agent confirmed success. We counted the saved records.` | Approve the brief. The bot drafts in your voice. Ask for a revision such as “Open with a question” and explicitly approve the revised job. |
| `/sweep` with a selected work summary | Review possible topics locally. Pick one and approve the text if you want a profile proposal. No background collection. |
| `/post-review` with your own published link | Record manually verified impressions and substantive outside replies for 24 hours or seven days. Compare with the same platform, format and window. |

**Only the person at the console should approve memory.** From another terminal at the checkout root run `scripts/local-pilot press Remember`, `scripts/local-pilot press Skip` or `scripts/local-pilot press Undo`. The command targets the newest matching button. Process one review at a time. Check the next draft on a fresh topic. At the end stop the server with Ctrl+C and run `scripts/local-pilot revoke`.

The local console is single-user. The journal and test profiles live under ignored `data/pilot/`. Never share that directory. The journal retains past messages. Use public-safe examples only.

## What the engine learns

- **With posts**, the existing Slack flow accepts pasted examples and LinkedIn exports. DM “Learn my voice” to see the options.
- **Without posts**, DM `My work: agent reliability | I count records after a retry.` in the enabled bot. The work topic guides relevance. The sentence supplies wording. Neither proves a public claim. DM `my voice` to review recent entries.
- **On approval**, the pilot walks stored author turns back from the chosen version. It tracks rewrites, intermediate clarifications and explicit MCP parents. Start unrelated Slack drafts in new threads or use “New post”. A missing parent or known incomplete history stops extraction. The bot can suggest up to two edits with draft lengths and a revision count. Explicit personal rules still have the existing Remember workflow.
- **On confirmation**, a reviewed preference enters future writing context for that author, platform and format. Skip and Undo prevent reuse. “Forget my voice” clears reviewed work, preferences and outcomes. Existing Slack history, job records and draft logs have separate retention.
- **After publication**, the author supplies results. A second snapshot replaces the same post and window. The report uses median useful replies per 1,000 impressions and omits zero denominators. Five comparable measurements is a pilot threshold. Topic, reach and timing still confound comparisons. Outcomes never rewrite voice automatically.

## Boundaries and rollout

The pilot recognizes eight style signals including opening, tone, length, case, emoji and hashtags. Model hints need evidence in the current author's request. Ambiguous language, changing topics in a single thread, retractions and one-off requests can still be misclassified. Review each proposal. No model training, automatic posting, social scraping or promised performance gain.

The switch `NEATCONTENT_ENGINE=1` opts into the new review workflow and three extra MCP tools. With it off the existing approval example mechanism runs. Previously confirmed profile files remain readable. Start with an isolated data directory for tests.

For team use, coordinate the shared handlers with Shyam. Keep the existing single Slack listener and loopback MCP server. Provision an authenticated private route from each laptop to the VM with access to the MCP endpoint only. Give each approved teammate a separate revocable token bound to their Slack ID. Never share a VM administrator key, Slack secrets or a common token. The [Claude Code configuration](clients/claude/.mcp.json) expects the forwarded endpoint at 127.0.0.1 port 8765 and reads the personal token from the environment. Use the client project or merge its skills and MCP settings into a chosen project without overwriting existing settings. The local launcher is only for a single laptop. Remote routing and enrollment are pending.

Before rollout verify real DM review, owner isolation, deletion and stale actions in a test workspace. Compare the pilot and current writer blindly on fresh briefs. Collect author choices, revision counts and factual errors separately from public outcomes. Keep held-out posts and voices outside Git.

## Repeat the checks

```sh
uv run --isolated --python 3.12 --with-requirements requirements.txt python -B -m unittest discover -s tests -t . -q
uv run --isolated --python 3.12 python -B scripts/voice_audit.py ~/Downloads/abhinav-posts-kit.zip
```

The audit reads one author’s sample files directly from the ZIP and prints aggregate statistics. It excludes quoted text, held-out material and other authors. The numbers describe the supplied sample, including historical posts. They do not define a required voice for the team.

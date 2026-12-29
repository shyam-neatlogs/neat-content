# Try the writing engine locally

See [Neat Content in Slack](TEAM-PILOT.md) for the private brief, profile, analysis, publishing and teammate flows.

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

## Review a change to the writer

Use a fresh directory for every new model or prompt. A full paired pilot takes **40 Claude Code draft jobs** with synthetic facts. A job can use several underlying requests. The default command only previews the workload. Add an explicit `--max-calls 2` for one fresh pair, then use `--resume` with an explicit budget for later batches. The review needs complete pairs across all 20 briefs. Both arms get the same starter work sample. The intervention adds one format-specific preference per platform. No Slack, saved staff profiles or held-out posts are inputs. Run from the checkout root with the same sandbox proof as the local console.

```sh
export NEATCONTENT_HOME="$PWD/data/pilot" NEATCONTENT_MODEL=sonnet NEATLOGS_ENDPOINT=''
uv run --isolated --python 3.12 --with-requirements requirements.txt python -B scripts/quality_pilot.py data/experiment
uv run --isolated --python 3.12 --with-requirements requirements.txt python -B scripts/review_drafts.py data/experiment
```

Open `data/experiment/review.html`. Reviewers can choose A, B or neither and save notes. The page works offline and reveals arm totals only after the last decision. It is an informal blind review. A reviewer inspecting the page source could recover the mapping. No reviewer data is uploaded or merged into a profile.

An empty generation stops new work. To finish the same run later, add `--resume` to the generation command. To compare a revised writer against a previous run, pass `--before data/experiment` to the review command with the **new** folder as its positional argument. Only nonempty drafts for the same brief, platform and preference condition are paired. Check unpaired counts and preserve original results. Repeated briefs measure a regression fix, not generalization to unseen work.

Machine checks flag missing simulation language, unexpected digits, missing keywords, length and accidental inclusion of a private test marker. People must still check factual accuracy and personal fit. The revised lint pass warns if the draft copies its first five words from the current request. The prompt asks for a different opening while preserving qualifications and requested exact wording.

## Compare Carbon with the existing writer

These commands run from the checkout root with the same Python environment. Keep the Google key in the environment as `GEMINI_KEY`. The first two commands each authorize up to two Google API requests. The first sends synthetic briefs in batches of 20. The second sends the synthetic briefs and both sets of generated text from a completed Claude pilot. Inspect the source directory for unintended content first. Never use staff drafts, profiles, customer information or a private thread for this. The checker and browser reviews run locally.

```sh
python scripts/carbon_bench.py write data/benchmark --max-calls 2
python scripts/carbon_bench.py judge data/benchmark --source data/experiment --max-calls 2
python scripts/carbon_bench.py review data/benchmark --source data/experiment
python scripts/post_bench.py "$PERSONA_FOLDER" data/benchmark/draft-check.html
```

Use a fresh folder for new inputs. Cached responses are keyed to the model and prompt. A zero budget prevents requests. The judge sees anonymous pairs twice in opposite orders. Review `votes.json` by platform, retaining every unstable, tie or neither decision. The judge assesses writing and technical usefulness. It has no ground truth about whose voice sounds right. The Carbon writer uses a separate text prompt. The live Slack worker and its file tools have no new provider.

Open `carbon.html` to compare Carbon with and without a style request, or `writers.html` to compare the two personalized workflows. Collect human votes before discussing model verdicts. The offline checker embeds aggregate statistics only. It requires at least four distinct original posts on each platform, deduplicates identical text and includes ties at the high quartile threshold. X likes per view are available when every view count is positive. Use these for discussion only.

## Try discovery without a second Slack bot

Run `node --test scout/collector.test.mjs` and the Python `tests.test_suggestions` suite for the complete fake-Slack flow, including the choice to request a private reply. Use a recent Node release with native TypeScript and node:sqlite support. The collector was tested with Node 26.

```sh
node scout/collector.mjs "AI agents" "observability"
```

This queries Hacker News with only the supplied public keywords. Never supply private work notes. Scout's supplied HN source, types and scoring modules are in `scout/`. The adapter stores seven days of local history and exports stories at least three times the baseline in `data/scout/candidates.json`. Review relevance before copying only accepted rows as a JSON array to `scout-reviewed.json` under the bot's data directory. No source links are fetched by the bot. The pilot does not connect to an X account, run Scout's listener or use any posting automation.

On a separately approved test deployment, the existing Slack listener starts its suggestion worker only when **both** `NEATCONTENT_ENGINE=1` and `NEATCONTENT_SUGGESTIONS=1` are set. Leave suggestions off until consent, workspace access and DM handling have been verified. The laptop console does not run this worker.

| Private DM | Effect |
|---|---|
| Follow topics: retry, agent reliability | Replace your subscriptions. Choose topics yourself. No one else's profile is queried. |
| Share post: https://x.com/example/status/123 \| A test for retry failures | Preview the canonical link and public summary. Only your confirmation makes them eligible. The author attests to ownership. |
| Withdraw post: https://x.com/example/status/123 | Invalidate future matches and unused buttons. Existing DMs remain visible. |
| Stop suggestions | Remove subscriptions and cancel open cards. |

Each check runs every 15 minutes on weekdays during 09:00–18:00 in `NEATCONTENT_SUGGESTION_TZ`, default Asia/Kolkata. Caps are one in 24 hours and two in seven days per recipient. A story expires after 48 hours. Failed sends consume a slot to avoid duplicates. Replies or quotes require the recipient's click. Never use prompts to organize coordinated promotion.

## Team connection

An operator must first provision a private route to the existing loopback MCP service and distribute separate revocable personal tokens. Only use a trusted team endpoint. Run `python3 scripts/team_client.py --user YOUR_SLACK_ID --check` with the approved local tunnel, or pass `--endpoint https://approved-private-host/mcp`. Paste the personal token at the hidden prompt. The client checks identity and rejects redirects or a mismatched account. Omit `--check` to open the Claude Code client project. Keep tokens off the command line, out of Git and away from untrusted projects. The launcher does not provision infrastructure or change the VM.

Repeated preferences are counted once per thread and format. A conflicting question-first or failure-first preference explains what will change before Remember. Undo restores the prior choice. These are profile updates. They do not retrain the model.

## Editorial pilot

The existing Slack worker uses the shared writing instructions when `NEATCONTENT_ENGINE=1` is set. It explores alternatives inside the existing Claude job. The Gemini runner below makes two separate requests. The worker does not silently forward Slack conversations to Google. The live bot needs a separate coordinated deployment.

### Teach the pilot about yourself

DM the pilot one line at a time. The examples below are fictional.

```text
My work: scheduling reliability | I look at what the calendar saved.
My expertise: testing voice agents
My audience: engineers building scheduling tools
My perspective: A confirmation should describe what was actually saved.
```

Each entry requires Remember. The newest audience wins. Expertise and perspective entries are ranked by the overlap with the topic. Use `my voice` and `my voice 2` to inspect older entries or undo one. Store only public-safe details. Approved context guides the angle. Each post still needs its own source facts.

During revision, try “keep the technical detail”, “remove the product pitch”, “show the tradeoff”, “use a concrete example” or “keep the caveat”. Approval can lead to a private suggestion with the platform and format. The pilot also looks for a question changed into a statement or a draft of at least 30 words shortened by at least 40% in two separate approved threads. These are heuristics. They can miss a nuanced correction. It records only a pattern label and scope for this counter. Existing thread and draft history still follows the bot’s normal storage rules. A repeated pattern alone never commits a preference. Use Skip for a one-off edit. A previously skipped automatic pattern is not offered again.

### Write one piece locally

From this checkout with the pilot Python environment active, preview which inputs would go to Google.

```sh
python scripts/draft.py x 'In a simulated search a deleted page was cited. For the proposed check wait for index sync.' --preserve 'wait for index sync'
```

The preview runs offline. To opt into using reviewed context, append `--reviewed "$PERSONA_FOLDER/reviewed.json"` to the preview. Inspect every field. This reads just the selected file. It does not load the mailbox, published archive or Slack history. Keep private data out. For a public-safe run set GEMINI_KEY in the environment and explicitly add `--send-to-gemini` to the same command. Use `-` in place of the brief for stdin. Supported platforms are x, linkedin and blog. Use `--kind reply` or `--kind quote` when appropriate.

The runner requests two alternative drafts, checks for repeated openings, qualification loss and other mechanical issues, and asks for an edited choice or clarification. It rejects invalid results, missing required wording, new numeric literals, missing simulation qualifiers and house-rule errors in the final draft. It cannot prove natural-language claims. Review timing, quantities and first-person statements. If a suggested experiment is phrased like something you have already done, confirm it or edit to “I’d try…”. The runner never posts.

### Reproduce the writing comparison

For a fresh run, first create the earlier baseline with the `write` command in the Carbon section. The following example uses its directory `data/benchmark`. In this workspace the previous baseline was saved in `data/carbon-replay` and the new run in `data/editorial01`. The commands show maximum external calls per stage. Omit every `--max-calls` for offline replay with existing matching files. A failed or rejected result requires review before starting a new folder.

```sh
python scripts/carbon_bench.py edit data/editorial --max-calls 4
python scripts/carbon_bench.py polish data/editorial --max-calls 2
python scripts/carbon_bench.py compare data/editorial --source data/benchmark
python scripts/carbon_bench.py judge data/editorial --source data/editorial/comparison --max-calls 2
python scripts/carbon_bench.py fresh data/editorial --max-calls 2
```

The extra edit applies only to groups with at least four drafts where at least 80% fall close to the median character count and at least 80% share a line count. A short draft alone cannot trigger it. The same-model judge sees both orders. In this comparison `personal` in votes.json is the new workflow, `baseline` is the earlier personalized writer. Use compare.html for human review. The fresh trial covers five new fictional events in two perspectives and one vague request. Model preferences are a regression signal. A real author still needs to judge their own unseen work.

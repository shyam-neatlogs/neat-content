# The Neatlogs skill

Everything we know about our own product, one file a feature. For writing about it, answering questions about it, and recording it.
neatlogs records what an AI agent did, finds the runs that went wrong, says why, and helps to prove a fix before it ships.

| Somebody asks about | Read |
|---|---|
| Runs, traces, sessions, search in runs, timeline, comments on a run | `traces.md` |
| Watching for a pattern, rules, AI checks, signals, flags | `detections.md` |
| What is broken and why, root cause, "Fix in", tickets | `incidents.md` |
| Being told: Slack, email, webhooks, thresholds | `alerts.md` |
| Cost, latency, errors, charts, home, the daily digest | `analytics.md` |
| Asking questions in plain words about your runs | `ai-search.md` |
| Comparing two versions, proving a fix, hidden cases, ideas, pull requests | `experiments.md` |
| Saved cases for tests | `datasets.md` |
| Grading answers, human review, AI graders | `evals.md` |
| Prompts, versions, playground | `prompts.md` |
| Teams, roles, keys, integrations, redaction, settings | `workspace.md` |
| Signing up, the SDK, first run, importing | `getting-started.md` |
| How it works inside. For the team only, never in public | `system.md` |
| What a word means | `glossary.md` |
| Ideas for films and posts | `stories.md` |

## How to use a file
- "How it works for the user" and "Where it is": what people do and see. Use their exact words for buttons and pages.
- "Record it": tested ways through the product for the Camera.
- "Never claim": read it every time before you write something public.
- "Behind the scenes" and `system.md` answer a teammate's question. They never go into a post, a film or an ad.
- "Not confirmed" means nobody checked. Say so, or leave it out. Never turn it into a fact.
- The docs in `../docs` win over these files for a public claim. `../company.md` says what we may promise.

## Be careful with these
- Experiments that neatlogs runs itself (ideas, hidden cases, "Proven", a pull request) are in the product but not in the public docs. Say it is our own
  test project, and ask the team before it goes out.
- A match is not a bug, a possible cause is not a root cause, an open pull request is not a release.

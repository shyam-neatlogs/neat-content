# Home digest and analytics
"What needs me today, and is my agent getting slower, dearer or worse?"

## Who uses it and why
- **Home** is for everyone, once a day: what needs you, whether traces arrive, a short written summary.
- **Analytics** is for engineers and leads who ask why a number moved: cost, time, errors, tokens, tools.
- Home and analytics say *where* something changed. Traces and incidents say *why*.

## How it works for the user
**Home**
1. A headline in one line: things need you, traces have stopped, or it is calm.
2. "Needs you": open incidents, alerts that fired, and detections that fire far more than usual. The most serious come first, five rows, then "Show N more". "View incidents" opens the board.
3. "Traces per day": shown when a project that normally sends traces has been quiet for three hours or more. "Check instrumentation" or "Mark as expected".
4. "Daily digest": a short text about the day with small evidence chips. Click a chip to see its proof. Arrows go to other days. Each proof panel asks "Useful?".
5. Six figures for the last 24 hours, 7 days or 30 days: error rate, evals passed (or eval runs), sessions, spend, open incidents, detections watching.
- People can also get the digest in Slack and email (their own settings).

**Analytics**
1. Filters on top: "Workflow", "Model", "Agent", "Tool", "Framework", "Detection", "Status", "Session ID", "User ID", and the time ("Last 14 days" at first, at most 3 months).
2. Six cards, each compared with the period before: "Total traces", "Avg duration", "Total cost", "Error rate", "Avg tokens", "Detection rate".
3. Seven blocks below: "Time breakdown", "Cost breakdown" (by model, agent, type, workflow or metadata), "Error analysis", "Detection analysis", "Tool performance" (calls, p50, p95, error %, retry %), "Trace comparison" (runs of one workflow side by side; "Pin as baseline"), "Arc patterns" (a flow picture of the paths the agent takes).
4. A small pill at the bottom tells what changed. "Ask AI" on a block opens the AI chat with a question already written, which you can edit before you send it.
5. The edit button lets you move and hide blocks.

## How it works behind the scenes
Internal: for answering the team only, never in public content.
- Digests are prepared by a background job on a schedule, from saved project data. Opening Home does not make one. A past digest is a fixed copy.
- The "quiet project" card is for projects that usually send at least 10 traces a day.
- "Ask AI" only opens the chat page with the question in the address (/ai-search?prefill=...).
- Trace duration is an average only. p50 and p95 exist for each tool; P95 and P99 exist in metric alerts.

## Where it is
- /home, sidebar "home". /analytics, sidebar "analytics". Each shows one project.
- Home, new project: a setup checklist until the first traces arrive. Calm: "all clear for now" (older code). No digest: "No digest for this day". Failed digest: a retry.
- Analytics loading: grey boxes. No project: "No project selected". With little data, cards show trends like "100.0%" that mean nothing.
- The Home in the code we have is OLDER: "needs attention" instead of "Needs you", "worth switching on" cards, other figures. Trust the docs.
- Needs a plan or a flag: Not confirmed.

## What is worth showing in a video
1. Home's "Needs you" with two or three rows: open one page in the morning and know what to do.
2. The digest text, then a click on a chip: a written summary with proof.
3. Six cards in one view: the whole agent at a glance.
4. "Tool performance" with one tool failing far more than the others: the weak part has a name.
5. "Cost breakdown" by model: see what drives the bill.
6. "Arc patterns": a picture of the paths your agent really takes.

## Record it
Pick a project with at least two weeks of data. Do not click "Prepare daily digest", "Start daily digest", "Mark as expected" or "Useful?" answers: they change something.

```json
[
 {"name": "home-morning", "shows": "Home: what needs you today", "steps": [{"open": "/home"}, {"wait": "Needs you"}, {"pause": 1}, {"look": "Needs you"}, {"pause": 2.5}, {"scroll": 400}, {"pause": 2}]},
 {"name": "analytics-overview", "shows": "Six numbers, then cost and time, errors and tools", "steps": [{"open": "/analytics"}, {"wait": "Total traces"}, {"pause": 2.5}, {"look": "Cost breakdown"}, {"pause": 1.5}, {"scroll": 700}, {"look": "Error analysis"}, {"pause": 1.5}, {"scroll": 700}, {"look": "Tool performance"}, {"pause": 2}]},
 {"name": "analytics-by-workflow", "shows": "Open the workflow filter to look at one agent", "steps": [{"open": "/analytics"}, {"wait": "Total traces"}, {"click": "Workflow"}, {"pause": 2.5}, {"press": "Escape"}, {"pause": 1}]}
]
```
Notes: "Total traces" and "Needs you" were checked on real screens. Home has no "Daily digest" in our projects, so do not promise it. The scroll distances are guesses; `look` should do the real work.

## Never claim
- Home is not a live alert feed, and a calm Home does not prove that every run was right.
- Analytics has no export, no environment filter and no release filter.
- Points on charts do not open traces. An older product update says every number drills into traces; the current docs say chart points do not. Do not claim it.
- "Detection rate" counts rules that fired, not how good the agent is. It does not chart eval results over time.
- More cost can just mean more traffic. Do not call it waste.
- Numbers on demo projects are demo data, never a result or a customer.

## Sources
- Docs: analytics.md (both pages), site.md (See cost, latency, and errors across every run).
- Screens: screens/analytics.mp4 (labels and order of cards and blocks). No saved screen of Home.
- Code: src/app/(app)/analytics/page.tsx, _libs/widget-catalog.ts, _libs/use-analytics-filter-chips.ts, _libs/ask-ai-prefill.ts, _components/kpi/kpi-format.ts, _components/cost-breakdown/cost-breakdown-widget.tsx; src/app/(app)/home/_home/home-view.tsx, home-panel.tsx, home-range-pill.tsx, project-digest-card.tsx, project-home-calm-attention.ts; backend/src/workers/project-digest-runner.ts.

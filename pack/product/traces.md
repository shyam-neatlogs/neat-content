# Traces
"Show me exactly what my agent did in this run, step by step."

## Who uses it and why
- Engineers: find one run from a report and see which step went wrong, was slow or cost money.
- Support, product and domain experts: read what the user asked and what the agent answered, and comment on the exact line that is wrong.
- Words: a **trace** is one complete run. A **span** is one step in it (a model call, a tool call, a search). A **session** is several traces of one conversation, linked by a session ID that the customer's app sends.

## How it works for the user
**Find a run (the list)**
1. Open "traces". Each row is a run: "Ingested at", "Replay", "Status", "Detections", "Evals", "Input", "Output". More columns: "Workflow", "Latency", "Cost", "Tags", "Comments", "Session", "User ID".
2. Set the time (from "15 mins" to "6 months", or "Custom") and filters: "Session ID", "User ID", "Workflow", "Detections", "Evals", "Latency", "Metadata", "More filters", "Advanced".
3. Or click the search icon, type a phrase in "Search traces…" and press Enter. Typing alone does nothing. Results say "Sorted by relevance", with the matching steps under each run.
4. Switch between "Traces", "Sessions" and "Users" at the top.

**Read a run (the page)**
1. Click a row. The run opens as a transcript: the input, the steps as a tree (for example "12 steps · 23s"), then the output. The main sidebar shrinks to icons.
2. Two small icon buttons at the top left: "Show graph" (which agent called which tool) and "Show timeline" (what was slow, at the same time, or idle).
3. Hover a step for "Comment", copy and "Attributes". "Attributes" opens the step, with an "I/O" tab (exact input and output) and an "Attributes" tab (model, tokens, errors, custom values).
4. "Watch replay" (play icon) plays the run in time order. For a conversation it says "Replay", with "Replay this turn" and "Replay full session".
5. "Ask neat AI" opens a side panel with "Trace summary" and "Quick actions" such as "What happened in this trace?" and "Show me any errors". You can also select text and choose "Ask neat AI".
6. "Trace actions" (three dots): "Copy Markdown", "Download Markdown", "Download CSV", "Download OTLP JSON". "Add to dataset" saves the run as a test case.

**Comment on a run**
- Select text and choose "Comment", hover a step and choose "Comment", or open "Comments" (speech bubble) for the whole run. Type @ to mention a teammate who has access to the project.
- Others can reply and add a reaction. Only the author can edit or delete a comment. There is no "resolve" button.
- A mention shows in the app, and in Slack or email depending on that person's settings. A trace comment also gives an in-app notice to every other member of the organization.

## How it works behind the scenes
Internal: for answering the team only, never in public content.
- The SDK (or an import) sends spans. A worker reads them from a Kafka queue, stores them in ClickHouse and updates run details in Postgres.
- When a run is complete, a "finalizer" worker cleans and simplifies the spans, adds prices and writes one search row per trace. Detections run after that.
- That is why "Status" can be "Ready", "Processing" or "Processing failed". It means our processing, NOT whether the agent succeeded.
- A trace without a session ID uses its own trace ID, so it is a session of one.

## Where it is
- /traces, sidebar "traces" (under "console"). One run: /traces/<trace id>. Everything is inside the selected project.
- /sessions is a separate page, "Session Replay", marked "experimental". It is not in the sidebar.
- Loading: skeleton. Error in the list: "Couldn’t load traces", with "Try again". Search too broad: "Search results may be incomplete". Run still processing or failed: a state with "Back to traces".
- Empty list: check project, dates and filters first. Exact empty text: Not confirmed.
- Any project member, even a "Project Viewer", can comment. How long traces are kept depends on the plan. No plan gate on the page was found.

## What is worth showing in a video
1. A list with real questions in "Input": every run is a real conversation, not a log line.
2. Typing "refund", pressing Enter, and few runs are left with the matching steps: you find the run without reading all of them.
3. A run opening as a tree of agents and tools with times: you see what it did, in order.
4. The timeline sliding in: you see which step made it slow.
5. "Attributes" on one step: the exact input and output, nothing hidden.
6. A comment on one wrong sentence: a person who does not code can point at the problem.

## Record it
"Show graph", "Show timeline", "Search traces…", "Watch replay", "Comments" and "Attributes" are icon buttons. Those words are their accessible name (aria-label) or tooltip, not text on the page. A search or click on data needs a project that has it.

```json
[
 {"name": "search-traces", "shows": "Search all runs for a word and get the ones that match", "steps": [{"open": "/traces"}, {"wait": "Ingested at"}, {"pause": 1.5}, {"click": "Search traces…"}, {"type": "refund", "into": "Search traces…"}, {"press": "Enter"}, {"wait": "Sorted by relevance"}, {"look": "Sorted by relevance"}, {"pause": 2}]},
 {"name": "open-a-trace", "shows": "Open one run, then its timeline and its graph", "steps": [{"open": "/traces"}, {"wait": "Ingested at"}, {"click_row": 1}, {"wait": "Ask neat AI"}, {"pause": 2}, {"click": "Show timeline"}, {"pause": 2.5}, {"click": "Hide timeline"}, {"click": "Show graph"}, {"pause": 2.5}]},
 {"name": "ask-about-a-trace", "shows": "The neat AI panel beside a run, with its summary and ready questions. Stops before asking.", "steps": [{"open": "/traces"}, {"wait": "Ingested at"}, {"click_row": 1}, {"wait": "Ask neat AI"}, {"pause": 1}, {"click": "Ask neat AI"}, {"wait": "Quick actions", "unsure": true}, {"look": "What happened in this trace?", "unsure": true}, {"pause": 2.5}]},
 {"name": "traces-by-conversation", "shows": "The same runs, by run, then by conversation, then by user", "steps": [{"open": "/traces"}, {"wait": "Ingested at"}, {"pause": 1}, {"click": "Sessions"}, {"pause": 2}, {"click": "Users"}, {"pause": 2}, {"click": "Traces", "unsure": true}, {"pause": 1}]}
]
```
Note: "Traces" is both the page title and a tab, so that click may hit the wrong one.

## Never claim
- Never say a green "Ready" status means the agent did well.
- Never say session replay records a browser, a screen or clicks. It replays the agent's steps.
- Never say Neatlogs groups conversations by itself. The app must send a session ID.
- Never say it shows steps that were not sent. Missing data stays missing.
- A detection or eval label on a run is a sign, not proof of a cause.
- "Search traces…" is for words. Plain-English questions across many runs are a different feature: see ai-search.md.

## Sources
- Docs: traces.md (all three pages), collaboration.md (Comment and mention), site.md (Traces you don't have to read).
- Screens: screens/traces-view.mp4, trace-search.mp4, trace-timeline.mp4, trace-comment-add.mp4, trace-comment-reply.mp4 (newer than the code; used for the tabs, filters and header).
- Code: src/config/navigation.ts; src/app/(app)/traces/_components/trace-list-content.tsx, trace-list-table-config.tsx, trace-detail-error-state.tsx, trace-details/span-hover-action-bar.tsx; traces/[traceId]/_components/trace-detail-header.tsx, trace-sessions-replay.tsx; src/components/neat-agent/neat-agent-chat-view.tsx; backend/src/workers/kafka-consumer.ts, trace-finalizer.ts, metric-threshold-evaluator.ts.

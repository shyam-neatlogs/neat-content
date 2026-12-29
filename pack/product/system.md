# How neatlogs works inside
Internal: for answering the team. Never put architecture, vendors, table names or numbers from here in public content.

Use this file to answer "how does it work" and "what happens if" questions from teammates.
For what a user sees and clicks, read the feature files in this folder. For public claims, use the docs in `pack/docs`.

**Where this comes from.** Code paths start at the root of the `neatlogs-app` repo. They were read on 30 Dec 2026 from a working copy last changed around 27 Dec 2026 (`.claude/worktrees/sharp-cohen-5d7897`). It is a feature branch, so it can differ from what is live. The main folder of that repo is an older September copy without the experiments code. Do not use it to answer questions about experiments or the sandbox.
**Not opened.** The AI service lives in another repo (`neatlogs-ai`). Anything about its inside is Not confirmed.
**Old pages to ignore.** `docs/architecture-and-tech-stack.md` and `docs/trace-architecture-summary.md` describe an older system with MongoDB and Next.js.

## The short version
1. A customer's agent runs. Our SDK sends what it did.
2. We receive it, remove personal data if that is set, and store it.
3. We finish the trace: tidy it, add cost, make it searchable.
4. Detections check it.
5. Incident agents review many runs together and group the same failure into one incident.
6. An investigation looks for the cause and suggests a fix.
7. An experiment tries the fix. A person decides what ships.
8. Alerts tell people along the way.

## The life of one run

### 1. The SDK sends it
- The SDK records each step of the run as a span and sends spans in small groups. OpenTelemetry data works too.
- The customer can hide data before it leaves their machine with a `mask` function. If that function fails, the item is dropped, not sent.
- Docs: https://docs.neatlogs.com/sdk and https://docs.neatlogs.com/sdk/pii-redaction

### 2. We receive it
- We check the key first, before reading the data. The key decides the project and the organization. The sender cannot choose them.
- Good spans are accepted even if some in the same group are bad. The answer tells the sender which part failed.
- If we are too busy, the request waits a moment, then we answer "try again later". We do not say yes and lose it.
- A "yes" means the data is in the queue. It does not mean it is stored or visible yet.
- Very large traces go to file storage first. The queue only carries a pointer.
- Code: `backend/src/lib/otlp/ingest.ts`, `backend/src/lib/otlp/intake-admission.ts`

### 3. Personal data is removed
- Every message passes a redaction step before storage. What it removes depends on the project's settings.
- It fails closed. The storage step refuses a message that did not pass this step.
- Code: `backend/src/workers/ingest-pii-dispatcher.ts`, `backend/src/workers/pii-redaction-worker.ts`

### 4. It is stored
- A worker writes the spans, adds the trace to the project's list, saves an archive copy, and asks for the trace to be finished.
- Late spans are fine. They put the trace back in line to be finished again.
- Code: `backend/src/workers/kafka-consumer.ts` and the folder `backend/src/workers/kafka-consumer/`

### 5. It is finished
- The finisher builds the clean view people read, adds model cost, and makes the trace searchable.
- A trace needs a root span (the top step, such as a workflow, chain, agent, tool or model call). If one never arrives, we stop trying after a few attempts over some minutes.
- Code: `backend/src/workers/trace-finalizer.ts`, `backend/src/workers/trace-finalizer/finalize-trace.ts`, `backend/src/workers/trace-finalizer/root-readiness.ts`

### 6. Detections run
- Right after a trace is finished, we ask the AI service to run the project's detections on it. If nothing in the trace changed, we skip it.
- Matches come back through a queue and are saved. A clean result removes an earlier match. A failed check does not.
- Making or turning on a detection also checks the last 14 days (docs).
- Code: `backend/src/workers/detection-notifier.ts`, `backend/src/workers/kafka-consumer/detection-result-persistence.ts`

### 7. An incident is made
- A project joins once it has enough visible traces. The code's minimum is 100, and it can be set higher. The number is internal: the setup screen does not show it (rollout notes).
- Then agents review the project on a schedule: every 6 or 12 hours, daily, weekly, only by hand, or off. The default depends on the plan.
- One agent reads traces and saves findings. A second one checks the proof, groups the same failure and publishes the incident. A third can draft a detection that watches for repeats.
- Stages on the page: "Noticed" (seen, still watching), "Confirmed" (real), "Investigated" (has a report).
- There is a second, newer engine in the code called Issue Intelligence. Which one runs for a given project: Not confirmed.
- Code: `backend/src/services/AgentFleet/` (`enrollment.ts`, `schedule.ts`, `reviews.ts`, `incidents.ts`), notes in `docs/runbooks/incident-review-rollout.md`

### 8. A cause is found
- A confirmed incident can start an investigation by itself. A person can also start one.
- The investigator compares failed runs with good ones and must cite its evidence. It can end with a cause, "No cause found", or a failure. All three are normal.
- Automatic repeat investigations are off in the production settings of this copy.
- Code: `backend/src/services/AgentFleet/investigation.ts`. The investigator itself is in the AI service: Not confirmed.

### 9. A fix is tried
There are two kinds of experiments. Do not mix them up.

**Local experiments.** This is what the public docs describe. Beta.
- The customer's coding agent runs version A and version B on the customer's machine. neatlogs keeps the cases, grades and results. It does not run the agent.
- The coding agent writes the verdict. neatlogs refuses a complete result while grades or checks are missing.
- Code: `backend/src/services/Experiment/`, `backend/src/services/ExperimentRun/`

**Sandbox experiments.** neatlogs runs the agent. In the code and in our saved screens, not in the public docs.
1. A person gives a goal and picks who thinks of ideas: neatlogs or their own coding agent.
2. We build the customer's repo at one fixed commit in a separate machine.
3. The cases are split. Practice cases are for trying ideas. Hidden cases are kept for the final proof.
4. We run today's agent on the practice cases. This is the starting score.
5. Each round tries ideas side by side. An idea is a code or prompt change. The best one is run again, because agents vary.
6. An idea that writes a practice case's answer into the code is refused.
7. The best idea and today's agent both run on the hidden cases.
- While the agent runs, it has no direct internet. Model calls go through our gateway. Each hidden case gets a fresh sandbox.
- The idea maker never sees hidden inputs, answers or verdicts.
- A person can pause, resume or stop. The run also stops at its money or time limit.
- Code: `backend/src/services/SandboxTesting/driver.ts` (engine), `backend/src/workers/sandbox-testing-worker.ts` (keeps it moving), `packages/sandbox-runner/README.md` (the machine)
- Status: this copy turns it on in both production settings, with an optional project list. What is live for customers: Not confirmed. Ask before any public claim.

### 10. The verdict
- Sandbox: "Proven" needs a statistics test on the hidden cases, comparing both agents case by case. The idea must fix clearly more than it breaks, and the guards must not get worse. A guard is something that must stay as good as today.
- There must be room to prove it. We need at least 8 hidden cases, and today's agent must fail at least 5 of them (6 if two or more proof attempts are allowed).
- A case the judge could not decide is left out for both sides.
- Other results: "Better, not proven", "Nothing better", "Your agent today already meets the goal", "Your agent couldn't run", "No result".
- After "Proven", we can open one pull request. It opens by itself only if the owner allowed that. A person merges it. We never merge.
- We can follow the pull request and suggest a fix when its checks fail. A person approves first, unless automatic push is on.
- Code: `backend/src/services/SandboxTesting/proof.ts`, `backend/src/lib/improve-rules/prove.ts`, `backend/src/services/SandboxTesting/pull-request.ts`

### 11. Alerts go out
- Alerts on detections are checked when results arrive. Alerts on numbers, and on "no traces are coming in", are checked on a timer, about once a minute (docs).
- Channels: in-app (always on), email, Slack, webhook. Each person's own settings still count.
- Repeats are held back. If a problem goes on, reminders come less and less often, and pause after two days.
- Code: `backend/src/workers/kafka-consumer/alert-evaluator.ts`, `backend/src/workers/health-worker.ts`, `backend/src/workers/notification-processor.ts`

## Other parts
| Part | What it does | Code |
|---|---|---|
| Web app | The pages people use | `src/`, menu in `src/config/navigation.ts` |
| API | Serves the pages, public API and CLI | `backend/src/routes/` |
| MCP server | Lets coding agents read and act in neatlogs | `backend/src/routes/mcp` |
| Evals worker | Runs AI evaluators and saves their answers beside people's | `backend/src/workers/eval-run-worker.ts` |
| Dataset worker | Copies chosen runs into a dataset | `backend/src/workers/dataset-capture-worker.ts` |
| Digest worker | Writes the daily digest | `backend/src/workers/digest-worker.ts` |
| Chat worker | Answers in Slack and Discord | `backend/src/workers/agent-surface-worker.ts` |
| Importers | Bring traces from other tools | `backend/src/workers/imports/adapters` |
| Retention | Deletes old traces. Whether it is on in production: Not confirmed | `backend/src/workers/trace-retention.ts` |

## When something fails or is slow
- **Sending fails or we are busy.** The sender gets a "try again" answer. Whether spans are kept on the customer's side depends on their SDK and its limits.
- **A message is broken.** It is tried again, then put aside so it does not block the others. `backend/src/workers/shared/poison-safe-worker.ts`
- **Finishing fails.** It is tried again with longer waits, then put aside for repair. `backend/src/workers/trace-finalizer/recovery-retry-policy.ts`
- **The AI service is down.** Traces still arrive and are stored. Detections and investigations come late or fail. A failed check is logged and is not shown as "clean".
- **The queue is long.** Data shows up late. It waits in the queue. How long the queue keeps it: Not confirmed.
- **An alert cannot be sent.** It is tried again. In rare cases the same incident alert can arrive twice. `docs/incident-slack-alerts.md`
- **A sandbox machine dies.** Its job is noticed and taken back. If the agent cannot start, the result is "Your agent couldn't run", not a failed idea. `backend/src/services/SandboxTesting/reconciler.ts`

## What is stored where
- **ClickHouse:** the spans and the numbers behind search and analytics.
- **Postgres:** accounts, projects, the trace list, detections, incidents, evals, experiments, alert rules.
- **S3 file storage:** very large inputs and outputs, archives, uploaded code.
- **Redis:** short-lived work queues, locks and alert waiting times.
- **Kafka:** the queue between the steps above.
- How long data is kept depends on the plan. See https://docs.neatlogs.com/docs/workspace/data-and-security

## How teams are kept apart
- An organization holds projects. Every trace, detection and incident belongs to one project.
- Every request is first tied to a person or key and to what it may open. Then the role is checked. `backend/src/lib/tenant-context.ts`, `backend/src/middleware/authorize.ts`
- Project roles: Viewer (read and comment), Member (work), Admin (settings). Organizations also have an owner and admins.
- US and EU are separate systems. A key for one does not work in the other.
- Whether the database itself also blocks reading across teams: Not confirmed. We saw the checks in the app code.

## Connections
- **Chat:** Slack, Discord. **Tickets:** Linear, Jira. **Code:** GitHub. **Work tools:** Notion, Asana, Basecamp (connect only).
- **Coding tools:** Claude Code, Codex, Cursor. The CLI and MCP server work with these.
- **Trace imports:** Langfuse, LangSmith, Braintrust, Raindrop, Phoenix, Arize AX, Laminar. Docs: https://docs.neatlogs.com/docs/get-started/import
- **Out:** webhooks, public API. **Models:** ours by default, or the customer's own key.
- Bitbucket code exists but the docs do not list it. Not confirmed.
- Code: `backend/src/lib/integrations/providers.ts`

## Where docs and code disagree
- The docs say any organization member can connect Slack. The code asks for an owner or admin (`backend/src/lib/integrations/oauth-routes.ts`).
- The docs say neatlogs does not run your agent. That is true for local experiments only.
- Docs pages describe the incidents board in two ways. The newer one has "All", "New", "Changed". Trust that one.

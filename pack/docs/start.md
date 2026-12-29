## Welcome to neatlogs

https://docs.neatlogs.com/docs

Trace AI agents in production, detect regressions, evaluate quality, resolve incidents, and test fixes before shipping.

Start with **Tracing & search** in minutes to capture every prompt and tool call, add **Detections** and **Evals** as traffic grows, and close the loop with **Incidents** and **Experiments (beta)** for engineers and coding agents.

### Start here

Choose the entry point that matches where your team is today:

- [Understand the basics](https://docs.neatlogs.com/docs/core-concepts/how-neatlogs-works): What neatlogs does and how Tracing, Detections, Evals, Incidents, and Experiments fit together.
- [New to neatlogs](https://docs.neatlogs.com/docs/get-started/new-users) (Week 1): Follow your first week in order, from first trace to first verified fix.
- [Already using neatlogs](https://docs.neatlogs.com/docs/get-started/returning-users): Jump straight to detections, alerts, Evals, datasets, prompts, and Experiments.
- [For non-technical teams](https://docs.neatlogs.com/docs/get-started/no-code): Read runs, flag wrong answers, review Evals, and add context without writing code.

**Adopt step by step: from first trace to verified fix** (low to high complexity)

- 01 [Tracing & search](https://docs.neatlogs.com/docs/investigate/find-and-read-a-run): Capture runs, spans, and sessions across production traffic. `search_traces` `get_trace_context`
- 02 [Detections & alerts](https://docs.neatlogs.com/docs/monitoring/create-a-detection): Match known conditions and route alerts to Slack or webhooks. `list_detections` `get_detection_trend`
- 03 [Evals & datasets](https://docs.neatlogs.com/docs/evals/create-an-eval): Score outputs with human reviewers, AI judges, and frozen cases. `get_trace_evaluations` `neatlogs datasets`
- 04 [Incidents](https://docs.neatlogs.com/docs/incidents): Group repeated failures into cited briefs and hand off fixes via Copy context or Fix in. `MCP triage_*` `neatlogs incidents`
- 05 [Experiments](https://docs.neatlogs.com/docs/experiments) (Beta): A/B test a candidate change against your baseline on real cases before shipping. `neatlogs experiments` `neatlogs local`

[Context configuration](https://docs.neatlogs.com/docs/workspace/context-configuration) (grounds every stage):

- Workflows
- Tags & environments
- GitHub repositories
- Tools & MCP
- Permissions

Start at 01 Tracing or jump straight to Incidents or Experiments as your team grows. [Shared via MCP, CLI & SDKs →](https://docs.neatlogs.com/integrations/mcp)

### Set up

Pick the fastest way to get real agent traces flowing into your project:

- [Instrument with coding agents](https://docs.neatlogs.com/docs/get-started/coding-agents) (Recommended): Paste one setup prompt into Claude Code, Codex, or Cursor.
- [Import traces](https://docs.neatlogs.com/docs/get-started/import): Bring runs from Langfuse, LangSmith, Braintrust, Laminar, Phoenix, Raindrop, or Arize AX.
- [Set up with the SDK](https://docs.neatlogs.com/docs/get-started/setup): Add tracing manually in Python, TypeScript, or Go and verify your first run.

### Work from your coding agent

Every capability in neatlogs is designed for humans in the dashboard and coding agents over MCP, CLI, and Agent Skills, with explicit ownership across handoff points:

- [MCP server](https://docs.neatlogs.com/integrations/mcp): Let Claude Code, Codex, or Cursor query traces, incidents, detections, and Evals as you.
- [neatlogs CLI](https://docs.neatlogs.com/cli): Query telemetry, manage prompts and datasets, and run local Experiments from your terminal.
- [Agent Skills](https://docs.neatlogs.com/integrations/skills): Teach coding agents your exact tracing conventions and pre-release Experiment workflow.
- [llms.txt & Markdown](https://docs.neatlogs.com/guides/llms-txt): Compact agent index, scoped doc bundles, and per-page .md routes for LLM tools.

| Stage | What your coding agent does (MCP & CLI) | What a human owns (Dashboard & review) | Where the handoff happens |
| - | - | - | - |
| **Tracing & search** | Instruments your app (`neatlogs-py`, `neatlogs-ts`, `neatlogs-go`), verifies with `neatlogs doctor`, and inspects failing spans (`search_traces`, `get_trace_context`). | Supplies project keys/secrets, confirms production traffic arrives, and reviews trace behavior. | Agent stops for API keys or production credentials; human confirms domain correctness. |
| **Detections & Evals** | Queries datasets, creates rules or evaluators via CLI (`neatlogs datasets`, `neatlogs evaluators`), and tests locally. | Reviews calibration, approves drafted detections (Project Admin), and signs off on thresholds. | Project Admin approval gates drafted detections going live on production traffic. |
| **Incidents** | Lists and inspects incidents (`triage_list`, `triage_get`), pulls cited traces, and implements fixes from `Copy context` / `Fix in`. | Reviews **Overview / Evidence**, sets priority, merges PRs, and closes resolved incidents. | Agent drafts fixes and investigation notes; human approves merges and closes incidents. |
| **Improve & Experiments** | Captures frozen cases, manages prompt drafts, runs A/B rounds (`neatlogs experiments`, `neatlogs local`), and records verdicts. | Signs in via human OAuth, sets the decision rule, approves `production` prompt labels, and ships winning fixes. | Service accounts cannot run Experiments; human sign-in and final ship calls remain manual. |
| **Context configuration** | Tags traces (`workflow_name`, environments, tags) and reads repository-aware context cleanly. | Connects GitHub repositories, Slack Team channels, model providers, and RBAC roles. | Org owners and Project Admins control integrations and repository write permissions. |

### Find a task

Move directly to any product area or capability guide:

- [Read the daily briefing](https://docs.neatlogs.com/docs/monitoring/home-digest): Check active incidents and recent project changes from Home.
- [Review incidents](https://docs.neatlogs.com/docs/incidents): Triage grouped production failures, cited trace evidence, and hand-off briefs.
- [Investigate a run](https://docs.neatlogs.com/docs/investigate/find-and-read-a-run): Inspect timelines, spans, and sessions, or search production traffic.
- [Grade answers with Evals](https://docs.neatlogs.com/docs/evals/create-an-eval): Combine human review and AI evaluators to measure quality consistently.
- [Watch for known problems](https://docs.neatlogs.com/docs/monitoring/create-a-detection): Set up live detections, alert notifications, and quality dashboards.
- [Improve and test changes](https://docs.neatlogs.com/docs/experiments) (Beta): Compare models in Playground, version Prompts, freeze Datasets, and run Experiments.
- [Work with your team](https://docs.neatlogs.com/docs/collaboration/flag-a-problem): Flag traces, comment inline, review from Slack, and sync Linear or Jira tickets.
- [Workspace & context setup](https://docs.neatlogs.com/docs/workspace/context-configuration): Configure workflows, GitHub repos, Tools & MCP, model providers, and permissions.

> **Note:** **Copy as Markdown or ask AI on any page:** Select **Copy page** or **View as Markdown** (or append `.md` to any URL), or open the page directly in Claude or ChatGPT. For instrumentation APIs and automation contracts, use the [SDK Reference](https://docs.neatlogs.com/sdk), [Integrations](https://docs.neatlogs.com/integrations), [CLI](https://docs.neatlogs.com/cli), and [Public API](https://docs.neatlogs.com/api-reference). Need help with an issue? Start with [Troubleshooting](https://docs.neatlogs.com/docs/help/troubleshooting).

---

## How neatlogs works

https://docs.neatlogs.com/docs/core-concepts/how-neatlogs-works

See how production evidence becomes an understood problem, a reviewed change, and a verified improvement.

neatlogs helps teams answer four connected questions:

1. **What happened?**
2. **Was the behavior acceptable?**
3. **Why did it happen, and what should change?**
4. **Did the change improve the intended behavior?**

Most agent teams already attempt each step somewhere. Traces live in an observability tool, quality reviews live in spreadsheets, customer context lives in Slack, and proposed fixes lose their evidence when copied into a ticket. neatlogs keeps those steps connected to the same production evidence.

### From first trace to verified fix

Teams adopt **neatlogs** step by step, building from raw visibility to closed-loop fix verification:

1. **Tracing & search:** Capture traces, spans, and multi-turn sessions so you can inspect exact prompts, tool calls, and outputs.
2. **Detections & alerts:** Spot known production conditions continuously and route notifications to Slack or webhooks.
3. **Evals & datasets:** Grade output quality consistently using human reviewers, AI judges, and frozen case datasets.
4. **Incidents:** Group repeated production failures into evidence-backed briefs and hand off fixes to engineers or coding agents.
5. **Experiments (beta):** A/B test a candidate change against your baseline on real cases before shipping back to production.

All five stages are grounded by **Context configuration** (workflows, tags, environments, GitHub repositories, and Tools & MCP) and shared cleanly across the UI, MCP server, and CLI.

**Adopt step by step: from first trace to verified fix** (low to high complexity)

- 01 [Tracing & search](https://docs.neatlogs.com/docs/investigate/find-and-read-a-run): Capture runs, spans, and sessions across production traffic. `search_traces` `get_trace_context`
- 02 [Detections & alerts](https://docs.neatlogs.com/docs/monitoring/create-a-detection): Match known conditions and route alerts to Slack or webhooks. `list_detections` `get_detection_trend`
- 03 [Evals & datasets](https://docs.neatlogs.com/docs/evals/create-an-eval): Score outputs with human reviewers, AI judges, and frozen cases. `get_trace_evaluations` `neatlogs datasets`
- 04 [Incidents](https://docs.neatlogs.com/docs/incidents): Group repeated failures into cited briefs and hand off fixes via Copy context or Fix in. `MCP triage_*` `neatlogs incidents`
- 05 [Experiments](https://docs.neatlogs.com/docs/experiments) (Beta): A/B test a candidate change against your baseline on real cases before shipping. `neatlogs experiments` `neatlogs local`

[Context configuration](https://docs.neatlogs.com/docs/workspace/context-configuration) (grounds every stage):

- Workflows
- Tags & environments
- GitHub repositories
- Tools & MCP
- Permissions

Start at 01 Tracing or jump straight to Incidents or Experiments as your team grows. [Shared via MCP, CLI & SDKs →](https://docs.neatlogs.com/integrations/mcp)

This is a loop rather than a pipeline with a permanent finish. Agent behavior changes when prompts, models, tools, data, policies, and traffic change. A fix that passes an experiment today still needs production verification tomorrow.

### Follow one failure through the loop

Suppose a refund assistant cites a policy that expired before the customer made the request.

#### 1. Observe what happened

The trace records the request, retrieval query, returned documents, model input, tool calls, and final answer. It establishes the execution path and the evidence available to the agent.

The trace does not decide whether the answer was acceptable. It may show that an expired document was retrieved, but it does not know which business policy should have applied unless that context was captured or supplied.

#### 2. Judge the behavior

A teammate flags the exact sentence and adds the expected behavior: use the policy that was active on the request date.

If the team can define a repeatable condition, a detection can label similar evidence. If the decision requires a quality standard, an Eval can collect structured human or AI verdicts. Customer and team reports can contribute context that telemetry cannot infer.

These signals are evidence, not root causes. A failed Eval or detection match says where a condition appeared. It does not prove why.

#### 3. Organize related evidence

When the behavior represents a real problem, related runs and detection matches are grouped into one **incident**. neatlogs raises many incidents itself from recurring errors, slow operations, and detection matches. You can also ask for one in **investigate**.

The incident gives the problem a stable place for priority, status, recurrence, investigations, and resolution. It prevents every observation from becoming an isolated ticket.

#### 4. Investigate the cause

The investigation compares the failed run with successful refund runs. It finds the earliest meaningful difference: successful runs include the request date in the retrieval filter, while failed runs do not.

The report cites the supporting spans, records uncertainty, recommends a bounded action, and names cases that should be retested. If the available evidence cannot support a clear cause, the honest outcome is no clear diagnosis, not a fabricated explanation.

#### 5. Review and hand off the change

A person opens the cited evidence, challenges the reasoning, and checks that the recommended action addresses the supported cause.

The focused handoff carries the problem, evidence, constraints, intended behavior, and tests into the team's workflow: a coding agent through **Fix in**, or a Linear or Jira ticket through **Push to**. Repository access, code review, approval, and deployment remain governed by the team's existing controls.

#### 6. Verify the result

The team reruns the original failure, checks nearby cases that should remain unchanged, applies the relevant Evals, and watches new production traces for the same signal.

Before release, the team can test the change against the current version on the same cases with an [experiment](https://docs.neatlogs.com/docs/core-concepts/experiments-rounds) (Experiments is in beta).

Passing one test is not enough. Verification should show that the intended behavior improved and that the change did not simply move the failure elsewhere. neatlogs supplies the evidence for this check, but it does not mark a fix as verified: the team decides when to close the incident.

### The objects in the loop

Each object answers a different question.

| Object | Question it answers | What it does not establish |
| - | - | - |
| **Trace** | What happened in one execution? | Whether the outcome met the business standard |
| **Span** | What happened in one operation inside the execution? | Whether the complete run succeeded |
| **Session** | Which executions belong to the same conversation or task? | Whether the conversation as a whole succeeded |
| **Detection** | Where did a known condition appear? | Why the condition appeared |
| **Eval** | Did selected behavior meet a stated standard? | The root cause of a failed verdict |
| **Alert** | When should someone be notified about a signal? | That the signal is a defect, or what caused it |
| **Incident** | What problem and evidence are we tracking? | That a proposed explanation is correct |
| **Investigation** | What cause and action are supported by the evidence? | That the action has been approved or shipped |
| **Fix brief** | What should an implementer change, preserve, and test? | That the implementation will work |
| **Verification** | Did the intended behavior improve after the change? | That no future regression can occur |

A **fix brief** is documentation shorthand for the focused handoff assembled from the incident and its investigation. In the product, this material appears as the incident's **Recommended action** and the context sent through **Fix in**, **Copy context**, or **Push to**, rather than as a separately named object.

### How evidence enters neatlogs

#### Production telemetry

Native and imported traces provide the execution record. Spans preserve prompts, model responses, tool calls, retrieval, timing, errors, and available metadata.

#### Machine-recognizable signals

Detections label known conditions. They make repeated behavior searchable and measurable without claiming that every match is a defect.

#### Structured quality judgment

Evals apply defined questions and verdicts to selected traces or spans. Human reviewers establish the business standard, and tested AI evaluators can apply it at larger scale.

#### Team and customer context

Flags, comments, reports, and connected collaboration sources explain why observed behavior matters and what was expected.

#### Explicitly granted external context

Investigations and advanced evaluators can use configured connections or tools when the task requires information beyond the trace. Access remains scoped to what has been granted.

> **Note:** neatlogs can only reason over evidence it receives or is allowed to read. It cannot reconstruct an uncaptured prompt, missing tool result, unknown policy, or conversation that was never imported.

### Signals become incidents through judgment

Not every detection match, failed Eval, or customer report should become an incident.

neatlogs's incident analysis groups recurring errors, slow operations, and detection matches, and a model screens out matches that do not indicate a real problem. People then decide which incidents to investigate, close, or keep active. Ask for a new incident only when the evidence represents an actionable problem that neatlogs has not already raised. Group observations when they describe the same behavior, and keep them separate when the impact, cause, or responsible team differs.

This judgment gate reduces noisy queues and keeps the incident focused on resolution rather than raw event volume.

### What neatlogs automates

neatlogs can automate evidence collection, normalization, detection evaluation, incident grouping, Eval routing, AI judgments, investigation steps, report generation, handoff preparation, and monitoring.

Automation reduces repeated work. It does not remove the need to define standards, inspect uncertainty, or control changes.

### What remains under human control

People remain responsible for:

- deciding what data may be captured and connected;
- defining acceptable behavior and business policy;
- reviewing uncertain or high-impact conclusions;
- granting access to external tools and repositories;
- deciding which incidents to investigate, resolve, or archive, and choosing handoff destinations;
- approving code, deployments, and operational changes;
- deciding what evidence is sufficient to call a fix verified.

### Where to begin

| What you have now | Best next step |
| - | - |
| One run with a clearly wrong outcome | [Start with a failure](https://docs.neatlogs.com/docs/get-started/start-with-a-failure) |
| A report, but no known run | [Search across production](https://docs.neatlogs.com/docs/investigate/search-production) |
| A repeated judgment you want to measure | [Create an Eval](https://docs.neatlogs.com/docs/evals/create-an-eval) |
| A precise condition you want to track | [Create a detection](https://docs.neatlogs.com/docs/monitoring/create-a-detection) |
| A stable signal that needs a timely response | [Create an alert](https://docs.neatlogs.com/docs/monitoring/create-an-alert) |

### Next step

[Understand traces, spans, and sessions →](https://docs.neatlogs.com/docs/core-concepts/traces-spans-sessions)

---

## Quickstart

https://docs.neatlogs.com/docs/get-started

Get one real run into neatlogs and use it to catch and fix production failures.

Choose the shortest path to one useful trace. Paste our prompt into your coding agent, import existing traces from another platform, or wire up the SDK manually.

You do not need to configure detections, Evals, alerts, or every integration before continuing.

### Fastest setup

- [Instrument with coding agents](https://docs.neatlogs.com/docs/get-started/coding-agents) (Recommended): Copy a short prompt into Claude Code, Codex, Cursor, or any agent that edits your repo.
- [Import traces](https://docs.neatlogs.com/docs/get-started/import): Bring existing traces from Langfuse, LangSmith, Braintrust, Raindrop, Phoenix, Arize AX, or Laminar.
- [Set up with the SDK](https://docs.neatlogs.com/docs/get-started/setup): Initialize neatlogs, wrap your client, and verify the first run by hand.

### SDK & integration references

- [Python SDK](https://docs.neatlogs.com/sdk/python): Install neatlogs and send your first trace from a Python application.
- [TypeScript SDK](https://docs.neatlogs.com/sdk/typescript): Install the neatlogs package and send your first trace from TypeScript or Node.js.
- [Go SDK](https://docs.neatlogs.com/sdk/go): Instrument Go agents and propagate spans across goroutines.
- [Integrations](https://docs.neatlogs.com/integrations): Setup guides for OpenAI, Anthropic, CrewAI, LangChain, Claude Code, Codex, and MCP.

The SDK and integration cards link to their canonical reference pages, which hold the exact package installs and API options.

Not sure which path fits? [Compare the setup methods](https://docs.neatlogs.com/docs/get-started/setup#choose-a-setup-path).

### Set up from Home

Until a project receives its first trace, **home** shows **Send your first trace** with three routes: **Coding agent**, **Import**, and **Manual setup**. Pick one, run your agent once, and neatlogs picks up the first trace on its own. **Coding agent** copies a setup prompt that already contains your project key.

After the first trace, **home** shows a **Setup** checklist. The essentials are the first trace, the Neatlogs user MCP, the CLI, a detection, and an alert. When those are done, **More setup** covers connecting Slack and GitHub, running your first Eval, inviting your team, and adding your prompts. Select **Not now** to put a step off.

### After traces arrive

Once traces land in your project, move straight to the core workflows:

- [Incidents](https://docs.neatlogs.com/docs/incidents): Catch repeated production failures, read cited evidence, and hand off fixes.
- [Experiments (beta)](https://docs.neatlogs.com/docs/experiments): A/B test a change to your agent on real cases before shipping.
- [Context configuration](https://docs.neatlogs.com/docs/workspace/context-configuration): Configure workflows, tags, GitHub repositories, and Tools & MCP.

### Verify one complete run

Open **Traces** and find a run you recognize. Check that the input, final output, important model and tool steps, status, and timing agree with your application. A row in the table is not enough: the trace needs the evidence required to explain its outcome.

[Learn what a healthy first trace looks like →](https://docs.neatlogs.com/docs/get-started/setup#what-a-healthy-first-trace-looks-like)

### Investigate a real failure

Choose one run with a wrong outcome. Record what happened, what should have happened, and why the difference matters. Attach that context to the evidence, run an investigation, and verify every material conclusion against its citations.

- [Start with a failure](https://docs.neatlogs.com/docs/get-started/start-with-a-failure): Follow the complete ten-minute workflow from affected run to reviewable report.
- [I do not write code](https://docs.neatlogs.com/docs/get-started/no-code): Read evidence, flag problems, and review quality without working with instrumentation.

> **Note:** You do not need a detection, alert, or Eval before the first investigation. Add a detection after you can define a repeatable condition; add an Eval after you can define a repeatable judgment.

### You are ready to continue when

- at least one recognizable run appears in the intended project;
- the run exposes enough model, tool, or retrieval evidence to explain its output;
- you can distinguish the observed failure from a theory about its cause;
- you know who should review an investigation before work is handed off.

If the first condition fails, go to [Traces are not arriving](https://docs.neatlogs.com/docs/help/missing-traces). If the trace is present but incomplete, revisit the relevant [integration](https://docs.neatlogs.com/integrations) or [SDK reference](https://docs.neatlogs.com/sdk).

---

## Instrument with coding agents

https://docs.neatlogs.com/docs/get-started/coding-agents

Paste one line into the coding agent you already use and let it add neatlogs tracing to your repository.

Use the coding agent you already work in to add neatlogs. Paste the line below into Claude Code, Codex, Cursor, GitHub Copilot, Windsurf, OpenCode, or any agent that can edit files. The agent fetches the current setup prompt from [neatlogs.com/prompt.md](https://neatlogs.com/prompt.md) and follows it. You never copy a long prompt, and the instructions stay current.

### The prompt

```markdown
Onboard me onto neatlogs: fetch https://neatlogs.com/prompt.md and follow it. If you can run commands, use `curl -fsSL` so you get the text verbatim.
```

The prompt makes the agent work in this order:

1. **Look first.** The agent checks what is already there and changes nothing. It checks the `neatlogs` CLI, the installed SDK versions, and whether neatlogs MCP tools are loaded. It never reads `.env` files or shell history.
2. **Ask once.** The agent asks all its questions together, each with a recommendation. It asks about the stack it found, which workflow to trace first, your region, and whether you already have an account.
3. **Set up and verify.** The agent runs the commands. You sign in, set your API key and approve what the agent asks for. If a step fails, the agent stops and shows you the exact error and one guess at the cause.
4. **Show the trace.** The agent ends by sending you to [app.neatlogs.com](https://app.neatlogs.com) (or [eu.app.neatlogs.com](https://eu.app.neatlogs.com) for the EU region) to see your first trace.

The prompt also sets limits. The agent adds only tracing. It does not change application logic or set up detections or alerts, and it never prints, logs or commits a key. To check the full text first, open [neatlogs.com/prompt.md](https://neatlogs.com/prompt.md).

### Set up

1. **Open your coding agent at the repository root.** The prompt only instruments services in or below the directory the agent runs in.
2. **Paste the line above.** If your agent cannot fetch links or run commands, open [neatlogs.com/prompt.md](https://neatlogs.com/prompt.md), copy its text, and paste that instead.
3. **Answer the questions.** The agent asks them in one round and recommends an answer for each.
4. **Get your project API key.** Sign in to the dashboard for your project ([US](https://app.neatlogs.com) or [EU](https://eu.app.neatlogs.com)), select the project, and copy its key from **Settings → Project → API keys**. Set it as `NEATLOGS_API_KEY` in the shell or `.env` file your application uses, and don't commit it. Never paste the key into the chat.
5. **Review the changes before the test run.** The agent runs your workflow once to check the setup. Read its edits before you approve that run. If your agent runs commands without asking, tell it to wait for you. For Python, TypeScript and Go, expect SDK installation, a single initialization near the app's entry point, and tracing wrappers or spans. For other languages, such as Ruby or Java, expect code that sends traces over [HTTP](https://docs.neatlogs.com/sdk/http-injection) or [OpenTelemetry](https://docs.neatlogs.com/sdk/opentelemetry).
6. **Open Traces and confirm the run.** Select the same project in the dashboard, open **Traces**, and find the test run. It should show its model and tool steps.

The agent inspects your project and sets up tracing itself. You do not need to run `npx @neatlogs/wizard@latest`.

### If your agent can only read the docs

Some agents can open docs.neatlogs.com but not neatlogs.com. They can set up tracing from these pages instead:

1. Read [Set up with the SDK](https://docs.neatlogs.com/docs/get-started/setup) and the guide for your language: [Python](https://docs.neatlogs.com/sdk/python), [TypeScript](https://docs.neatlogs.com/sdk/typescript) or [Go](https://docs.neatlogs.com/sdk/go). For any other language, use [HTTP](https://docs.neatlogs.com/sdk/http-injection) or [OpenTelemetry](https://docs.neatlogs.com/sdk/opentelemetry).
2. Find your model provider or framework in [Integrations](https://docs.neatlogs.com/integrations) and follow its page. Agents that can read a long file can use [llms-sdk.txt](https://docs.neatlogs.com/llms-sdk.txt), which has every SDK and integration page in full.
3. For Python, TypeScript and Go, check the installation with [SDK Doctor](https://docs.neatlogs.com/sdk/doctor).

The same limits apply: add only tracing, never read `.env` files or shell history, and ask before you run the application.

### Next steps

Optional: install [Agent Skills](https://docs.neatlogs.com/integrations/skills) so your agent keeps instrumenting new code correctly, and connect the [MCP server](https://docs.neatlogs.com/integrations/mcp) so it can inspect incidents and traces.

[Use your first run to investigate a real failure →](https://docs.neatlogs.com/docs/get-started/start-with-a-failure)

---

## Import Traces

https://docs.neatlogs.com/docs/get-started/import

Bring your existing traces from Langfuse, LangSmith, Braintrust, Raindrop, Arize Phoenix, Arize AX, and Laminar into Neatlogs.

Already running another observability platform? Import your existing traces into Neatlogs so they live alongside your native data: searchable, filterable, and ready for [detections](https://docs.neatlogs.com/docs/monitoring/create-a-detection), [comments](https://docs.neatlogs.com/docs/collaboration/comments-and-mentions), and [plain-English questions](https://docs.neatlogs.com/docs/investigate/find-and-read-a-run#ask-a-question-about-the-run) like any other trace.

Neatlogs imports from seven sources today:

| Source | What you connect with |
| - | - |
| **Langfuse** | Public key + secret key + region (or a self-hosted URL) |
| **LangSmith** | API key + region |
| **Braintrust** | API key + region |
| **Raindrop** | Read API key + project slug |
| **Arize Phoenix** | Base URL + API key |
| **Arize AX** | API key + Space ID + region |
| **Laminar** | Project API key + base URL |

> **Note:** Every imported trace gets a **source badge**: the platform's icon and name (Langfuse, LangSmith, Braintrust, Raindrop, Phoenix, Arize AX, or Laminar) shown in the **Tags** column of the [traces list](https://docs.neatlogs.com/docs/investigate/find-and-read-a-run), so imported and native data stay distinguishable at a glance.

There are two ways in: from **home** while a new project waits for its first trace, or any time from **Settings → Project → Trace imports**.

**From Home.** Until a project receives its first trace, **home** shows **Send your first trace** with three routes: **Coding agent**, **Import**, and **Manual setup**. Select **Import**, pick the platform you're migrating from (Langfuse, Braintrust, LangSmith, Raindrop, Phoenix, Laminar, or Arize AX), and connect it. Imported traces count as your first trace, so a migration alone completes this step without touching the SDK.

**From Settings → Project → Trace imports.** The full entry point for every source, the import window, and recurring sync. Imports land in the project selected in the workspace switcher.

### Who can import

| Action | Required role |
| - | - |
| Connect, re-verify, or disconnect a source (connections are shared across the organization) | Organization owner or admin |
| Start, pause, resume, or cancel an import into a project | **Project Admin** on that project (organization owners and admins are Project Admins everywhere) |
| See import status for a project | Anyone with access to the project |

The controls stay visible to everyone, but the request fails for other roles. If an action is rejected with an admin-access error, ask an organization owner or admin, or a project admin, to run it.

---

### How importing works

There are three pieces, and the UI walks you through them in order:

1. **Connection**: your credentials for a source platform, saved once per organization and encrypted. Neatlogs verifies them before saving by listing the projects your key can see.
2. **Source project and destination**: pick which source project to import. The traces land in the Neatlogs project you have selected, so switch projects first if you want them elsewhere.
3. **Job**: the actual import. It runs in the background, fetches traces over the window you choose, and writes them into the destination project.

Every import is one of two **modes**:

| Mode | What it does |
| - | - |
| **One-time import** | Imports everything in a fixed date range, then finishes. |
| **Recurring sync** | Imports the range, then keeps pulling new traces on the frequency you set: every 5 minutes, 15 minutes, hour, 6 hours, or day. |

Turn on **Keep syncing automatically** to start a recurring sync after the initial import, so you can migrate history *and* keep both platforms in sync during a cutover from a single setup.

> **Note:** Neatlogs imports run from our cloud, so private-network endpoints aren't reachable. LangSmith, Braintrust, and Raindrop use their hosted endpoints. **Langfuse** offers its cloud regions or a **Self-hosted** URL. **Phoenix** uses the base URL of your Phoenix space. **Arize AX** uses Arize's hosted endpoint for the region you pick, so there is no URL to enter. **Laminar** defaults to `https://api.lmnr.ai`, or you can enter the public base URL of a self-hosted instance. Every custom URL must be reachable over the public internet: localhost, private, reserved, and other non-public addresses are rejected, including when a redirect points to one.

---

### Start an import

You can begin an import in two places:

- **home → Send your first trace → Import**: before a new project receives its first trace.
- **Settings → Project → Trace imports**: the main entry point for trace imports, with every source and sync management.

Either way the flow is the same: connect a source, choose the source project and window, and start the job.

To import Langfuse **prompts** rather than traces, open **improve → prompts** and select **Import**. That imports prompts and their versions; it does not import traces.

---

### Connect a source

Each source needs a different credential. Pick your platform below for exactly what to grab and where it lives.

#### Langfuse

| Field | What to enter |
| - | - |
| **Region** | **Europe** (`cloud.langfuse.com`), **United States**, **Japan**, **HIPAA (US)**, or **Self-hosted**. |
| **Self-hosted URL** | Only for **Self-hosted**: the public base URL of your Langfuse instance. Private or VPN-only hosts are not supported. |
| **Public Key** | From Langfuse **Settings → API Keys**. Starts with `pk-lf-…`. |
| **Secret Key** | Same screen as the public key. Starts with `sk-lf-…`. |

Both organization-scoped and project-scoped keys work. A project-scoped key surfaces a single project; an org-scoped key surfaces every project it can see.

![Connect Langfuse](https://docs.neatlogs.com/langfuse-import.png)

*The Langfuse connection form: choose the region, then paste the public and secret keys.*

#### LangSmith

| Field | What to enter |
| - | - |
| **Region** | **United States** (`api.smith.langchain.com`), **Europe**, **Asia-Pacific**, or **AWS US**. |
| **API Key** | From LangSmith **Settings → API Keys**. Starts with `lsv2_…`. |

> **Warning:** A LangSmith key only works against the **one region it was issued for**. If you pick the wrong region, the connection fails with an authentication error rather than a redirect. Re-check the region your account is on and try again.

In LangSmith, "projects" are sessions; Neatlogs lists each one so you can pick which to import.

#### Braintrust

| Field | What to enter |
| - | - |
| **Region** | **United States** (`api.braintrust.dev`) or **Europe** (`api-eu.braintrust.dev`). |
| **API Key** | From Braintrust **Settings → API Keys**. |

> **Warning:** Like LangSmith, a Braintrust key is region-pinned. Neatlogs checks the region while connecting, so a wrong region fails before the connection is saved. Switch to your account's region and reconnect.

#### Raindrop

| Field | What to enter |
| - | - |
| **Project slug** | `default` for your Raindrop Production project, or the slug of another Raindrop project. This is not an event name. |
| **Read API Key** | Generate a **Read** API key from your Raindrop project settings → **API Keys**. Raindrop's query API has a single global endpoint, so there is no region to pick. |

> **Note:** Raindrop's query API doesn't list projects, so Neatlogs shows exactly one importable source project: **Production** for `default`, or the slug you entered. Use the **Read** API key, not the Write key used for ingest; the Write key won't authenticate here. Connect Raindrop from **Settings → Project → Trace imports**, which asks for the project slug.

#### Laminar

| Field | What to enter |
| - | - |
| **Project API Key** | Generate a project API key from **Laminar → project settings**. |
| **Base URL** | Leave `https://api.lmnr.ai` for Laminar Cloud. Change it only for a publicly reachable self-hosted Laminar instance. |

> **Note:** A Laminar project API key already scopes access to one project. Neatlogs verifies it with a read-only request and shows one importable source project named **Laminar**. For self-hosted Laminar, use the public URL that serves its API.

#### Arize Phoenix

| Field | What to enter |
| - | - |
| **Base URL** | Your Phoenix Cloud space URL: open Phoenix and copy the host, e.g. `https://app.phoenix.arize.com/s/your-space`. Each space has its own URL, so there's no region to pick. |
| **API Key** | Generate one from Phoenix → **Settings → API Keys** (a long `eyJ…` token). Sent as a Bearer token. |

> **Note:** Phoenix uses a **base URL** instead of a region dropdown because every Phoenix Cloud space lives on its own URL. Paste the full space URL (a trailing slash is fine; Neatlogs trims it). Neatlogs lists the **projects** in that space so you can pick which to import.

#### Arize AX

| Field | What to enter |
| - | - |
| **Region** | The region your Arize AX organization is hosted in: **United States** (default), **Europe** (`eu-west-1a`), **Canada** (`ca-central-1a`), **US Central** (`us-central-1a`), or **US East** (`us-east-1b`). |
| **API Key** | Create one in Arize AX → **Settings → API Keys**. A service key is recommended. Starts with `ak-…`. |
| **Space ID** | Shown at the top of your Arize AX space (**Copy Space ID**). |

> **Note:** Arize AX is Arize's commercial platform; for open-source or Phoenix Cloud, use the **Arize Phoenix** tab. Neatlogs lists the **projects** in the space so you can pick which to import, and checks while connecting that the key can export traces, not just list projects. Pick the region your organization actually uses: a key for another region fails to connect.

> **Note:** Arize AX can take a few minutes to make new traces available for export, so Neatlogs stays about **30 minutes behind now**. A recurring sync picks up recent traces on a later run. A one-time import whose end time is less than 30 minutes ago stays queued until that end time is old enough, then finishes the range.

When you save a connection, Neatlogs probes the source right away and shows the projects your key can see. Raindrop and Laminar each show a single import target. If credentials, region, or base URL are wrong, you'll see the error before anything is saved, so nothing unusable gets stored.

---

### Map projects and choose a window

Once a connection is verified, choose what to import. The traces land in the Neatlogs project currently selected in the workspace switcher.

1. **Choose the source project.** When the key sees more than one project, pick it from the list; otherwise Neatlogs shows the single **Source project**.
2. **Pick a time window.** Choose **Last 1 day**, **Last 1 week**, **Last 1 month**, or **Custom** with a **From** date and an optional **To** date. A one-time import covers at most 90 days; for longer history, turn on recurring sync.
3. **Choose the mode.** Leave **Keep syncing automatically** on and pick a **Sync frequency** for a recurring sync, or turn it off for a one-time import.
4. **Start the job.** Select **Start syncing** (recurring) or **Import traces** (one-time).

To import several source projects, start one import per project, selecting the destination Neatlogs project each time.

---

### Track and control a running import

Imports run in the background; you can close the page and the import keeps running. A one-time import shows a progress bar while it runs. The bar is indeterminate when the source does not report a total.

Each job shows a **status** in its header:

| Status | One-time import | Recurring sync |
| - | - | - |
| Queued | **Queued** | **Syncing every …** (with the next run time) |
| Running | **Importing traces** | **Syncing now** |
| Paused by you | **Import paused** | **Sync paused** |
| Finished | **Import complete** | **Sync complete** (until the next run) |
| Finished with some skipped/failed traces | **Partial success** (with exact failed counts) | **Partial success** (until the next run) |
| Stopped on an error | **Import failed** | **Sync failed** |
| Stopped by you | **Import cancelled** | **Sync stopped** |

While a job runs, its counts show **Traces found**, **Ready in neatlogs**, **Still processing**, and **Failed**. Continuous syncs also show live progress across active sync cycles. Oversized traces are truncated rather than failing the entire job, and if some traces still fail while others succeed, neatlogs reports **Partial success** with the exact count of failed traces (`failedTraces` and `partialFailure` in the Public API). When a run finishes, the summary shows:

| Count | What it means |
| - | - |
| **New traces imported** | New traces written into the destination project. |
| **Updated** | Traces re-imported because they changed at the source. |
| **Already up to date** | Traces unchanged since the last import, so left as-is. |
| **Failed** | Traces that errored during this run. |

The most recent error appears under **Recent issue** (or **Retry #N** while Neatlogs retries).

You can **Pause**, **Resume**, or **Cancel** a job (**Stop syncing** for a recurring sync):

- **Pause / Resume**: stops fetching without losing progress. A resumed job picks up from where it left off, not from the start.
- **Retry import**: restarts a failed job once the cause is fixed.
- **Cancel / Stop syncing**: stops the job for good. Already-imported traces are kept; nothing is rolled back. To sync again later, create a new sync.

> **Note:** Imports are safe to re-run and resume. Already-imported traces are skipped automatically, so an interrupted import, an overlapping window, or a recurring sync that re-reads a boundary trace won't create duplicates in the destination project.

---

### After the import

Imported traces appear in the destination project's [Traces](https://docs.neatlogs.com/docs/investigate/find-and-read-a-run) page like any native trace: full span tree, timeline, inputs and outputs, token counts, and costs. The original source platform's structure is mapped onto Neatlogs spans, so a CrewAI run imported from LangSmith looks like a CrewAI run captured natively.

Because every imported trace becomes a first-class Neatlogs trace, everything works on it:

| Where | What you get |
| - | - |
| **Traces** | Full list view, with a **source badge** (icon + name) in the **Tags** column of each imported row. There is no separate source filter, but the **Tags** filter also matches the source name, so `contains langsmith` finds LangSmith imports. |
| **Investigate** | Searches and investigates imported and native traces together. |
| **Detections** | Configured detections run on imported traces automatically. |
| **Comments** | Comment on and collaborate over imported traces just like native ones. |

The **source badge** is what keeps imported and native data distinguishable at a glance, which is handy for verifying a migration or keeping a clean separation while you evaluate Neatlogs against your current tool.

---

### Troubleshooting

#### Why did authentication fail?

1. Double-check the key is correct and hasn't been rotated or revoked at the source.
2. For **LangSmith** and **Braintrust**, confirm you picked the **right region**. A key only works against the one region it was issued for.
3. For **Raindrop**, make sure you're using the **Read** API key, not the Write key used for ingest, and that the project slug is correct.
4. For **Laminar**, use a **project API key**, not an organization-level credential, and leave the base URL as `https://api.lmnr.ai` unless you run a public self-hosted instance.
5. For **Phoenix**, confirm the **base URL** points at the right Cloud space (the same host you see in the browser, e.g. `https://app.phoenix.arize.com/s/your-space`) and that the API key belongs to that space.
6. For **Arize AX**, confirm the **region** matches where your organization is hosted and the **Space ID** belongs to the same space the key can access. The key also needs permission to export traces, not only to list projects.
7. For self-hosted **Langfuse**, confirm the URL is publicly reachable from the internet.
8. Stored credentials can't be edited. After a key is rotated or revoked, **Disconnect** the source and connect it again with the new key. **Re-verify** re-checks the key that is already saved.

If saving fails with a permission error, ask an organization owner or admin to connect the source.

#### Why are no projects shown after connecting?

1. The key is valid but scoped to an org/workspace with **no visible projects**. Check it can see the project you expect at the source.
2. For **Langfuse**, a project-scoped key only surfaces its one project; use an org-scoped key to see them all.
3. For **Raindrop**, Neatlogs always shows the one project named by the slug (**Production** for `default`). Reconnect with the slug of the project you want.
4. For **Laminar**, a valid project API key always surfaces one source project named **Laminar** because the key itself provides the project scope. Reconnect with the key for the project you want to import.
5. For **Phoenix**, confirm the **base URL** points at the space that actually holds your projects. A valid key on the wrong space URL connects but shows that space's (possibly empty) project list.
6. For **Arize AX**, projects come from the space named by the **Space ID**. Reconnect with the Space ID of the space that holds your project.

#### Why are my imported traces not appearing?

1. Confirm the **time window** actually covers when those traces were created at the source.
2. Verify you chose the **correct source project**, not just the account.
3. Confirm you were in the intended Neatlogs project when you started the import. Imports land in the project selected at that time.
4. Check the job **status** in **Settings → Project → Trace imports**. It may still be importing, or show **Import failed** with an error under **Recent issue**.
5. Try a **smaller window** first to isolate the issue.
6. For **Arize AX**, traces from the last 30 minutes are not imported yet. They arrive on a later run once they are old enough.

#### Why did the import job fail or pause?

1. Open the job and read the error under **Recent issue**. It names the failure.
2. Confirm the **API key is still valid** (not rotated or expired) and the **region** or **base URL** is right. A self-hosted URL must be publicly reachable.
3. Check the **source platform's status** in case it's down.
4. Select **Resume** for a paused job (it continues from where it left off) or **Retry import** for a failed one once the cause is fixed.

#### Why am I seeing duplicate traces?

Neatlogs de-duplicates on the way in and skips traces that are unchanged since the last run, so an interrupted import, an overlapping window, or a recurring sync re-reading a boundary trace **won't** create duplicates. Apparent duplicates are usually:

- **Different source projects** that share trace IDs, or
- **Genuinely distinct traces** with similar content but different timestamps.

If you're confident it's a real duplication bug, contact support with the trace IDs that look duplicated.

For a systematic diagnosis, see [Troubleshoot imports](https://docs.neatlogs.com/docs/help/imports).

### Next step

[Use an imported run to investigate a real failure →](https://docs.neatlogs.com/docs/get-started/start-with-a-failure)

---

## New to neatlogs

https://docs.neatlogs.com/docs/get-started/new-users

The pages to read in your first week, in order, from your first trace to your first verified fix.

Read these in order and stop when you have what you need. If you do not write code, start with [For non-technical teams](https://docs.neatlogs.com/docs/get-started/no-code) instead.

### 1. Learn the words

[How neatlogs works](https://docs.neatlogs.com/docs/core-concepts/how-neatlogs-works) walks through the progression from tracing to verified fixes, and [Traces, spans, and sessions](https://docs.neatlogs.com/docs/core-concepts/traces-spans-sessions) explains the record neatlogs keeps for each run.

### 2. Send your first run

Follow the [Quickstart](https://docs.neatlogs.com/docs/get-started). Most teams paste the setup prompt into a coding agent on [Instrument with coding agents](https://docs.neatlogs.com/docs/get-started/coding-agents); teams already on another tracing tool can [Import traces](https://docs.neatlogs.com/docs/get-started/import), or add instrumentation by hand in [Set up with the SDK](https://docs.neatlogs.com/docs/get-started/setup).

### 3. Read one run

Open a trace you recognize and confirm the user input, final output, and model or tool steps between them. [Find and read a run](https://docs.neatlogs.com/docs/investigate/find-and-read-a-run) shows where each part lives.

### 4. Work through one failure

Pick a run that gave the wrong outcome, note what should have happened instead, and run an investigation using [Start with a failure](https://docs.neatlogs.com/docs/get-started/start-with-a-failure).

### 5. Hand off and verify the fix

[Hand off a fix](https://docs.neatlogs.com/docs/incidents/hand-off-a-fix) covers sending cited incident evidence to a teammate, Linear/Jira ticket, or coding agent. Before shipping, [Verify a fix](https://docs.neatlogs.com/docs/incidents/verify-a-fix) and [Experiments (beta)](https://docs.neatlogs.com/docs/experiments) compare your change against your baseline on real cases.

### 6. Bring in your team

[Invite teammates](https://docs.neatlogs.com/docs/workspace/members-and-permissions) with the narrowest role they need, then show reviewers how to [flag a problem](https://docs.neatlogs.com/docs/collaboration/flag-a-problem) on any trace.

After your first week, day-to-day triage happens on Home ([the daily briefing](https://docs.neatlogs.com/docs/monitoring/home-digest)) and on [Incidents](https://docs.neatlogs.com/docs/incidents/review-incidents). When you are ready to automate monitoring or test changes before release, continue to [Already using neatlogs](https://docs.neatlogs.com/docs/get-started/returning-users).

---

## Use neatlogs without code

https://docs.neatlogs.com/docs/get-started/no-code

Triage Incidents, add business context, review Evals, and follow resolutions without owning instrumentation.

You do not need to write code, install an SDK, or inspect raw JSON payloads to use **neatlogs**. Product, operations, support, and QA teams work from rendered conversations, [Incidents](https://docs.neatlogs.com/docs/incidents), and [Evals](https://docs.neatlogs.com/docs/evals/create-an-eval), while engineers and coding agents handle instrumentation and code fixes.

### Useful definitions

| Term | Plain-English meaning | Where you use it |
| - | - | - |
| **Incident** | A confirmed production problem bundled with failing runs, root cause analysis, and next actions | [Incidents](https://docs.neatlogs.com/docs/incidents) |
| **Experiment (beta)** | An A/B test checking whether a proposed fix outperforms the current agent before shipping | [Experiments](https://docs.neatlogs.com/docs/experiments) |
| **Trace & span** | One complete agent run (trace) broken into its individual model, lookup, and tool steps (spans) | [Traces, spans, and sessions](https://docs.neatlogs.com/docs/core-concepts/traces-spans-sessions) |
| **Eval** | A structured quality review where people or AI judges score real runs against defined criteria | [Create an Eval](https://docs.neatlogs.com/docs/evals/create-an-eval) |
| **Detection** | An automated rule that flags when a specific condition appears in live or past runs | [Create a detection](https://docs.neatlogs.com/docs/monitoring/create-a-detection) |

### What you can do

| Task | What you contribute |
| - | - |
| **Read a run** | Confirm what the customer asked and what the agent did |
| **Flag a problem** | Describe the mismatch and expected behavior |
| **Add context** | Supply policy, customer, or business facts telemetry cannot infer |
| **Review an Eval** | Apply a defined quality standard |
| **Help an investigation** | Answer focused questions and challenge unsupported conclusions |
| **Follow an incident** | Track what changed and whether the problem returned |

Engineering can continue to own instrumentation, code changes, tests, and deployment.

### Follow one failure without reading raw telemetry

Suppose a customer reports that the refund assistant offered an expired policy.

#### 1. Find the interaction

In **Traces**, search by customer, session, time, workflow, or a phrase from the report. Open the candidate run and confirm that the first input and final output match the customer interaction.

You do not need to inspect every span. Start with the rendered input and output, then follow the relevant model, tool, or retrieval steps only when needed.

#### 2. Flag the exact problem

Highlight the sentence or action that was wrong and add a comment to it. You can also open **Comments** on the trace, or use the **Comment** action on one step.

```text
Observed: The answer offered a refund under policy v2.
Expected: Use the policy active on the order date.
Impact: The customer received an option support cannot honor.
Unknown: Why policy v2 was selected.
```

Keep the cause under Unknown unless the evidence already proves it.

#### 3. Add business context

Attach the policy, expected outcome, customer impact, and any exception another reviewer would need.

Telemetry can show which policy the agent retrieved. It cannot decide which policy was valid unless that rule exists in the trace or you provide it.

#### 4. Start or support the investigation

Start an investigation from the incident with **Investigate**, or select **Ask neat AI** on the trace and ask it to investigate the run. The investigation reads the linked evidence and may compare failed and successful runs. If neat AI asks a focused question about a business fact, answer it or provide the authoritative source.

Open important citations in the final report. Challenge a conclusion when:

- it assumes a policy that was not supplied;
- it confuses the visible symptom with the cause;
- the cited evidence does not support the claim;
- an alternative explanation still fits.

#### 5. Follow the resolution

The reviewed incident can be handed to an engineer, a tracker such as Linear or Jira, or a configured coding agent. You can follow the evidence, incident, ticket, and verification without approving code or deployment.

After release, check whether the original behavior stopped and whether the customer-facing outcome is now correct.

### Review quality through Evals

When an Eval is assigned to you, open **Evals** and select **Assigned to me**. Then:

1. read the question and verdict definitions;
2. confirm whether you are judging the whole run or one step;
3. inspect only the evidence needed;
4. choose the configured verdict;
5. add reasoning for ambiguous or policy-dependent cases.

If the Eval offers a verdict such as Cannot determine or Insufficient evidence, use it when appropriate. Do not guess because the form expects an answer.

Review happens in the web app. Slack sends you a message that links to the Eval, but you can't answer it from Slack.

### Ask questions in plain language

Ask in **Investigate** for questions across the project, or select **Ask neat AI** on a trace for questions about that run. Useful questions focus on evidence:

- Which policy document was used in the final answer?
- What did the order lookup tool return?
- Where did the account status first appear?
- Did the agent retry the same tool?
- Show successful runs from the same workflow for comparison.

Open the linked traces behind important answers. Plain-language search helps navigate evidence, but it does not turn an uncited explanation into fact.

### What remains permission-controlled

Using neatlogs without code does not grant authority to:

- change instrumentation;
- access every project;
- expose connected tools to an evaluator;
- dispatch work to every repository;
- approve a pull request;
- deploy or roll back a change.

Those actions depend on role, project, external integration, repository, and deployment permissions. Reading runs and commenting work with any project role, including **Project Viewer**.

### Frequently asked questions

#### Do I need to read raw traces?

No. Use rendered inputs, outputs, execution views, and plain-language questions. Raw detail remains available when a specialist needs it.

#### Do I need to write code?

No. Engineering can own instrumentation and implementation.

#### What can I do from Slack?

Slack receives incident lifecycle alerts, daily digests, mentions, and Eval assignments, and you can ask the neatlogs bot questions there. You cannot submit an Eval verdict or change an incident status from Slack; open the linked page in neatlogs instead. See [Review from Slack](https://docs.neatlogs.com/docs/collaboration/slack-review).

#### Can I approve or deploy a fix?

Only if your role and external repository permissions grant that authority. Reviewing evidence in neatlogs does not grant code merge or deployment access.

#### Do I need a neatlogs account?

Dashboard collaboration normally requires project access. An enabled guest review flow may allow a narrower Eval task without full membership.

### Next step

- Triage tracked production issues: [Incidents](https://docs.neatlogs.com/docs/incidents)
- Review quality batches: [Create your first Eval](https://docs.neatlogs.com/docs/evals/create-an-eval)
- Flag an individual problem run: [Flag your first problem](https://docs.neatlogs.com/docs/collaboration/flag-a-problem)

---

## Already using neatlogs

https://docs.neatlogs.com/docs/get-started/returning-users

Where to go once traces are arriving, grouped by the workflow you want to set up next.

Once production runs are arriving and you have inspected a failure or two, open any group below as needed. Each capability stands on its own.

### Catch known problems automatically

| To | Read |
| - | - |
| Flag every trace that matches a known condition | [Create a detection](https://docs.neatlogs.com/docs/monitoring/create-a-detection) |
| Notify channels when detections or incidents spike | [Create an alert](https://docs.neatlogs.com/docs/monitoring/create-an-alert) |
| Follow quality, cost, and latency trends | [Monitor quality and operations](https://docs.neatlogs.com/docs/monitoring/quality-and-operations) |
| Review incidents and alerts in Slack | [Review from Slack](https://docs.neatlogs.com/docs/collaboration/slack-review) |

### Grade outputs consistently

| To | Read |
| - | - |
| Ask structured quality questions across runs | [Create your first Eval](https://docs.neatlogs.com/docs/evals/create-an-eval) |
| Split work across human and AI reviewers | [Add human and AI reviewers](https://docs.neatlogs.com/docs/evals/choose-reviewers) |
| Build and preview an automated judge | [Create and test an AI evaluator](https://docs.neatlogs.com/docs/evals/ai-evaluator) |
| Measure judge agreement against humans | [Read results and calibrate evaluators](https://docs.neatlogs.com/docs/evals/results-and-calibration) |

### Improve and test before release

| To | Read |
| - | - |
| A/B test a candidate change against your baseline on real cases | [Experiments (beta)](https://docs.neatlogs.com/docs/experiments) |
| Freeze real traces, spans, or sessions as test cases | [Build a dataset](https://docs.neatlogs.com/docs/experiments/datasets) |
| Version prompts, promote labels, and fetch in code | [Manage prompts](https://docs.neatlogs.com/docs/experiments/prompts) |
| Compare models or prompt wording side by side | [Try a change in the playground](https://docs.neatlogs.com/docs/experiments/playground) |

### Work from your coding agent

| To | Read |
| - | - |
| Query traces and incidents from Cursor, Claude Code, or Codex | [MCP server](https://docs.neatlogs.com/integrations/mcp) |
| Script diagnostics, datasets, prompts, and experiments in CLI or CI | [neatlogs CLI](https://docs.neatlogs.com/cli) |
| Read incident ownership and MCP tool boundaries | [Incidents for coding agents](https://docs.neatlogs.com/docs/incidents/agent-reference) |
| Run CLI A/B experiments autonomously | [Experiments agent reference](https://docs.neatlogs.com/docs/experiments/agent-reference) |

### Configure context and workspace

Ground every workflow in your codebase and permissions using [Context configuration](https://docs.neatlogs.com/docs/workspace/context-configuration), [Projects and workflows](https://docs.neatlogs.com/docs/workspace/projects-and-workflows), [Members and permissions](https://docs.neatlogs.com/docs/workspace/members-and-permissions), [Integrations](https://docs.neatlogs.com/docs/workspace/integrations), [Tools & MCP](https://docs.neatlogs.com/docs/workspace/tools-and-mcps), [Model providers and keys](https://docs.neatlogs.com/docs/workspace/model-providers), and [Data controls and deployment](https://docs.neatlogs.com/docs/workspace/data-and-security).

---

## Set up with the SDK

https://docs.neatlogs.com/docs/get-started/setup

Instrument your application by hand with a Neatlogs SDK, then verify that one real run is ready to investigate.

At the end of this guide, you will have instrumented your application by hand and brought one real run into Neatlogs with enough detail to inspect its model calls, tools, retrieval, and final output.

> **Note:** Prefer not to edit the code yourself? Paste our prompt into your own coding agent with [Instrument with coding agents](https://docs.neatlogs.com/docs/get-started/coding-agents), or run [the wizard](https://docs.neatlogs.com/docs/get-started/wizard). Already have traces in Langfuse, LangSmith, Braintrust, Raindrop, Laminar, Phoenix, or Arize AX? [Import them](https://docs.neatlogs.com/docs/get-started/import) first and add native instrumentation later.

### Choose a setup path

- [Instrument with coding agents](https://docs.neatlogs.com/docs/get-started/coding-agents): Paste one prompt into Claude Code, Codex, Cursor, or another agent in your repository.
- [Instrument with the Wizard](https://docs.neatlogs.com/docs/get-started/wizard): Run one command that detects your stack and instruments it.
- [Import existing traces](https://docs.neatlogs.com/docs/get-started/import): Best when production history already lives in another observability platform.

| Choose | When it is the better first move | What you get |
| - | - | - |
| **Coding agent or wizard** | You want instrumentation without writing it yourself | New runs sent as your application executes |
| **SDK by hand** (this page) | You want to control every line of instrumentation | New runs sent as your application executes |
| **Import** | You have a failure to investigate now | Existing traces copied into a Neatlogs project |
| **Both** | You want history and continuous coverage | Imported and native traces, identified by source |

Importing does not require you to replace your current platform. Instrumentation can also coexist with another exporter when your tracing setup supports it.

### Before you begin

You need:

- a Neatlogs workspace and project;
- the project's API key from **Settings → Project → API keys** (anyone with access to the project can copy it);
- one application run you can recognize after it arrives.

Use a non-production test run first if your traces contain customer data. Review [data controls](https://docs.neatlogs.com/docs/workspace/data-and-security) before sending sensitive fields.

### Instrument your application

Initialize Neatlogs once, then wrap the client you already use:

```python
import os
import neatlogs
from openai import OpenAI

neatlogs.init(
    api_key=os.environ["NEATLOGS_API_KEY"],   # from Settings → Project → API keys
    workflow_name="my-agent",                  # names the task this process runs
)

client = neatlogs.wrap(OpenAI())
```

Calls through `client` are now captured and sent to your project.

> **Note:** **Using an EU project?** Set `endpoint="https://eu.ingest.neatlogs.com"` in `neatlogs.init()`. TypeScript and Go use the same URL in their `endpoint` / `Endpoint` init option. Pass the base URL without `/v1/traces`, and use the key from the EU dashboard at `https://eu.app.neatlogs.com`.

> **Note:** Don't use OpenAI? Follow the integration page for your library. Some use `neatlogs.wrap(...)`; LangChain/LangGraph use a callback handler; OpenAI Agents uses a processor; Strands uses hooks. TypeScript likewise uses explicit helpers such as `wrapOpenAI(...)` rather than instrumentation keys. See [Integrations](https://docs.neatlogs.com/integrations).

For installation, Doctor checks, and grouping several calls under one trace, follow the [Python SDK](https://docs.neatlogs.com/sdk/python#your-first-trace), [TypeScript SDK](https://docs.neatlogs.com/sdk/typescript), or [Go SDK](https://docs.neatlogs.com/sdk/go) guide.

### Bring in your first run

1. **Select the destination project.** Check the workspace and project switchers before copying a key. A project is the boundary for telemetry, access, and project-level configuration.
2. **Check the installed SDK.** Run [SDK Doctor](https://docs.neatlogs.com/sdk/doctor) locally before you rely on the instrumentation. It needs no project key and sends nothing.
3. **Produce one recognizable run.** Use a distinctive test input, such as `neatlogs setup check`, so you can find it without guessing which request arrived. Short-lived scripts must flush or shut down the SDK before they exit.
4. **Open Traces and find the run.** Select the same project, widen the time range if necessary, and search for the workflow name or distinctive input.
5. **Inspect the execution.** Confirm that the root run, important child steps, inputs, outputs, status, and timing agree with what your application did.

### What a healthy first trace looks like

A useful trace is not merely present. It should let another person reconstruct the execution:

- one coherent root represents the request or agent run;
- child spans represent meaningful model, tool, retrieval, or agent steps;
- span names describe operations rather than generic functions such as `run`;
- the final output is attached to the root or clearly identifiable final step;
- errors appear on the step that failed;
- model, token, cost, and duration fields appear when the source supplies them;
- workflow, environment, session, and end-user identifiers are stable where applicable.

![The trace list, a Workflow filter, and a run opened as a transcript with its trace index](https://docs.neatlogs.com/media/traces-view.gif)

*A trace should expose the execution shape and let you open the step that produced the outcome.*

> **Warning:** Do not mark setup complete if you can see only a final string but not the model or tool steps needed to explain it. Improve the instrumentation or source mapping first.

### What Neatlogs does with incoming telemetry

Neatlogs normalizes source data into traces and spans while retaining its project, workflow, and source identity. The result becomes available to search, detections, analytics, comments, Evals, and investigations. Collection is observational: it does not change the prompt, tools, or decisions in your agent.

### Troubleshoot the first run

| Symptom | Check first |
| - | - |
| Nothing arrives | [SDK Doctor](https://docs.neatlogs.com/sdk/doctor), project key, region endpoint, active project, time range, and exporter flush |
| Several roots appear for one request | Trace context propagation across processes and workers |
| LLM or tool steps are missing | Whether the framework integration covers that library and code path |
| Run appears in the wrong project | The key used by the application, or the project selected when an import started |
| Process exits before sending | Flush or shutdown behavior for short-lived scripts |
| Sensitive content is visible | SDK redaction and **Settings → Project → PII redaction** before more traffic is sent |

Continue with [Traces are not arriving](https://docs.neatlogs.com/docs/help/missing-traces) for a systematic diagnosis.

### Frequently asked questions

#### Should I import or instrument directly?

Import when historical evidence is the priority. Instrument when ongoing coverage and the richest execution structure are the priority. Using both is normal.

#### Will the same run be duplicated if I use both?

Imported and native telemetry remain identifiable by source, but two independent pipelines can still send the same execution. Avoid overlapping import windows or exporter paths when duplication matters.

#### Can I call `init()` more than once?

Calling `init()` again with the same configuration is idempotent. Calling it with conflicting configuration raises a configuration error until the SDK is shut down, so don't use a second `init()` to switch projects inside one process.

#### Does setup change how my agent runs?

Neatlogs observes exported telemetry. Instrumentation adds recording overhead, but detections and investigations do not alter the agent’s decisions.

#### What data can a trace contain?

Whatever your integration exports: prompts, outputs, tool arguments and results, retrieval content, timing, tokens, metadata, and identifiers. You control what is emitted and should configure privacy controls accordingly.

### Next step

[Use that run to investigate a real failure →](https://docs.neatlogs.com/docs/get-started/start-with-a-failure)

---

## Start with a failure

https://docs.neatlogs.com/docs/get-started/start-with-a-failure

Turn one wrong production outcome into an evidence-backed investigation report.

The fastest way to understand Neatlogs is to use a real failure. You will anchor the report to the exact run, explain the expected behavior, investigate the evidence, and decide whether the result is strong enough to hand off.

**Time:** about 10 minutes once the affected run is available.

### Before you start

You need a project with traces and one outcome that a customer, reviewer, or teammate considers wrong. Native and imported traces both work; the investigation can only use fields that the source captured.

Write down these three facts before opening Neatlogs:

| Fact | Example |
| - | - |
| What happened | The assistant quoted a policy that expired last month. |
| What should have happened | It should use the policy effective on the request date. |
| Why it matters | The customer was offered an invalid refund option. |

That distinction matters. “The retrieval code is broken” is a theory; “the answer used an expired policy” is an observable failure.

### Investigate the run

1. **Find the affected run.** Open **Traces**, select the project and time range, then search by workflow, end user, session, error, or distinctive output. Open the trace and confirm its first input and final output match the report.
2. **Locate the failing evidence.** Follow the execution from the final output backward. Inspect the model response, tool result, or retrieved document that first made the outcome inevitable. Do not assume the last span is the cause.
3. **Flag the problem.** Attach the report to the smallest useful evidence: open **Comments** on the trace for an end-to-end failure, or use the span's **Comment** action for one model or tool decision. State the observed result, expected result, and impact.
4. **Start the investigation.** If the run already belongs to an incident, open it from **Incidents**, review its linked evidence, and select **Investigate** (**Investigate again** if it was investigated before). Otherwise select **Ask neat AI** on the trace and ask it to investigate this run. The investigation runs in the background and produces a report with a root cause, evidence, a recommended action with verification steps, and a confidence score.
5. **Answer only questions that require human context.** If neat AI pauses with a question about a policy, customer constraint, or missing permission, choose or type the smallest factual answer, or skip a question you can't answer. A clarification is safer than an invented assumption.
6. **Review the result.** Open every important citation. Confirm that the root cause explains the symptom, the action addresses that cause, and the verification plan would fail if the problem still existed.

[Video: investigate.mp4](https://docs.neatlogs.com/investigate.mp4)

*An investigation should make its evidence and intermediate work inspectable, not return an unsupported answer.*

### Use a precise investigation request

The incident or trace you start from provides context, but a precise request keeps the analysis focused.

```text title="Good investigation request"
Investigate why this run answered from an expired policy.

Expected: select the policy version effective on the request date.
Impact: the customer received an invalid refund option.
Compare with successful refund runs from the same workflow in the last 7 days.
```

Avoid requests such as `Why is this bad?` or `Fix the RAG`. The first omits the standard; the second assumes a cause and a solution before the evidence has been read.

### Decide whether the report is ready

Use this review gate before creating a ticket or coding-agent handoff:

- **Root cause:** names the earliest supported failure, not just the visible symptom.
- **Evidence:** links to spans, traces, or connected sources that directly support the conclusion.
- **Uncertainty:** distinguishes observed facts from plausible inference.
- **Scope:** explains whether the behavior is isolated or appears in related runs.
- **Action:** is narrow enough for an implementer to act on without replaying the investigation.
- **Verification:** names concrete cases and judgments that could disprove the fix.

> **Warning:** Do not hand off a change when the conclusion depends on one ambiguous output, a missing policy, or an uncited assumption. Add a successful comparison run or authoritative business context, then investigate again (**Investigate again** on the incident).

### If you cannot find the run

Use [Search across production](https://docs.neatlogs.com/docs/investigate/search-production) when the report describes a behavior but does not include a trace ID. Search by customer, workflow, tool, time range, or plain-English behavior, then inspect candidate runs before starting the investigation.

### Frequently asked questions

#### Do I need a detection or Eval first?

No. Start from a trace. Create a detection when the failure can be recognized as a repeatable condition; create an Eval when it requires a repeatable quality judgment.

#### Can I investigate an imported trace?

Yes. Results depend on the structure and fields included by the source platform.

#### What if several causes remain possible?

Keep them as hypotheses. Ask which evidence would distinguish them and gather that evidence before choosing an action.

#### Does Neatlogs change my code?

No. Investigation produces a reviewable report. A person separately chooses whether to dispatch work, approve code, and deploy it.

### Next step

[Review the evidence and hand off the work →](https://docs.neatlogs.com/docs/incidents/hand-off-a-fix)

---

## Instrument with the Wizard

https://docs.neatlogs.com/docs/get-started/wizard

Add Neatlogs to your project in minutes with one command.

The fastest way to add Neatlogs to an existing project is the wizard. Run one command, give it your API key, and it instruments your code for you.

Would you rather use the coding agent you already work with? [Instrument with coding agents](https://docs.neatlogs.com/docs/get-started/coding-agents) gives you a prompt to paste into it instead.

```bash
npx @neatlogs/wizard@latest
```

Run it from your project root.

For an EU project, use its EU project key and select the EU region:

```bash
npx @neatlogs/wizard@latest --region eu
```

> **Note:** Get your project API key from **Settings → Project → API keys** in the dashboard for your project: [US](https://app.neatlogs.com) or [EU](https://eu.app.neatlogs.com). The wizard prompts for it interactively.

---

#### What it does

The wizard reads your project to detect its language, LLM providers, agent
frameworks, and vector databases, then installs and instruments the matching
Neatlogs SDK. Doctor checks are delegated to that installed same-language SDK;
the wizard does not recreate Doctor capture, transport, or readback. If the
installed SDK does not expose the supported Doctor v2 contract, the wizard
fails closed with an upgrade instruction instead of substituting another
runtime.

When it finishes, run the real instrumented path and verify the resulting trace in the dashboard. A successful install or source edit alone is not proof that telemetry was persisted. The wizard also leaves behind a project-specific [skill](https://docs.neatlogs.com/integrations/skills) so your coding agent can keep instrumenting new code as your project grows, and offers to connect the [MCP server](https://docs.neatlogs.com/integrations/mcp) so your agent can query your traces. Both are optional.

#### Verify in three separate steps

From the project root, local Doctor runs before instrumentation changes and is
network-free:

```bash
npx @neatlogs/wizard@latest doctor --local --json
```

After instrumentation and approved project checks, configure
`NEATLOGS_API_KEY` through your shell or secret manager, then run the hosted
probe separately:

```bash
npx @neatlogs/wizard@latest doctor --probe --json
```

Finally, exercise a representative user workflow and inspect that exact
finalized trace. These results are not interchangeable: local success proves a
controlled SDK envelope, probe success proves the controlled four-span trace
survived the normal hosted write/read path, and real-workflow verification
proves the application entry point and lifecycle are instrumented correctly.
Neither exporter flush nor an HTTP 2xx response alone is an end-to-end pass.

The wizard forwards cancellation or interruption to the installed SDK Doctor,
waits for it to stop, and reports an incomplete result rather than success. A
retry is safe: it makes no instrumentation edits and creates fresh controlled
trace IDs, so each probe validates only its own trace. See [SDK Doctor](https://docs.neatlogs.com/sdk/doctor)
for the SDK capability checks, pass criteria, and troubleshooting.

---

#### Requirements

- Node.js ≥ 20 (the wizard runs via `npx`, whether your project is Python,
  TypeScript, or Go)
- The latest published stable `@neatlogs/wizard` release. The explicit
  `@latest` commands above resolve that release instead of pinning one patch.
- A Neatlogs account and API key

---

#### Supported stacks

The wizard detects Python, TypeScript, and Go projects. The available integration
mechanism depends on the language and library:

| | Supported |
| - | - |
| **LLM providers** | OpenAI, Anthropic, Google GenAI, AWS Bedrock, Cohere, Groq, Mistral, Together, Ollama, Replicate, OpenRouter, Portkey, LiteLLM, Azure AI Inference, Vertex AI (Python); OpenAI, Anthropic, Google GenAI, AWS Bedrock, OpenRouter, plus Vertex AI through LangChain (TypeScript); Google GenAI for Go |
| **Agent frameworks** | LangChain, LangGraph, CrewAI, LlamaIndex, OpenAI Agents, Pydantic AI, DSPy, Agno, Google ADK, Strands, AutoGen, Haystack, Smolagents, Hermes (Python); LangChain, LangGraph, Mastra, Vercel AI SDK, OpenAI Agents, Pi Agent (TypeScript); Google ADK through the explicit private-provider integration in Go |
| **Vector databases** | Chroma, Pinecone, Qdrant, Weaviate, Milvus, Elasticsearch (Python) |

If your project mixes frameworks (say, the Vercel AI SDK plus LangChain in one app), the wizard instruments each one the right way.

> **Using Azure OpenAI?** The SDK fully supports it via `neatlogs.wrap(AzureOpenAI(...))` / `wrapAzureOpenAI(...)`. The wizard doesn't auto-detect it yet, so wire it up with the one-line wrap from the [Azure OpenAI integration](https://docs.neatlogs.com/integrations/azure-openai).

---

#### Prefer to do it by hand?

The wizard is the recommended path, but everything it does you can do yourself.
Follow the [Python SDK](https://docs.neatlogs.com/sdk/python), [TypeScript SDK](https://docs.neatlogs.com/sdk/typescript), or
[Go SDK](https://docs.neatlogs.com/sdk/go) guide for manual setup.

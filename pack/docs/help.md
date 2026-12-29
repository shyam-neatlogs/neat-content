## Troubleshoot connections and permissions

https://docs.neatlogs.com/docs/help/connections

Resolve OAuth failures, wrong accounts, revoked access, missing resources, and confused connection types.

Start by identifying which connection owns the workflow.

| Settings area | Purpose |
| - | - |
| **Settings → Organization → Integrations** | Slack and Discord (shared by the organization), Linear, Jira, Asana, Basecamp, Notion, and the GitHub App |
| **Settings → Project → Trace imports** | Source connections for importing traces from other observability platforms |
| **Settings → Account → Tools & MCP** | Your own connected apps, personal GitHub access, and custom MCP servers used by AI workflows |
| **Settings → Account → Coding agents** | Your own Claude Code, Codex, and Cursor credentials |
| **Settings → Project → AI providers** and **Settings → Organization → AI providers** | Model keys for supported Neatlogs AI features, for one project or shared by the organization |

Slack and Discord are shared organization connections. Credentials for the other organization integrations belong to the person who connected them.

A personal GitHub tool connection does not enable repository dispatch; that uses the organization's GitHub App. A Slack integration does not automatically let an investigation read channel history.

### OAuth does not complete

Preserve the error shown on the settings page (it has a **Dismiss** button), then check:

- browser pop-up and cookie restrictions (Tools & MCP apps open in a new tab; if it is blocked, allow pop-ups for Neatlogs and select **Connect** again);
- external account currently signed in;
- correct Neatlogs region (`app.neatlogs.com` or `eu.app.neatlogs.com`);
- external administrator approval;
- app installation in the intended organization or workspace;
- requested scopes;
- whether the authorization session expired, in which case start again from the settings page.

Do not keep retrying with different accounts without recording which one was active.

### The wrong account is connected

1. open the connection from the settings area that owns it and select **Disconnect**;
2. sign out or switch accounts at the external provider;
3. connect again;
4. confirm the account shown (for example **Connected as** on an organization integration);
5. test one safe resource.

Personal tool connections and organization integrations can legitimately use different accounts. Verify the connection type before removing either.

### Access was revoked or expired

Jira, Asana, and Basecamp tokens refresh in the background. For other connections, reconnect when access expires or is revoked:

- organization integrations: **Disconnect**, then connect again;
- Tools & MCP apps: **Reauthorize**, or **Check connection** to confirm the current state;
- personal GitHub: **Reconnect GitHub** or **Replace token**;
- GitHub App: **Reconnect GitHub App**.

If the external app was removed from a workspace, organization, or repository, reinstall or reauthorize it there as well.

Rotating an API key and renewing OAuth are different operations.

For trace import connections, an organization owner or administrator can select **Re-verify** in Settings → Integrations. Neatlogs tests the saved connection again and reports how many source projects are visible. Re-verification does not start a new import job or change an existing mapping.

### A repository, channel, or project is missing

Check both permission layers:

#### External provider

- Can the connected account see the resource?
- Does the app installation include it?
- Is the Slack app a member of the channel?
- Does the key belong to the correct project or region?

#### Neatlogs

- Is the user in the correct organization and project?
- Can their role configure the connection? Any organization member can connect Slack, Linear, Jira, Notion, Asana, or Basecamp. Discord, the GitHub App, and trace-import sources need an organization owner or admin.
- Is the tool granted to the evaluator?
- For incident evidence from Slack or Discord, has a project admin selected **Authorize thread** under **Issue evidence access**?
- Is the destination supported by that workflow?

### A custom MCP connection fails

Custom MCP servers are added under **Settings → Account → Tools & MCP**, on the **Custom MCP** tab. Only you can use a server you add, and header values are write-only.

Check:

- the **Server URL** uses HTTPS and points at a Streamable HTTP MCP endpoint;
- the host is publicly reachable from Neatlogs;
- the URL does not redirect (redirects are rejected);
- the **Authentication headers** are correct (an `Auth rejected` result means the server returned 401 or 403);
- the server answers the MCP initialize request within a few seconds;
- the result of **Test saved connection** (a test also runs when you select **Save server**).

Turn on **Available for evaluator grants** only for servers an evaluator needs, then grant the tool in that evaluator.

### Diagnose by symptom

| Symptom | Likely boundary |
| - | - |
| OAuth callback fails | Browser, provider app, account, or an expired authorization session |
| Connection succeeds but resource list is empty | External account scope or installation |
| Connect fails for Discord or the GitHub App | Requires an organization owner or admin |
| Admin can configure but reviewer cannot use | Project role or evaluator tool grant |
| Alert delivery works but AI cannot read Slack | Separate evidence authorization or Tools & MCP access |
| Personal GitHub search works but dispatch is unavailable | Organization GitHub App |
| Provider test works but model is missing | Workflow-specific model support |

### Frequently asked questions

#### Does connecting an app make it available to every AI evaluator?

No. An evaluator can use a tool only when it is granted to that evaluator. Your own Tools & MCP connections are used by the AI assistants you run, with your permissions.

#### Does a personal GitHub tool enable fix dispatch?

No. Conversational tools and organization integrations serve different workflows.

#### Why can an administrator connect an app but I cannot use it?

Project role, external account access, evaluator grant, or repository and channel scope may still exclude it. Personal connections also belong only to the person who made them.

#### What should I send support?

Connection type, provider, organization and project, region, external account identifier without secrets, timestamp, the exact error, and the missing resource name.

### Next step

[Review members and permissions →](https://docs.neatlogs.com/docs/workspace/members-and-permissions)

---

## Troubleshoot imports

https://docs.neatlogs.com/docs/help/imports

Diagnose source access, project discovery, job progress, missing results, and apparent duplicates.

An import crosses three boundaries:

```text
Source account and region
    ↓
Selected source project and time window
    ↓
Target Neatlogs project and import job
```

Identify which boundary failed before reconnecting or starting another job.

Imports live under **Settings → Project → Trace imports**. The target is always the project selected in the workspace switcher, so confirm it first. See [Import traces](https://docs.neatlogs.com/docs/get-started/import) for setup.

### Check who can act

| Action | Who can do it |
| - | - |
| Connect, re-verify, or disconnect a source | Organization owners and admins. Source connections are shared across the organization. |
| Start, pause, resume, or cancel an import job | Project admins of the target project (organization owners and admins are always project admins) |
| View import jobs | Anyone with access to the project |

The controls stay visible to everyone, but the request fails for other roles. If an action is rejected with an admin-access error, ask an organization owner or admin, or a project admin, to run it.

### Confirm the source credential

Provider requirements differ:

| Source | Check |
| - | - |
| **Langfuse** | **Public Key** and **Secret Key** from the same project, plus the matching **Region** (or **Self-hosted** with its URL) |
| **LangSmith** | **API Key** and the **Region** that issued it |
| **Braintrust** | **API Key** and the **Region** that issued it |
| **Raindrop** | A **Read API Key** (the ingest write key does not work) and the **Project slug** (`default` for Production) |
| **Laminar** | **Project API Key** and a reachable **Base URL** for self-hosted sources |
| **Phoenix** | **Base URL** of the correct Cloud space (or public self-hosted instance) and an **API Key** for it |
| **Arize AX** | **API Key**, the **Space ID** of the space that holds the project, and the **Region** your organization is hosted in |

Stored credentials cannot be edited. After a key is rotated, revoked, or moved to another account, **Disconnect** the source and connect it again with the new key. **Re-verify** re-checks the key that is already saved.

Do not send raw credentials to support.

### The connection succeeds but projects are missing

A valid key may still be unable to list the expected project.

Check:

1. the external account currently connected;
2. organization and project membership at the source;
3. key scope (a project-scoped Langfuse key shows only its own project);
4. selected region or base URL;
5. for Raindrop, the **Project slug**: Raindrop cannot list projects, so the import offers the one slug you entered.

### The job failed or appears stalled

Open the source under **Trace imports** and preserve the job's status, the message in its **Recent issue** box, and the timestamp.

Check:

- source service availability;
- credential expiration or revocation;
- region and base URL;
- whether a self-hosted endpoint is reachable over HTTPS from the public internet;
- selected time window;
- source rate limits;
- whether the source can report a total.

A running job without a known total shows indeterminate progress. Lack of a percentage alone does not prove that it stalled. Compare the **Traces found**, **Ready in neatlogs**, **Still processing**, and **Failed** counts over a few minutes.

### Pause, resume, cancel, or restart

| Action | Use it when |
| - | - |
| **Pause** | You need to stop work without discarding saved progress |
| **Resume** (paused job) or **Retry import** (failed job) | The blocker is resolved and the job can continue from its saved progress |
| **Cancel** (one-time import) or **Stop syncing** (recurring sync) | The source, target, or window is wrong |
| **Run another import** | You intentionally need another source project or window |

Already-imported traces are skipped automatically, so an overlapping window does not create duplicates. Still avoid repeatedly starting new imports while an existing job is processing the same source and window.

### The job succeeded but traces are missing

Confirm:

- target Neatlogs project (the project that was selected when the job started);
- source project;
- imported time window;
- dashboard time range;
- **Workflow** and **Tags** filters;
- whether the source contained traces in that period.

Imported traces carry a source badge (the source's icon and name) in the **Tags** column. There is no separate source filter in the trace list.

Imported timestamps reflect the original evidence, not the import completion time. Widen the dashboard time range to cover the imported window.

### Investigate apparent duplicates

Similar traces are not always duplicates. They may be:

- separate runs with similar inputs;
- imports of the same traffic from different source projects;
- native and imported copies of the same application traffic;
- retried source executions.

Compare source badge, source project, trace ID, timestamps, and execution content before deleting or reimporting anything.

Import processing builds each imported trace ID from the source, the target project, the source project, and the source trace ID, and it skips traces that are unchanged since the last run. Re-importing the same window therefore updates changed traces instead of duplicating them. It cannot deduplicate native and imported copies of the same execution.

### Frequently asked questions

#### Can I import and instrument at the same time?

Yes. Source badges distinguish imported and native traces. Watch for overlapping coverage of the same executions.

#### Can Neatlogs reach a private source endpoint?

No. Self-hosted base URLs must use HTTPS and resolve to a public address. Private, localhost, and reserved addresses are rejected, including after a redirect.

#### Will resume start over?

No. A paused or failed job continues from saved progress.

#### What should I send support?

Source, target project, source project, time window, job status, the **Recent issue** message, and timestamp. Do not send credentials.

### Next step

[Inspect imported evidence →](https://docs.neatlogs.com/docs/investigate/find-and-read-a-run)

---

## Traces are not arriving

https://docs.neatlogs.com/docs/help/missing-traces

Follow the trace path from project key and initialization through export, ingestion, and dashboard scope.

When no trace appears, locate the first broken step:

```text
Application creates spans
    ↓
Neatlogs initializes with a project key
    ↓
Exporter sends a completed batch
    ↓
Network and regional endpoint accept it
    ↓
Project receives and processes it
    ↓
Dashboard scope includes it
```

Use one distinctive test run and record its timestamp before changing configuration.

### 1. Run SDK Doctor

[SDK Doctor](https://docs.neatlogs.com/sdk/doctor) separates SDK problems from application problems. Run it from the application root before editing instrumentation:

1. **Local mode** (`doctor --local`) needs no key and no network. It proves the installed SDK can capture, mask, and flush a controlled trace.
2. **Probe mode** (`doctor --probe`) uses `NEATLOGS_API_KEY` from the environment. It sends one controlled trace through the normal write path and reads that exact trace back.

```bash
python -m neatlogs doctor --local --json
python -m neatlogs doctor --probe --json
```

See [SDK Doctor](https://docs.neatlogs.com/sdk/doctor#local-mode) for the TypeScript and Go commands.

If the probe passes but your application's traces are missing, the problem is in your application's initialization, code path, or shutdown, not the key or endpoint. If it fails, read `first_failure` and the [reason-code guide](https://docs.neatlogs.com/sdk/doctor#reason-code-guide). Doctor does not check your own instrumentation or import order.

### 2. Confirm the destination project and region

The ingestion key determines the project. The dashboard project currently open does not change where telemetry was sent.

Check:

- organization and project selected in the workspace switcher;
- key used by the running deployment;
- region: a project created at `https://eu.app.neatlogs.com` needs the EU ingest endpoint;
- the **Workflow**, **Tags**, and **Metadata** filters in the trace list;
- the time range (the trace list defaults to **Last 14 days**, in your browser's timezone).

Clear filters and include enough time for delayed export or a long-running execution. The **Status** filter shows whether a trace is **Processing**, **Ready**, or **Processing failed**.

For a brand-new project, **home** shows **Send your first trace** and picks up the first trace automatically when it arrives.

### 3. Confirm the key and endpoint are available

For SDK setup, verify that the expected environment variable or explicit key is present in the actual runtime, not only in a local shell.

```bash
export NEATLOGS_API_KEY="your-project-api-key"
# EU projects only:
export NEATLOGS_ENDPOINT="https://eu.ingest.neatlogs.com"
```

```python
import neatlogs
neatlogs.init(debug=True)
```

With debug logging enabled, a missing key reports that HTTP export is disabled while the application continues running. Without debug logging, that message is not shown.

Server-side SDKs need the project API key or a project ingest credential. A browser write key (`nlw_`) only works with the [Browser SDK](https://docs.neatlogs.com/sdk/browser) and `POST /v1/trace`; SDK export rejects it with `401`.

Never print the complete key. If it may have been exposed, see [Understand project keys](https://docs.neatlogs.com/docs/workspace/projects-and-workflows#understand-project-keys).

### 4. Check initialization order

In Python, call `neatlogs.init()` before importing libraries listed in `instrumentations=[...]`. Python `wrap()` and the TypeScript SDK have no import-order rule. No SDK warns when the order is wrong.

For explicit wrappers:

- confirm the application uses the wrapped client;
- confirm the executed code path reaches the instrumented operation;
- avoid creating an unwrapped second client later.

Create one explicit test span when you need to distinguish export failure from unsupported automatic instrumentation.

### 5. Let the run complete

Exporters buffer spans. A short-lived script can exit before the final batch is sent.

Confirm:

- the root operation finishes;
- spans close cleanly;
- the SDK flush or shutdown path runs;
- serverless and worker runtimes allow export time;
- errors do not terminate the process before cleanup.

Python and TypeScript register exit handlers by default. Go does not: call the `shutdown` function returned by `Init` (or `neatlogs.Flush`) before the process exits. See [Flush and shutdown](https://docs.neatlogs.com/sdk/lifecycle).

Several partial roots can indicate that no explicit workflow root surrounds the complete request or that context propagation was lost.

### 6. Check the endpoint and network

Inspect debug or exporter logs for:

- authorization errors, including a key from the other region;
- DNS or TLS failures;
- proxy and egress restrictions;
- connection timeouts;
- retries;
- an incorrect custom endpoint (use the base URL, such as `https://eu.ingest.neatlogs.com`, without a path);
- OTLP protocol or port mismatch for raw OpenTelemetry exporters.

Test from the same runtime or network as the application. A request working on a laptop does not prove production egress works.

### 7. Check what the SDK drops on purpose

Spans can be dropped before export by configuration:

- `NEATLOGS_DISABLE_EXPORT` (or `disable_export`) turns export off;
- a `sample_rate` below `1.0` exports only some traces;
- a `mask` callback that raises or times out drops the affected item rather than exporting it unmasked (in TypeScript and Go, returning null or nil also drops it).

### 8. Check instrumentation coverage

If explicit spans arrive but model or tool spans do not:

- confirm the installed integration supports the library and version;
- in Python, initialize before importing auto-instrumented libraries;
- check whether the failing path uses a different client;
- verify framework-specific instrumentation settings;
- check whether a `mask` callback dropped the span, or server-side redaction removed content.

Use the relevant [SDK Reference](https://docs.neatlogs.com/sdk) or [Integration](https://docs.neatlogs.com/integrations) page for canonical setup.

### Diagnose by symptom

| Symptom | Likely area |
| - | - |
| Doctor local fails | Installed SDK version or environment |
| Doctor probe fails with an authentication error | Project key, region, or endpoint |
| Doctor probe passes, application traces missing | Initialization, code path, or shutdown |
| Nothing arrives and no exporter logs appear | Initialization, code path, or disabled export |
| `401` from ingest | Wrong key, key from the other region, or a browser write key in a server SDK |
| Explicit span arrives but automatic spans do not | Integration coverage or Python import order |
| Last trace from a script is missing | Flush or shutdown |
| One request appears as several traces | Context propagation or missing root |
| Trace exists but model/tool content is absent | Instrumentation coverage, masking, or redaction |
| Trace shows **Processing failed** | Ingest processing; contact support with the trace ID |
| Trace is in another project | Wrong deployment key or write-key `project` name |

### Frequently asked questions

#### Why is there no application error when the key is missing?

The SDK lets the application continue with export disabled. Enable debug logging during setup, or run Doctor probe mode.

#### Why do scripts lose their last trace?

The process may exit before a buffered batch is exported. Flush or shut down cleanly.

#### Why do I see several partial traces?

Create one explicit workflow root and propagate its context across services and workers.

#### What should I send support?

Project ID, test timestamp and timezone, region, SDK and version, workflow, runtime, debug output, endpoint type, the Doctor JSON result, and whether an explicit test span appeared. Never send the full key.

### Next step

[Find and read the first run →](https://docs.neatlogs.com/docs/investigate/find-and-read-a-run)

---

## Get support

https://docs.neatlogs.com/docs/help/support

Send a reproducible, safe support request with the identifiers needed to investigate quickly.

The fastest support request identifies the affected object, exact time, visible symptom, and last known working comparison without exposing secrets.

### Choose the support channel

Email <neatlogs-support@neatlogs.com>, or use the channel named in your onboarding material or commercial agreement. The same address appears in Neatlogs emails, so you can also reply to one of them. The dashboard does not have a separate support form.

For suspected security vulnerabilities or data exposure, use the private security path in your agreement if you have one. Otherwise, email support, mark the message as security sensitive, and describe the issue without including the exposed data. Do not post sensitive reports in a public issue or shared channel.

### Include the right identifiers

Start with:

- organization name and region (US or EU);
- project name and project ID;
- affected trace, session, Eval, detection, alert, or incident ID, or the integration or import source;
- exact timestamp and timezone;
- workflow and environment;
- integration, SDK, runtime, and version;
- exact error message and HTTP status;
- last successful comparable action;
- concise reproduction steps.

Use screenshots only when they capture state that IDs, timestamps, and logs do not.

### Describe the problem in a reproducible form

```text title="Support request"
Impact: Production traces stopped arriving for checkout-agent.
Project: Checkout production (US region), project ID included.
Started: 2026-08-21 14:10 IST.
Last success: 2026-08-21 14:07 IST.
Runtime: Node.js version and Neatlogs SDK version included.
Observed: Exporter returns HTTP 401.
Reproduction: Run one checkout test with the production deployment key.
Checked: Project, time range, initialization, and key presence.
Doctor: local mode passes; probe mode fails with AUTH_FAILED.
```

Separate observed facts from suspected cause.

### Remove secrets and unnecessary personal data

Never send:

- API or provider keys;
- OAuth tokens;
- passwords;
- authorization headers;
- private keys;
- complete sensitive trace payloads;
- customer data unrelated to the problem.

Start with object IDs. Authorized support staff can use controlled systems to locate evidence when permitted.

If support requests an export, confirm the approved secure transfer path first.

### State impact and urgency

Explain whether the problem:

- blocks all ingestion or one workflow;
- affects one project or several;
- risks data exposure;
- prevents review or investigation;
- causes incorrect automated action;
- is a usability problem with a workaround.

Urgency should reflect impact, not the number of retries already attempted.

### Preserve diagnostic evidence

Before reconnecting, restarting, or rotating:

- save the original error;
- record timestamps and object IDs;
- note the last successful attempt;
- avoid deleting failed jobs or rules;
- avoid repeated writes when duplication or side effects are possible.

Tell support which troubleshooting steps have already been completed.

### Frequently asked questions

#### Should I send a full trace export?

Start with the trace ID. Send an export only through an approved secure channel when requested.

#### Where should I report a suspected vulnerability?

Use the private security reporting path in your agreement. Without one, email <neatlogs-support@neatlogs.com>, mark the message as security sensitive, and leave the sensitive data out.

#### What if I cannot access the project ID?

Provide the organization, project name, region, affected URL, timestamp, and signed-in account identifier.

#### Should I retry before contacting support?

Use the relevant troubleshooting page and preserve the original error. Avoid repeated imports or external writes when duplication is possible.

#### What makes a good last-working comparison?

A run, job, or connection from the same project, workflow, environment, and configuration that succeeded shortly before the failure.

### Next step

[Return to the documentation home →](https://docs.neatlogs.com/docs)

---

## Troubleshooting

https://docs.neatlogs.com/docs/help/troubleshooting

Start from the visible symptom, preserve useful evidence, and follow the shortest diagnostic path.

Start with what you can observe, not the cause you suspect.

Before changing configuration, record:

- organization, project, and region (US or EU);
- exact timestamp and timezone;
- affected object or job ID;
- last successful time;
- workflow, plus environment and release tags;
- integration, SDK, and version;
- exact error message without secrets.

Changing several settings before preserving this context makes intermittent problems harder to diagnose.

### Choose the symptom

| What you observe | Diagnostic guide |
| - | - |
| No run appears after instrumentation | [Traces are not arriving](https://docs.neatlogs.com/docs/help/missing-traces) |
| You need to prove the installed SDK and key work | [SDK Doctor](https://docs.neatlogs.com/sdk/doctor) local and probe modes |
| A trace import failed, stalled, or produced unexpected results | [Troubleshoot imports](https://docs.neatlogs.com/docs/help/imports) |
| OAuth fails, the wrong account is connected, or a resource is missing | [Troubleshoot connections and permissions](https://docs.neatlogs.com/docs/help/connections) |
| An alert did not notify its destination | [Create and troubleshoot an alert](https://docs.neatlogs.com/docs/monitoring/create-an-alert#test-the-complete-path) |
| An Eval was not assigned or remains incomplete | [Add human and AI reviewers](https://docs.neatlogs.com/docs/evals/choose-reviewers#track-completion-without-changing-history) |
| A coding agent or tracker did not receive the fix brief | [Review and hand off a fix](https://docs.neatlogs.com/docs/incidents/hand-off-a-fix#choose-and-confirm-the-destination) |
| Evidence is missing from an investigation | [Investigate a failure](https://docs.neatlogs.com/docs/investigate/investigate-a-failure#handle-uncertainty) |
| An experiment is refused, stalled, or shows **Needs attention** | [Troubleshooting experiments](https://docs.neatlogs.com/docs/experiments/troubleshooting) in Experiments (beta) |

### Diagnose in layers

Use this order:

1. **Scope:** correct organization, project, environment, and time range.
2. **Object state:** enabled rule, running job, open batch, or completed trace.
3. **Credentials:** correct key type, account, region, endpoint, and expiration.
4. **Permissions:** Neatlogs organization and project role plus external provider access. A view-only notice on a settings page means the action needs a higher role.
5. **Delivery path:** application, exporter, network, ingestion, processing, and destination.
6. **Evidence:** logs, history, IDs, and the last successful comparable action.

Stop when you find the first failed layer. Later symptoms often disappear once the earlier boundary is corrected.

### Preserve safety while testing

- Use a non-production trace or test destination where possible.
- Do not paste credentials into logs, comments, screenshots, or support messages.
- Avoid repeatedly starting imports when source load is a concern.
- Record the original error before reconnecting or rotating credentials.
- Do not broaden permissions merely to see whether a workflow starts working.

### When to contact support

Contact support at <neatlogs-support@neatlogs.com> after the relevant guide does not resolve the problem, or immediately for suspected data exposure, security impact, or widespread production outage.

Send the smallest reproducible context rather than complete customer payloads.

[Prepare a support request →](https://docs.neatlogs.com/docs/help/support)

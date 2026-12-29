## Billing and usage

https://docs.neatlogs.com/docs/workspace/billing-and-usage

Check your plan, watch usage against its limits, manage AI credits, and find invoices.

**Settings → Organization → Billing & usage** shows the plan for the selected organization and how much of it you have used. Plan prices, limits, and allowances come from Neatlogs and can change, so read them on this page instead of relying on a copy elsewhere.

### Who can open it

Organization owners and admins can open **Billing & usage**. Other members do not see it in Settings. Some actions, such as changing the plan, can be unavailable even to an admin. When they are, the page says why.

### What each tab shows

| Tab | What it shows |
| - | - |
| **Overview** | Your current plan, its billing state, the next invoice estimate, and the **Manage billing** actions |
| **Usage & limits** | Usage for the billing period against your allowance, a daily chart of **Spans ingested**, **AI evaluator items**, and the **Plan limits** for projects, team members, retention, and more |
| **AI credits** | Hosted AI credit balance, credit packs, **Auto-reload**, and a **Monthly spend cap (USD)** |
| **Plans** | **Compare plans**, with a **Monthly** or **Annual** price switch |
| **Invoices** | Invoice history |

Use **How usage is counted** on the usage tab for the counting rules. Allowances reset each billing period. Spans sent after a hard limit is reached are not ingested.

### Change your plan

The **Plans** tab compares the Free, Starter, Pro, and Enterprise plans. Enterprise shows **Contact sales**. Each plan card shows its own action, such as **Choose** a plan, **Update payment method**, or a trial button when the plan offers a trial.

On a paid plan, **Manage billing** on the **Overview** tab offers **Change plan**, **Manage payment methods**, and **Cancel plan**. If you canceled, it offers **Resume plan** instead. Downgrades and cancellations take effect at the end of the current billing period.

### Buy AI credits

AI credits pay for hosted model use. Open the **AI credits** tab to buy a prepaid credit pack, turn on **Auto-reload**, or set a **Monthly spend cap (USD)**. Purchased credit never expires. On the Free plan, the tab shows **Compare plans** instead, and any one-time promotional credit stays available until it expires.

Credits are separate from your own provider keys. See [Model providers and keys](https://docs.neatlogs.com/docs/workspace/model-providers).

### Frequently asked questions

#### Why do I not see Billing & usage?

Only organization owners and admins can open it. Ask one of them to check the plan or usage for you.

#### Where do I see retention and project limits?

On the **Usage & limits** tab, under **Plan limits**.

#### Which organization does this page show?

The one selected in the workspace switcher. Billing and usage belong to the organization, not to a single project.

### Next step

[Review data and security controls →](https://docs.neatlogs.com/docs/workspace/data-and-security)

---

## Context configuration

https://docs.neatlogs.com/docs/workspace/context-configuration

Configure workflows, tags, environments, repositories, and tools so Incidents, Experiments, and neatlogs AI stay grounded in how your application works.

**Incidents** and **Experiments** are only as accurate as the context attached to your project and traces. When neatlogs knows which workflow produced a trace, which environment it ran in, which GitHub repository owns the code, and which tools you connected, investigations cite the right files and comparisons isolate the exact change you want to test.

**Four context layers grounding every outcome** (scoped by project & role)

- 1 **Telemetry structure.** Owner: Engineering & coding agents (SDKs).
  - workflow_name per agent
  - environment & release tags
  - session_id & end_user_id
- 2 **Project & workflow boundaries.** Owner: Project Admin / Org Admin.
  - One project per app/env
  - API keys
  - Default workflows
- 3 **Code & external tools.** Owner: Org Admin + each teammate.
  - GitHub repos (Shared / Strict)
  - Slack Team channel
  - Linear / Jira & Tools & MCP
- 4 **Prompts & quality baselines.** Owner: Project Member / Admin.
  - Managed prompts
  - Frozen datasets
  - Calibrated detections & Evals

They converge into:

- **Incidents:** Root-cause citations tied to exact workflows and repos.
- **Experiments:** Clean A vs. B isolation across frozen cases and judges.
- **neatlogs AI answers:** Scoped read access across traces, issues, and code.

### The four layers of project context

| Layer | What it configures | Where to set it | Who owns it |
| - | - | - | - |
| **1. Telemetry structure** | `workflow_name`, `environment` / release tags, `session_id`, and `end_user_id` on incoming traces | SDK initialization and span attributes ([Workflow name](https://docs.neatlogs.com/sdk/workflow-name), [Tags](https://docs.neatlogs.com/sdk/tags), [Sessions](https://docs.neatlogs.com/sdk/sessions)) | Engineering / coding agents during instrumentation |
| **2. Project & workflow boundaries** | Separate projects per application or environment, API keys, and active workflows | **Settings → Project** ([Projects and workflows](https://docs.neatlogs.com/docs/workspace/projects-and-workflows)) | Project Admin / Org Admin |
| **3. Code & external tool context** | Mapped GitHub repositories (Shared vs. Strict access policy, optional PR writes), Slack/Linear/Jira connections, and personal Tools & MCP accounts | **Settings → Organization → Integrations** & **Settings → Account → Tools & MCP** ([Integrations](https://docs.neatlogs.com/docs/workspace/integrations), [Tools & MCP](https://docs.neatlogs.com/docs/workspace/tools-and-mcps)) | Org Admin (GitHub App / Slack) + each teammate (Tools & MCP) |
| **4. Prompts & quality baselines** | Managed prompt versions/labels, saved datasets, and calibrated detections/Evals | **improve → prompts**, **improve → datasets**, **detections**, **evals** | Project Member / Project Admin |

> **Note:** **Dedicated Project Context document (workspace rollout):** Workspaces with Project Context enabled also see **Settings → Project → Context**, where project members can maintain a shared project context document and select repository files directly. If that page is not visible in your workspace yet, configure the four context layers above so Incidents and Experiments already have clean workflow, repository, and tool boundaries.

### Set up context so Incidents and Experiments work cleanly

1. **Give every distinct agent its own `workflow_name`.** Never mix a support chatbot and an internal batch worker under one workflow name. Both the **Incidents** board and **Experiments** filter and group by workflow. See [Multiple workflows in one codebase](https://docs.neatlogs.com/sdk/multiple-workflows).
2. **Tag every deployment and variant.** Attach environment (`production`, `staging`) and version/prompt tags (`prompt-v3`, `model-sonnet`) so incidents do not mix staging noise into production, and Evals/Experiments can isolate baseline vs. candidate traffic. See [Tags](https://docs.neatlogs.com/sdk/tags).
3. **Map the right GitHub repositories to the project.** Open **Settings → Organization → Integrations → GitHub**, map only the repositories that belong to the selected project, and choose **Shared** or **Strict** access policy. Turn on **Allow pull request writes** only for repositories where cloud handoffs may open PRs.
4. **Connect personal read-only tools for investigations.** Under **Settings → Account → Tools & MCP**, connect your own GitHub, Linear, Slack, or Notion accounts so neatlogs AI can look up tickets, runbooks, and threads with your permissions.
5. **Configure a Slack Team channel for incident updates.** Under **Settings → Organization → Integrations → Slack**, choose a **Team channel** so incident lifecycle alerts and daily digests reach the owning team.

### Humans vs. coding agents: context responsibilities

| Context item | Coding agent (SDK / CLI / MCP) | Human (Dashboard Settings) |
| - | - | - |
| `workflow_name`, tags, sessions, end-user IDs | Adds and validates instrumentation via [Agent Skills](https://docs.neatlogs.com/integrations/skills) and `neatlogs doctor`. | Approves naming conventions and environment separation. |
| Project selection (`x-project-id` / `--project`) | Discovers projects via `neatlogs projects list` and passes `--project` explicitly on every command. | Creates projects and grants project/service-account roles. |
| GitHub repository mapping & PR write policy | Reads mapped repositories during investigations or local fixes. | Installs the GitHub App, maps repos per project, and toggles PR write permissions. |
| Tools & MCP / Slack / Model provider keys | Uses configured providers and read-only tools during chat or evaluations. | Authorizes OAuth connections and stores organization/project AI provider keys. |

### Related

- [Projects and workflows](https://docs.neatlogs.com/docs/workspace/projects-and-workflows)
- [Integrations](https://docs.neatlogs.com/docs/workspace/integrations)
- [Tools & MCP](https://docs.neatlogs.com/docs/workspace/tools-and-mcps)
- [Members and permissions](https://docs.neatlogs.com/docs/workspace/members-and-permissions)

---

## Data controls and deployment

https://docs.neatlogs.com/docs/workspace/data-and-security

Minimize captured data, configure available privacy controls, and verify deployment-specific security requirements.

Security begins before a trace reaches Neatlogs. Decide what the application may capture, which people and AI workflows may read it, how long it should remain, and where it may be processed.

This page distinguishes product controls from deployment or contractual requirements that must be confirmed for your organization.

### Start with data minimization

Capture only what is required to understand and improve agent behavior.

- Prefer stable internal end-user IDs over email addresses.
- Exclude passwords, access tokens, authorization headers, and secrets.
- Avoid copying complete customer records into span attributes.
- Capture tool inputs and outputs only when they are needed for investigation.
- Review third-party provider data policies before sending trace evidence to AI evaluators.

Redaction is a safety layer, not permission to collect unnecessary data.

### Configure PII controls before production

Neatlogs has two independent redaction controls, plus detections you can use to flag exposure:

| Control | Where it acts | Purpose | If it fails |
| - | - | - | - |
| **SDK masking** (`mask` callback) | In your process, before export | Prevent selected values from leaving the runtime | Fails closed: the affected item is dropped, not exported unmasked |
| **Server-side PII redaction** | During Neatlogs ingestion, before user-visible span storage | Apply the project's redaction policy | On normal asynchronous trace ingestion, fails closed: the event is retried, and the original content is not stored in user-visible spans |
| **A detection for sensitive data** | On stored traces | Flag possible sensitive-data exposure for review | Does not redact content or prevent capture |

Server-side redaction is not a reason to skip SDK masking. If data must not leave your infrastructure, mask it in the SDK first. The fail-closed guarantee covers normal asynchronous trace ingestion; other product endpoints have their own contracts. See [PII redaction](https://docs.neatlogs.com/sdk/pii-redaction) for the canonical behavior and SDK setup.

#### Set the project policy

The project policy lives under **Settings → Project → PII redaction**. Only project admins can change it (organization owners and admins are always project admins). Other members can inspect and test the policy; ask a project admin to save changes.

1. Select **Enable PII redaction**.
2. Under **What to redact**, choose built-in entity types (for example **Email**, **Phone**, **Credit Card**, or **Person Name**) or enter a **Label** and **Regular expression** and select **Add pattern**.
3. Under **Where to apply**, choose span types. No selection means every span type.
4. Under **How to transform**, choose **Replace**, **Mask**, or **Remove**.
5. Select **Save policy**.

Use the **Playground** tab to paste **Sample text** and review the **Redacted output** before saving.

Test the policy on representative non-production traces. Confirm what remains visible in inputs, outputs, tool data, attributes, search, and downstream AI workflows.

### Understand redaction limits

- A new policy does not automatically clean historical data.
- Redaction may remove evidence needed for an Eval or investigation.
- Pattern-based controls can miss unrecognized sensitive content.
- Imported traces may already contain values captured by the source.
- Managed prompt content is a separate data path; telemetry masking does not rewrite it.
- External tickets, Slack messages, and exports follow their own data controls.

When required evidence is redacted, the reviewer or investigation should report insufficient evidence rather than infer the missing value.

### Plan retention and deletion

The dashboard does not expose a retention setting. Your plan sets the retention period; **Settings → Organization → Billing & usage** lists it under **Plan limits**. See [Billing and usage](https://docs.neatlogs.com/docs/workspace/billing-and-usage). Confirm with Neatlogs:

- default retention period;
- whether projects can use different periods;
- archive and backup behavior;
- deletion workflow;
- treatment of imported history;
- historical cleanup after a policy change;
- deletion behavior for external exports and connected systems.

Organization owners and admins can archive a project or delete it from the workspace switcher. Restore an archived project from **Archived projects** in the same switcher. A deleted project becomes unavailable, and any retained data follows the applicable retention policy.

### Verify data residency and AI processing

Neatlogs runs separate US and EU deployments:

| Region | Dashboard | SDK ingest |
| - | - | - |
| US | `https://app.neatlogs.com` | `https://ingest.neatlogs.com` |
| EU | `https://eu.app.neatlogs.com` | `https://eu.ingest.neatlogs.com` |

Projects, keys, and tokens belong to the deployment that issued them and do not work in the other region. Point SDKs at the ingest endpoint for your project's region.

Residency covers more than the region of an import source.

Ask where:

- primary telemetry is stored;
- backups and archives reside;
- AI investigation and evaluation processing occurs;
- model providers process evidence;
- support access is performed;
- logs and derived data are retained.

AI features use the Neatlogs-managed model unless a project uses its own [provider key](https://docs.neatlogs.com/docs/workspace/model-providers), in which case that provider processes the evidence. Verify these requirements against the deployment documentation or agreement. Do not infer them from a provider endpoint alone.

[AI evaluators](https://docs.neatlogs.com/docs/evals/ai-evaluator) have one more control. The **Decision model** setting sends trace input and output, evidence, and grading criteria to the external provider TypeSafe for extra processing beyond the selected model. For a user without a saved preference, new evaluators default to on; the editor remembers the user's preference. Check it on each evaluator and turn it off when evidence must stay with the selected model.

### Control access and connected systems

Use project access for telemetry boundaries and grant external tools only to the workflows that need them.

Review:

- organization and project membership;
- guest review scope;
- service accounts and their project bindings;
- Slack, Discord, GitHub, Linear, and Jira connections;
- personal Tools & MCP connections;
- AI evaluator evidence and tool grants;
- model-provider credentials;
- project API keys and HTTP ingest keys.

Removing a Neatlogs permission may not revoke data already exported to an external system.

### Understand activity and audit evidence

**Settings → Organization → Audit log** is visible to organization owners and admins. It currently records project archive, restore, and deletion only. Entity change history, alert history, import jobs, and incident lifecycle events provide other operational provenance.

Do not represent these records as a comprehensive compliance audit log.

### Confirm enterprise and deployment requirements

The dashboard supports email and password or Google sign-in and has no SAML SSO or SCIM settings. Capabilities such as SSO, provisioning, private networking, and self-managed deployment are not self-service; the Public API and CLI do not support self-hosted deployments.

Before relying on one, confirm with Neatlogs:

- supported configuration;
- identity and provisioning ownership;
- upgrade and incident responsibilities;
- backup and recovery process;
- observability and support boundaries;
- security documentation and contractual commitments.

Infrastructure present in a codebase is not itself a public support commitment.

### Security review checklist

Before production:

1. define allowed and prohibited trace data;
2. test SDK masking and the project's PII redaction policy;
3. set project membership and reviewer scope;
4. inspect integration and AI-tool permissions;
5. confirm retention, deletion, residency, and model processing;
6. store keys through approved secret paths;
7. document how to report a suspected exposure;
8. verify the controls again after major workflow changes.

### Frequently asked questions

#### Is data encrypted?

Exact encryption, key management, and compliance commitments must come from Neatlogs security documentation or your agreement. Saved credentials such as provider keys and secrets are write-only in the dashboard and cannot be revealed after saving.

#### Can I choose retention in the dashboard?

No. Confirm retention with Neatlogs.

#### Does redaction remove previously stored values?

No. Enabling a policy does not retroactively clean historical data by itself.

#### What happens if server-side redaction fails?

On normal asynchronous trace ingestion, the event is retried rather than stored unredacted. Other endpoints have their own behavior, so mask data in the SDK when it must never leave your process.

#### Is self-managed deployment available?

Confirm supported deployment options and responsibilities directly with Neatlogs.

#### What should I do if a secret appears in a trace?

Revoke the secret at its provider, restrict access to the affected evidence, and follow the organization's incident and deletion process.

### Next step

[Review troubleshooting and support →](https://docs.neatlogs.com/docs/help/troubleshooting)

---

## Integrations

https://docs.neatlogs.com/docs/workspace/integrations

Connect Slack, Discord, Linear, Jira, GitHub, coding agents, trace imports, and webhooks so alerts, incidents, and fixes reach the tools your team already uses.

Integrations connect Neatlogs to the tools your team works in. Alerts and new incidents post to Slack, an incident becomes a Linear or Jira issue, a fix goes to a coding agent against your GitHub repository, and traces from another observability platform land in a Neatlogs project. Use this page to decide which connection a workflow needs, where to connect it, and who can.

> **Note:** This page covers product workflows. To instrument your application with an SDK or framework (OpenAI, LangChain, CrewAI, and others), see the [SDK integrations catalog](https://docs.neatlogs.com/integrations). To let Neatlogs AI (**Investigate** chat and **neat AI** on traces) read your own GitHub, Linear, Slack, or Notion account in chat, see [Tools & MCP](https://docs.neatlogs.com/docs/workspace/tools-and-mcps).

### Know where each connection lives

Settings is split into **Account**, **Organization**, and **Project** sections. Organization and Project pages apply to the organization and project selected in the switcher.

| Connection | What it does in Neatlogs | Where to connect | Scope | Who can connect |
| - | - | - | - | - |
| **Slack** | Alert and new-incident posts to channels, personal notification DMs, daily digests, the Neatlogs Slack app | **Settings → Organization → Integrations** | One workspace shared by the organization | Any organization member |
| **Discord** | Neatlogs bot that scans enabled channels and answers when mentioned | **Settings → Organization → Integrations** | One server shared by the organization | Organization owner or admin |
| **Linear**, **Jira** | Push an incident to an issue tracker | **Settings → Organization → Integrations** | Your own account in the selected organization | Any organization member, for themselves |
| **GitHub** | The Neatlogs GitHub App: repository access for investigations, Neatlogs AI chat, and pull requests | **Settings → Organization → Integrations** | Installed for the organization; repositories mapped per project | Organization owner or admin |
| **Notion**, **Asana**, **Basecamp** | Connection only; no alert, incident, or hand-off workflow uses them yet | **Settings → Organization → Integrations** | Your own account in the selected organization | Any organization member |
| **Claude Code**, **Codex**, **Cursor** | Your credentials for coding-agent fix hand-off | **Settings → Account → Coding agents** | Your account in the selected organization | Each member, for themselves |
| **Langfuse**, **LangSmith**, **Braintrust**, **Raindrop**, **Phoenix**, **Arize AX**, **Laminar** | Import traces (and prompts from Langfuse) into a project | **Settings → Project → Trace imports** | Project | Organization owner or admin saves source credentials; a project admin runs imports |
| **Webhooks** | Send selected project events to your own HTTPS endpoint | **Settings → Project → Webhooks** | Project | Project Member or Project Admin |

Slack and Discord are the only shared connections. Linear, Jira, Notion, Asana, and Basecamp credentials belong to the person who connected them, so each teammate who pushes incidents to Linear or Jira connects their own account. If your role can't connect something, ask an organization owner or admin.

### Example: route one failure through your tools

The checkout-assistant team wants three things when payment failures spike:

1. a post in **#checkout-alerts** when the payment-failure alert fires;
2. the resulting incident tracked as a Linear issue;
3. the fix sent to a coding agent against the `checkout-service` repository.

That takes Slack (organization), Linear (each engineer's own account), the GitHub App with `checkout-service` mapped to the project, and a **Coding agents** credential for the engineer who dispatches the fix. The sections below set up each piece.

### Connect an organization integration

1. Open **Settings → Organization → Integrations**.
2. Find the app under **All** or **Available**, or search. Apps are grouped by category: **Collaboration**, **Issue tracking**, **Knowledge**, and **Source code**.
3. Select **Connect**. For Slack, Discord, Linear, Jira, Notion, Asana, and Basecamp you go to the provider to authorize Neatlogs. GitHub opens its own panel (see [GitHub](https://docs.neatlogs.com/docs/workspace/integrations#github)).
4. Approve access at the provider. Neatlogs returns you to the page with the notice "Authorization returned successfully. Check the connection status below to confirm setup is complete."
5. Confirm the row shows **Connected**, then select **Manage** to see the account under **Connected as** and any provider settings.

To remove a connection, select **Manage**, then **Disconnect**, and confirm. Disconnecting Slack or Discord stops every workflow in the organization that uses it.

### Slack

Connect one Slack workspace per organization. Any organization member can connect or disconnect it, so agree on an owner before changing it. A workspace already connected to another Neatlogs organization can't be connected again until it is removed there.

Once Slack is connected:

| Workflow | Where to set it up |
| - | - |
| Alert notifications to a channel or to members' DMs | The alert's **Response** step: turn on Slack and optionally pick a **Slack Channel Override**. See [Create an alert](https://docs.neatlogs.com/docs/monitoring/create-an-alert). |
| Incident lifecycle alerts and daily digests to a shared team channel | **Team channel** on the Slack integration page (or **Settings → Project → Notifications**) |
| Your own Slack DMs and daily digest | **Settings → Account → Notifications** (turn on **Receive Slack direct messages**; @mentions only need the Slack box in the **Comments & Mentions** row) |
| Ask the Neatlogs bot a question by @mentioning it, sending it a DM, or running `/neatlogs [in:<project-key>] <question>`; links to traces, spans, and detections unfurl | Works once Slack is connected. See [Review from Slack](https://docs.neatlogs.com/docs/collaboration/slack-review) |
| Linked Slack threads as incident evidence | **Manage** → **Issue evidence access**: a project admin selects **Authorize thread** for each exact thread |

Invite the Neatlogs app to any private channel you want it to post in. Connecting Slack here does not let Neatlogs AI read channel history; that needs your own Slack connection in [Tools & MCP](https://docs.neatlogs.com/docs/workspace/tools-and-mcps).

### Discord

An organization owner or admin connects the Discord server. Discord is not an alert destination. It adds the Neatlogs bot, which scans channels you enable and answers when mentioned:

- run `/neatlogs enable` in each channel the bot should scan;
- run `/neatlogs disable` to stop, or `/neatlogs status` to check a channel.

Like Slack threads, linked Discord threads corroborate incidents only after a project admin authorizes them under **Issue evidence access**.

### Linear and Jira

Each engineer who exports work connects their own Linear or Jira account. Issues are created with that account's access in the tracker.

- On an incident with a fix, use **Push to** and choose **Linear** or **Jira**. The issue includes the root cause, evidence, recommended fix, linked traces, and a link back to Neatlogs. See [Create tickets and close the loop](https://docs.neatlogs.com/docs/collaboration/tickets-and-resolution).
- Pushing doesn't change the incident's status, and status changes in Linear or Jira don't sync back. Update the incident yourself when the work ships.
- For Jira, **Manage** also offers a standalone **Create Jira issue** button.

Connecting Linear here is separate from connecting Linear in [Tools & MCP](https://docs.neatlogs.com/docs/workspace/tools-and-mcps), which lets Neatlogs AI read your Linear issues in chat.

### GitHub

GitHub connects through the Neatlogs GitHub App, installed once for the organization. An organization owner or admin manages it; other members see "Ask an organization owner or admin to install the GitHub App."

1. In **Settings → Organization → Integrations**, select **Connect** next to **GitHub**, then **Install Neatlogs GitHub App**.
2. On GitHub, choose the account and repositories to grant. If your GitHub organization requires approval, Neatlogs shows **Waiting for GitHub organization approval**; after a GitHub owner approves, select **Check approval status**.
3. Back in Neatlogs, with the project selected, check the repositories this project may use. Turn on **Allow pull request writes** only for repositories where Neatlogs may open pull requests.
4. Select **Save project access**. Repeat for each project.
5. Choose a **Repository access policy**: **Shared** uses the App's permissions; **Strict** also checks each member's own GitHub permissions, and members authorize the App in Tools & MCP.

Neatlogs AI uses only repositories mapped to the current project, and a pull request is opened only when someone clearly asks for one. Disconnecting the App "immediately disables GitHub access for every project in this organization. It does not uninstall the App from GitHub."

### Coding agents

Open **Settings → Account → Coding agents** to connect your own **Claude Code**, **Codex**, or **Cursor** credentials. They belong to your account in the selected organization; teammates connect their own. Cursor uses a Cursor User API Key. Repository access still comes from the [GitHub App](https://docs.neatlogs.com/docs/workspace/integrations#github).

On an incident, **Fix in** offers **Open in** targets for your editor and **Cloud Agent** targets. Use the menu to check which cloud targets are enabled for your project. For Claude Code Routines configuration and session monitoring, see [Long-running sessions](https://docs.neatlogs.com/guides/long-running-sessions). See [Review and hand off a fix](https://docs.neatlogs.com/docs/incidents/hand-off-a-fix).

### Trace imports

Open **Settings → Project → Trace imports** to bring traces from Langfuse, LangSmith, Braintrust, Raindrop, Phoenix, Arize AX, or Laminar into the selected project. Source credentials are shared by the organization and saved by an organization owner or admin; running an import into a project requires Project Admin on that project.

Follow [Import traces](https://docs.neatlogs.com/docs/get-started/import) for each source, and [Troubleshoot imports](https://docs.neatlogs.com/docs/help/imports) if a job stalls or traces are missing.

### Webhooks

Open **Settings → Project → Webhooks** and select **Create webhook**. Give it a name and an **Endpoint URL**, optionally a **Signing secret** so your endpoint can verify Neatlogs, and pick the events to send: alert firings, incident alerts, new incidents, approvals, comments and mentions, prompt version changes, experiment results, the daily digest, and evaluation assignments.

After saving, use **Send test event** and check the delivery history under **Settings & deliveries**. **Pause delivery** stops sending without deleting the webhook. An alert rule can also deliver to one webhook. Creating webhooks requires Project Member or Project Admin.

### Confirm the connection works

A connection is ready when:

- the row shows **Connected** and **Manage** shows the expected workspace or account;
- one real workflow succeeds end to end, for example a **Send test** from the alert's **Configuration** tab posts in the intended Slack channel, or **Push to** creates an issue in the right Linear team;
- for GitHub, the project's repositories are checked and saved;
- for webhooks, the **Send test event** delivery appears in the webhook's delivery history and your endpoint received it.

### Troubleshoot

| Symptom | Check |
| - | - |
| "Only an organization owner or admin can connect or disconnect Discord." | Ask an owner or admin; the same applies to the GitHub App |
| "Your organization already has a different workspace connected." | Disconnect the current Slack or Discord connection first |
| "This provider workspace is already connected to another organization." | Remove it from the other Neatlogs organization |
| "This connection has not been configured by your administrator." | The provider isn't set up for this deployment; contact support |
| A teammate can't push to Linear or Jira | They need their own connection in **Settings → Organization → Integrations** |
| Neatlogs AI can't read Slack or Linear | Chat access uses [Tools & MCP](https://docs.neatlogs.com/docs/workspace/tools-and-mcps), not this page |
| A repository is missing for GitHub | The App's repository grant on GitHub and the project's saved repository access |

For OAuth failures, wrong accounts, and revoked access, see [Troubleshoot connections and permissions](https://docs.neatlogs.com/docs/help/connections).

### Frequently asked questions

#### Do I need to connect Linear myself if a teammate already did?

Yes. Linear and Jira connections belong to the person who made them. Each person who pushes incidents connects their own account.

#### Does connecting Slack send alerts automatically?

No. An alert rule must have Slack turned on in its **Response** step, and new-incident posts need an **Incident Slack channel** in **Settings → Project → Notifications**.

#### Can Discord receive alerts?

No. Alerts deliver in-app, by email, to Slack, and to one webhook per rule.

#### Does disconnecting my Linear or Jira account affect teammates?

No. It removes only your connection. Teammates who connected their own accounts keep exporting with them.

#### Where are SDK API keys managed?

Under **Settings → Project → API keys**. See [Understand project keys](https://docs.neatlogs.com/docs/workspace/projects-and-workflows#understand-project-keys).

### Next step

[Connect your own apps for Neatlogs AI →](https://docs.neatlogs.com/docs/workspace/tools-and-mcps)

---

## Members, roles, and permissions

https://docs.neatlogs.com/docs/workspace/members-and-permissions

Grant the minimum access needed across the organization, projects, reviews, and external connections.

Access in Neatlogs has several layers. Organization membership, project access, reviewer assignment, and external connection permissions are related but not interchangeable.

| Boundary | Controls |
| - | - |
| **Organization membership** | Organization role, membership administration, and the default access to every project |
| **Project access** | Visibility and actions within one telemetry project |
| **Reviewer assignment** | Which Eval questions a person is asked to review |
| **Service account** | An automation identity with explicit project bindings and token scopes |
| **Organization integration** | Shared connections such as Slack, GitHub, Linear, or Jira |
| **Personal tool connection** | External context a specific user can expose to an allowed AI workflow |
| **External provider permission** | Repositories, channels, or projects the connected account can access |

### Understand the roles

Every person in an organization has one organization role. That role sets their default role on every project in the organization.

| Organization role | What it allows | Default project role |
| - | - | - |
| **Owner** | Everything an admin can do, plus billing ownership. Only the owner can transfer ownership; it is never granted by invitation. | Project admin, cannot be lowered |
| **Admin** | Invite, remove, and change the role of members (except the owner); manage project access overrides and service accounts; view the organization **Audit log**; archive and delete projects | Project admin, cannot be lowered |
| **Member** | View the member list and create projects | Project member, can be raised or lowered per project |
| **Guest** | View and complete assigned evals only | No access until an owner or admin grants project viewer access on a specific project |

Project roles control what a person can do inside one project:

| Project role | Typical actions |
| - | - |
| **Admin** (project admin) | Everything a project member can do, plus project administration such as saving the PII redaction policy and approving a detection drafted by [Experiments (beta)](https://docs.neatlogs.com/docs/experiments) |
| **Member** (project member) | Work with project data, Evals, prompts, and alerts; run [Experiments (beta)](https://docs.neatlogs.com/docs/experiments) and draft detections for them; rename the project; configure project AI provider keys |
| **Viewer** (project viewer) | Read-only access, plus comments and assigned Eval responses; can read experiment results but not run experiments |

When a page shows a view-only notice, the action needs a higher role. Ask a project admin, or an organization owner or admin.

### Add a teammate safely

Before inviting someone, decide what they need to do:

- inspect traces in one project;
- review assigned Eval questions;
- configure organization integrations;
- manage provider credentials;
- investigate incidents;
- dispatch work to a repository or tracker.

Then grant the narrowest organization role and project overrides that support those tasks.

#### Organization membership

Use **Settings → Organization → Members** to see the organization's people and pending invitations. Anyone in the organization can view the list. Only organization owners and admins see **Invite member** and can remove people or change roles; ask one of them if you need a change.

To invite someone, select **Invite member**, enter their email, choose **Admin**, **Member**, or **Guest**, and select **Send invitation**. Pending invitations appear on the **Invitations** tab, where owners and admins can choose **Resend invitation** or **Revoke invitation**. An invitation expires after 7 days, and resending it starts a new 7-day period.

On the **Members** tab, owners and admins change a person's organization role from the role menu on their row. Admins cannot change the owner's role. Select **Remove member** in the row menu to take someone out of the organization. You can leave an organization yourself with **Leave organization**, unless you are its owner. To transfer ownership, the owner picks **Owner** in another member's role menu and confirms **Transfer ownership**. The previous owner becomes an admin.

Membership alone does not imply the same access to every project. Members inherit project access, and project overrides can raise or lower it; guests get nothing until an override grants it.

#### Project access

Only organization owners and admins can view and change project access. Open **Settings → Project → Access** with the intended project selected in the workspace switcher. Other members see their own project role and a notice instead of the roster; ask an organization owner or admin to grant or change access.

The page lists only overrides: people whose access in this project differs from what their organization role gives them. To add one, select **Add override**, choose the person, and pick **Admin**, **Member**, or **Viewer**. Guests can only be given **Viewer**. Use **Reset to inherited** to remove an override. Owners and admins always keep project administration, and organization members cannot currently be given no access to a project.

Confirm the selected project before changing access.

### Reviewer and guest access

Eval questions can be assigned to teammates per question. This allows a policy specialist to review policy correctness without owning every Eval configuration decision.

A guest reviewer can complete assigned evals through a scoped review link. That link is bound to the assigned review and can expire; it does not grant general dashboard or project access.

Do not send an ordinary project link and assume it behaves as a guest grant.

### Give automation its own identity

Use **Settings → Organization → Service accounts** for CI jobs, scripts, and agents that call the Public API or CLI. A service account is bound to specific projects with a role, and its tokens carry scopes and an expiry. Only organization owners and admins can create service accounts or change their access. Service accounts cannot run [Experiments (beta)](https://docs.neatlogs.com/docs/experiments), which need a person's own sign-in. See [Public API authentication](https://docs.neatlogs.com/api-reference/authentication) and [CLI automation](https://docs.neatlogs.com/cli/automation).

### Understand connection permissions

Shared organization integrations and personal AI-tool connections solve different problems.

| Connection | Where | Typical purpose | Who manages it |
| - | - | - | - |
| **Organization integration** | **Settings → Organization → Integrations** | Slack alert delivery and collaboration, Discord, Linear, Jira, Asana, or Basecamp tickets, Notion, and the GitHub App | Any organization member can connect Slack, Linear, Jira, Notion, Asana, or Basecamp. Only owners and admins can connect Discord or install the GitHub App. |
| **Trace import** | **Settings → Project → Trace imports** | Read traces from an external observability platform | Owners and admins manage the shared source connection; project admins start and control import jobs |
| **Tools and MCP connection** | **Settings → Account → Tools & MCP** | Your own connected apps and MCP servers, used with your permissions by AI workflows | Each user, for themselves |
| **AI provider key** | **Settings → Project → AI providers**, or **Settings → Organization → AI providers** for keys shared by every project | Authorize model use for AI features | Project members and admins for project keys; organization owners and admins for shared keys |

Slack and Discord are shared organization connections. Credentials for the other organization integrations belong to the person who connected them.

The external provider also enforces its own access. A GitHub installation limited to two repositories cannot expose a third repository merely because the Neatlogs user is an administrator.

### Keep permission boundaries clear

- Reading a trace does not grant permission to change a detection.
- Mentioning someone does not grant project access.
- Accepting a fix does not grant repository or deployment permission.
- Connecting a tool does not make it available to every evaluator.
- Slack delivery does not grant an AI agent channel-history access.
- A provider key does not authorize telemetry ingestion.
- Project IDs supplied by a client do not replace authenticated access checks.

### Review access over time

Review membership and connections when:

- someone changes teams or leaves;
- a project begins capturing more sensitive data;
- an evaluator gains external tools;
- an integration owner changes;
- a repository, Slack workspace, or tracker is reorganized;
- a credential is rotated or revoked.

Remove the Neatlogs grant and revoke external access where applicable. Those may be separate actions.

### Understand activity records

Organization owners and admins can open **Settings → Organization → Audit log**. It currently records project archive, restore, and deletion only; other organization changes are not included yet. Filter it by **Action**: **Archived**, **Restored**, or **Deleted**. Product activity, entity history, and integration histories provide other useful provenance.

Do not treat this activity as a comprehensive compliance audit log.

### Frequently asked questions

#### Why can a teammate see the organization but not a project?

Organization membership and project access are separate. A guest needs a project override, and an override can also restrict a member to **Viewer**.

#### Why does the project access page not show the roster?

Only organization owners and admins can view and change project access. Ask one of them to make the change.

#### Can a guest open other traces?

A guest review link exposes only its assigned review. Ordinary dashboard access still requires a project override from an owner or admin.

#### Who can configure integrations?

It depends on the connection type. See [Understand connection permissions](https://docs.neatlogs.com/docs/workspace/members-and-permissions#understand-connection-permissions). Ask an organization owner or admin for Discord, the GitHub App, or a trace-import source connection.

#### Does removing project access revoke OAuth access?

Not necessarily. Remove the Neatlogs grant and disconnect or revoke the external app when appropriate.

#### Does connecting a tool make it available to all investigations?

Your own Tools & MCP connections are available to the AI assistants you use, with your permissions; they are not shared with teammates. An AI evaluator can use a tool only when the tool is granted to that evaluator.

### Next step

[Configure model providers →](https://docs.neatlogs.com/docs/workspace/model-providers)

---

## Model providers and keys

https://docs.neatlogs.com/docs/workspace/model-providers

Configure model access for Neatlogs AI workflows, test it safely, and rotate credentials without interruption.

Model-provider settings control which models supported Neatlogs AI workflows can use. They do not control which models your traced application uses.

### Choose the source of model access

Model access comes from two places:

- a Neatlogs-managed model, which needs no configuration;
- your own provider key, set for one project or shared by every project in the organization.

How each AI workflow uses them:

| Workflow | Without a provider key | With a provider key |
| - | - | - |
| **investigate** chat | Runs on the **Neatlogs** managed model | Each user can pick a configured provider model in the chat model picker |
| AI evaluators | Use the **Neatlogs** default model | An evaluator can be set to a configured provider model |
| **improve → playground** (beta) | Shows **No provider configured yet.** | Runs prompts on the configured provider models |

A model name appearing in a picker does not by itself guarantee that a provider connection is configured. When no key is set up for the project, each picker links to AI provider settings.

If an AI evaluator is set to a provider whose key is later removed or deactivated, the evaluator runs on the Neatlogs managed model instead of failing. When evaluation must stay with your own provider, check each evaluator's model after you change or remove a key. An LLM judge's **Decision model** setting is a separate data flow: see [Data and security](https://docs.neatlogs.com/docs/workspace/data-and-security#verify-data-residency-and-ai-processing).

### Understand the credential types

| Credential | Purpose |
| - | - |
| **AI provider key** | Authorizes Neatlogs to call a model provider |
| **Neatlogs project key** | Sends telemetry to a Neatlogs project |
| **External integration OAuth token** | Authorizes a connected service such as Slack or GitHub |

Do not substitute one for another or store provider credentials in trace attributes.

### Configure a provider

There are two places to set a key.

**For one project.** Open **Settings → Project → AI providers** with the intended project selected. Keys configured here apply only to the selected project. The page has two sections:

- **Project keys**: the provider catalog for this project. Use the **All**, **Configured**, and **Available** tabs or search to find a provider, then select **Set up** (or **Configure** for an existing key).
- **Organization keys**: keys shared across the organization, which this project inherits. Use **Test connection** to check one. Removing one may interrupt AI features in other projects.

Project members and admins can set up, test, and remove project keys. Project viewers see the page as view-only; ask a project member or admin to configure a key.

**For the whole organization.** Open **Settings → Organization → AI providers**. Keys on this page are shared across all projects, and a project key can override them for a single project. Organization owners and admins manage these keys. Other members see the page as view-only.

The catalog includes OpenAI, Anthropic, Google Gemini, Azure OpenAI, xAI, Groq, Mistral, DeepSeek, Together AI, Fireworks AI, Cerebras, a **Self-hosted / Custom** OpenAI-compatible endpoint, and many other OpenAI-compatible providers. Azure OpenAI asks for a **Base URL**, **API key**, optional **API version**, and the **Deployment names** you created in Azure.

In the configuration dialog, choose a **Default model**, then select **Test key** before **Save**.

After saving:

1. confirm the key tests successfully;
2. run one safe Playground or evaluator example;
3. confirm the expected model appears in the intended picker;
4. inspect any authorization, region, deployment-name, or model-access error.

### Choose a model for the task

Consider:

- judgment or investigation quality;
- evidence size and context requirements;
- structured-output reliability;
- tool-use support;
- latency;
- token and model cost;
- data-processing requirements.

Test on representative traces before broad assignment. A model that succeeds on one short example may fail on long traces, ambiguous rubrics, or tool-heavy investigations.

Different Neatlogs workflows can support different provider and model combinations. Verify the picker in the intended evaluator, Playground, or Investigate surface.

### Keep credentials out of evidence

Store provider credentials only through the intended settings and secret paths.

Never place keys in:

- prompts;
- trace inputs, outputs, or attributes;
- comments;
- evaluator examples;
- tickets;
- screenshots shared with support.

If a key appears in captured evidence, revoke it at the provider and follow the organization's incident process.

### Rotate a provider key

Use a staged rotation:

1. create the replacement key at the provider;
2. update the credential in Neatlogs (**Configure** on the provider row, on the project or organization page that holds it);
3. select **Test key**;
4. run a safe dependent workflow;
5. confirm evaluators and other consumers succeed;
6. revoke the old key at the provider;
7. record the rotation according to your security process.

Avoid revoking the active key before confirming the replacement, unless immediate revocation is required for security. Removing a project key with **Remove provider key** can make models unavailable or fall back to the managed model.

### Troubleshoot provider access

| Symptom | Check |
| - | - |
| Model says not configured | Provider key for the selected project or the organization, and its default model or deployments |
| Authentication fails | Key value, provider account, expiration, and endpoint |
| Azure model is missing | Base URL, deployment names, API version, and access |
| One feature works and another does not | Model support can differ by product workflow |
| Tool-based evaluator fails | Model tool capability plus evaluator tool grants |
| Requests exceed limits | Provider quota, rate limits, evidence size, and concurrency |

### Frequently asked questions

#### Does one configured provider work for every AI feature?

Not necessarily. Model and provider support can differ between Playground, evaluators, and Investigate.

#### Can project members see the raw key?

No. Saved keys are returned masked. Keep your own copy in your secret manager: you will need the original key to reconnect after removing it.

#### Why is a model unavailable after the key tests successfully?

The account may not have access to that model, or the intended Neatlogs workflow may not support it.

#### Is the provider key the same as the Neatlogs API key?

No. Provider keys authorize model use. Neatlogs project keys authorize telemetry or supported project API access.

### Next step

[Review data and security controls →](https://docs.neatlogs.com/docs/workspace/data-and-security)

---

## Projects, workflows, and environments

https://docs.neatlogs.com/docs/workspace/projects-and-workflows

Organize telemetry so access, credentials, search, and production comparisons remain predictable.

Projects, workflows, and environments describe different boundaries:

| Concept | What it separates | Example |
| - | - | - |
| **Project** | Telemetry, access, keys, and project configuration | Customer-support agents |
| **Workflow** | One stable application behavior within a project | Refund assistant |
| **Environment** | Where that behavior ran (a tag) | production |
| **Release** | Which deployed version produced the run (a tag) | release-2026.08.20.1 |

Using one field for several jobs makes traces difficult to route and compare.

### Design the project boundary first

A project is the main telemetry and configuration boundary. It owns or scopes traces, detections, alerts, Evals, managed prompts, API keys, PII redaction policy, AI provider keys, trace imports, and other project settings.

Create separate projects when any of these must differ:

- member access;
- telemetry credentials;
- privacy or retention policy;
- operational ownership;
- customer or regulatory isolation;
- integration configuration.

Do not create a project merely to represent every workflow or release. That fragments related evidence and makes cross-workflow investigation harder.

#### Create or switch projects

Projects live in the workspace switcher in the sidebar. Select a project there to switch; the dashboard and project settings follow the selected project.

To create one, open the switcher, select **Add project** (the plus button next to **Project**), enter a **Project Name** and optional **Description**, and select **Create Project**. Organization owners, admins, and members can create projects; guests cannot. Only organization owners and admins can archive or delete a project, so other members should ask one of them.

Keep project names unique within the organization. Browser write keys choose their destination by project name, and an ambiguous name is rejected.

#### Example workspace design

```text
Organization: Acme
├── Project: Customer support
│   ├── Workflow: refund-assistant
│   ├── Workflow: order-status
│   └── Workflow: escalation-router
└── Project: Internal research
    ├── Workflow: market-research
    └── Workflow: account-briefing
```

This split is useful when support and internal research have different users, keys, and data policies.

### Use stable workflow names

A workflow identifies an application behavior people will search and compare over time. The SDK sets it with `workflow_name` on `init()` or a `Client`, and the trace list can filter by **Workflow**.

Good names describe the feature:

- **refund-assistant**
- **checkout-agent**
- **support-ticket-triage**
- **policy-research**

Avoid values that change per run:

- customer IDs;
- request IDs;
- timestamps;
- model versions;
- environments;
- release numbers.

Those values belong in tags, sessions, end-user identity, or attributes.

A single process can emit several workflows when it serves several business behaviors. Create a separate `Client` per workflow (even with the same project API key) so each feature carries its own resource-level `workflow_name`. See [Workflow name](https://docs.neatlogs.com/sdk/workflow-name) and [Multiple workflows](https://docs.neatlogs.com/sdk/multiple-workflows).

### Keep environments and releases separate

Environment and release identify where and which version ran. Neatlogs does not have dedicated environment or release fields: record them as [tags](https://docs.neatlogs.com/sdk/tags) on `init()`, and filter the trace list by **Tags**.

Use stable values such as:

- **production**
- **staging**
- **release-2026.08.20.1**
- **prompt-refund-v14**

This lets you answer:

- Did the regression start after one release?
- Does staging reproduce production behavior?
- Which prompt version produced the failed run?
- Are quality trends mixing unrelated environments?

Do not encode the environment or release into the workflow name. **refund-assistant-production-v14** will create a new workflow series every time the version changes.

### Understand project keys

A telemetry credential sends data to a fixed project, or to the project it names. The dashboard project currently open in a user's browser does not change that destination.

| Credential | Where you get it | What it can do | Use it for |
| - | - | - | - |
| **Project API key** | **Settings → Project → API keys**, **Project API key** section | Ingest and read for one project | Server-side SDKs (`NEATLOGS_API_KEY`) and SDK features that read project data, such as managed prompts |
| **HTTP ingest key** (`nlw_`) | Same page, **HTTP ingest key** section | Ingest only, through `POST /v1/trace`; personal to you and usable for any project in the organization, named by `project` | Browser and other public client code. See [Browser SDK](https://docs.neatlogs.com/sdk/browser). |
| **Project ingest credential** (`nli_`) | [Public API](https://docs.neatlogs.com/api-reference/endpoints/ingest-credentials) or [CLI](https://docs.neatlogs.com/cli/commands/ingest-credentials) | Ingest only, bound to one project, expiring, and rotatable | Server-side export when you need a credential you can rotate or revoke |
| **Service-account token** | **Settings → Organization → Service accounts** | Public API calls on the projects the account is bound to, limited by its scopes | CI, scripts, and agents using the [Public API](https://docs.neatlogs.com/api-reference/authentication) or [CLI](https://docs.neatlogs.com/cli/automation) |

Browser code must only ever use an `nlw_` HTTP ingest key. A project API key also grants read access, so never embed it in client-side code.

The project API key can be revealed and copied, but the dashboard does not rotate or revoke it. Store it in the approved secret manager and label its deployment purpose. When you need rotation, use an expiring project ingest credential for export instead. Rotating or revoking your HTTP ingest key (**Rotate key** or **Revoke key**) stops the old key immediately in every project that uses it.

Service accounts are created and managed by organization owners and admins. Other members can ask one of them to create an identity and bind it to the right projects.

When traces appear in the wrong project, check the key used by the application, the `project` name sent with a write key, or the import mapping before changing dashboard filters.

### Organize native and imported traces

An import maps one source project into a target Neatlogs project. Configure it under **Settings → Project → Trace imports**; see [Import traces](https://docs.neatlogs.com/docs/get-started/import).

Native and imported evidence can be searched and analyzed together when their workflow, environment, and field semantics are comparable. The source may omit parent relationships, tool results, or attributes that native instrumentation captures.

Keep source identity visible during migration or overlap. Avoid counting the same application execution twice when both an import and native instrumentation include it.

### Find a setting

Open **Settings** from the gear icon at the bottom of the sidebar. Its pages are grouped by what they apply to. **Organization** and **Project** pages follow the organization and project selected in the switcher.

| Section | Pages |
| - | - |
| **Account** | **Profile**, **Notifications**, **Tools & MCP**, **Coding agents** |
| **Organization** | **Members**, **Billing & usage**, **Service accounts**, **AI providers**, **Integrations**, **Audit log** |
| **Project** | **AI providers**, **Access**, **API keys**, **PII redaction**, **Notifications**, **Alert rules**, **Trace imports**, **Webhooks** |

**Profile** shows your email, sign-in methods, and when you joined. You can change your name, photo, and default timezone there, and set or change your email password.

You only see the pages your role can read. For example, **Billing & usage**, **Service accounts**, and **Audit log** are for organization owners and admins, and **Access** is for organization owners and admins too. See [Members, roles, and permissions](https://docs.neatlogs.com/docs/workspace/members-and-permissions) and [Billing and usage](https://docs.neatlogs.com/docs/workspace/billing-and-usage).

### Review the design before production

Check:

1. each project has a clear access and data boundary;
2. each application behavior has a stable workflow name;
3. environments and releases use consistent tags;
4. each deployment uses the credential intended for its project;
5. imported and native naming is comparable;
6. dashboards and Evals can filter production from test traffic.

Changing inconsistent names early is easier than repairing months of fragmented telemetry.

### Frequently asked questions

#### Should development and production share a project?

Separate them when access, privacy, or operational ownership differs. If they share, tag the environment consistently and include that tag in every production filter.

#### Can one application use several projects?

Yes. Use separate project keys or isolated clients and choose the boundary intentionally. See [Secondary clients](https://docs.neatlogs.com/sdk/secondary-clients).

#### Can a project contain several workflows?

Yes. That is the normal model for related application features with shared ownership.

#### Does changing the dashboard project move telemetry?

No. The ingestion key, the project named by a write key, or the import mapping determines the destination.

#### What if a workflow is renamed?

Treat the new name as a new comparison identity. If the behavior did not actually change, keep the stable name and represent the release in a tag.

#### What if the project API key leaks?

The dashboard cannot rotate or revoke it. A [credential migration](https://docs.neatlogs.com/api-reference/endpoints/credential-migrations) can move export to a project ingest credential and then revoke the old project key. Before revoking it, account for SDK features that read with the project key, such as managed prompts. Contact [support](https://docs.neatlogs.com/docs/help/support) if you need help.

### Next step

[Configure members and permissions →](https://docs.neatlogs.com/docs/workspace/members-and-permissions)

---

## Tools & MCP

https://docs.neatlogs.com/docs/workspace/tools-and-mcps

Connect your own GitHub, Linear, Slack, Notion, and other app accounts so Neatlogs AI can read them in chat, and add custom MCP servers for AI evaluators.

When you're debugging an agent, the context you need is rarely all in Neatlogs. The failing run points at a pull request, a Linear issue, a Slack thread, or a Notion doc. **Tools & MCP** lets you connect those accounts to Neatlogs so [Neatlogs AI](https://docs.neatlogs.com/docs/workspace/tools-and-mcps#in-neatlogs-ai) (both the chat in **Investigate** and the **neat AI** panel on a trace) can read them while helping you, without you leaving the chat to copy things across.

You connect apps under **Settings → Account → Tools & MCP**. It's a personal setting: each teammate connects their own accounts, separately in each organization. Connected apps always run **with your permissions**: Neatlogs AI only sees the issues, channels, and pages *your* account can, never a shared team token. The exception is GitHub repositories reached through your organization's GitHub App, which follow the App's access policy (see [GitHub](https://docs.neatlogs.com/docs/workspace/tools-and-mcps#github)).

---

#### Connectable apps

Connect any of these with an OAuth sign-in. There are no tokens to paste:

| App | What Neatlogs AI can do |
| - | - |
| **GitHub** | Search your code and read repository files to ground a fix in the actual source (see [GitHub](https://docs.neatlogs.com/docs/workspace/tools-and-mcps#github)) |
| **Linear** | List and inspect issues so a run can be tied back to the ticket that tracks it |
| **Slack** | Read channel history for context |
| **Notion** | Search and read pages and docs from your knowledge base |

These four are marked **Featured**, but the catalog is larger: search **Settings → Account → Tools & MCP** for other apps (for example Gmail or Jira). Apps that aren't enabled for your deployment show **Unavailable**.

> **Note:** Connected apps are read-only in chat. Neatlogs AI can search, list, and read through them, but it does not post messages, create or edit issues, or change records in those apps. The one exception is a GitHub pull request, which goes through your organization's GitHub App (see [GitHub](https://docs.neatlogs.com/docs/workspace/tools-and-mcps#github)).

> **Note:** Connections are per teammate and scoped to the organization selected in the switcher. Connecting GitHub for yourself doesn't connect it for anyone else, and everything a tool does runs under your own account's access.

---

#### Connecting an app

1. Open **Settings → Account → Tools & MCP** and stay on the **Apps** tab.
2. Find the app. Filter with **All**, **Connected**, or **Available**, or type at least two characters to search apps and capabilities across the whole catalog.
3. Select **Connect**. Authorization opens in a new tab; if your browser blocks it, allow pop-ups for Neatlogs and select **Connect** again.
4. Approve access in that tab, return to Neatlogs, and select **Check connection**. The app now shows **Connected** and is available in chat.

Select **Reauthorize** to renew or change the permissions you granted. To disconnect, select **Disconnect**, then **Disconnect account**. Neatlogs AI stops using your account for that app. If you reconnect soon after, Neatlogs may restore the earlier grant without asking you to sign in again.

---

#### GitHub

GitHub has its own entry: select **Manage GitHub**.

- **Repository connections** shows whether your organization's GitHub App grants access. When the App is active, Neatlogs AI uses only repositories mapped to the current project. Under the **Shared** policy it reads them with the App's permissions; under **Strict** it also checks yours. Organization owners and admins install the App, map repositories, and choose the policy in [Integrations](https://docs.neatlogs.com/docs/workspace/integrations#github).
- If the organization uses the **Strict** repository access policy, select **Authorize GitHub App** under **Your App authorization** so Neatlogs AI can use your GitHub permissions for mapped repositories.
- Where your organization offers it, **Individual connection** lets you connect a personal GitHub account (**Connect with GitHub**, later **Reconnect GitHub**) or a personal access token (**Use a personal token**, later **Replace token**).

Neatlogs AI opens a pull request only when you clearly ask for one and an admin has turned on **Allow pull request writes** for that repository.

---

#### Custom MCP servers

The **Custom MCP** tab registers a [Model Context Protocol](https://modelcontextprotocol.io) server that an [AI evaluator](https://docs.neatlogs.com/docs/evals/ai-evaluator) can be granted as evidence while it scores runs.

> **Warning:** Evaluators use tools read-only, and today a custom server works in an evaluator only if it is an endpoint Neatlogs has reviewed for read-only use (currently DeepWiki's public server, `https://mcp.deepwiki.com/mcp`). Other servers can be saved and tested here, but an evaluator that tries to use one gets "This custom MCP server is not supported for read-only evaluation." Chat panels never use custom MCP servers.

1. Select **Add server**.
2. Enter a **Name** and an HTTPS **Server URL** for a Streamable HTTP MCP endpoint.
3. Add any **Authentication headers** the server needs (for example `Authorization`). Header values are encrypted at rest and never shown again.
4. Turn on **Available for evaluator grants**, then select **Save server**.
5. Open the saved server and select **Test saved connection**. Neatlogs sends an MCP `initialize` request to the URL.

The test fails if the server isn't publicly reachable over HTTPS, redirects (redirects are rejected), doesn't answer within about 8 seconds, or returns an error. "Auth rejected (HTTP 401)" or "(HTTP 403)" means the server refused your authentication headers.

Custom MCP servers are personal, like apps: each server belongs to you in the selected organization. An evaluator can use one only when the server has **Available for evaluator grants** turned on and the evaluator's evidence includes **Custom MCP server**. To change credentials later, open the server and select **Replace headers**; saving replaces every stored header. After **Remove server**, evaluator grants that use it lose access to its tools.

---

#### In Neatlogs AI

Once an app is connected, there's nothing extra to switch on in chat. Neatlogs AI picks up your connected apps automatically. Just ask in plain language, and it reaches for the right tool when it helps:

```
"Open the GitHub file where this tool is defined and check the timeout"
"What Linear issue tracks this failing checkout flow?"
"Summarize the #incidents Slack thread from this morning"
"Find the Notion runbook for payment retries"
```

**[Investigate chat](https://docs.neatlogs.com/docs/investigate/search-production)** answers questions across searches, incidents, and sets of runs using your connected context. **[neat AI](https://docs.neatlogs.com/docs/investigate/find-and-read-a-run#ask-a-question-about-the-run)** opens from an individual trace with **Ask neat AI** and uses the same connected apps while answering questions about that run.

> **Note:** Not sure what's connected? Ask "which apps do I have connected?" in chat, or check the **Connected** filter in **Settings → Account → Tools & MCP**.

---

#### How this differs from Integrations

Neatlogs has two places to connect outside tools, for two different jobs:

| | **Tools & MCP** | **[Integrations](https://docs.neatlogs.com/docs/workspace/integrations)** |
| - | - | - |
| Purpose | Give **Neatlogs AI** read access to your apps in chat, and give AI evaluators custom MCP tools | Wire Neatlogs into team workflows: alerts and incident posts, issue export, coding-agent hand-off, trace import, webhooks |
| Where | **Settings → Account → Tools & MCP** | **Settings → Organization → Integrations**, plus **Coding agents**, **Trace imports**, and **Webhooks** |
| Connected by | Each teammate, for themselves | Slack and Discord once for the organization, the GitHub App by an owner or admin, Linear and Jira by each person who exports |
| Examples | GitHub, Linear, Slack, Notion for chat context | Slack alert delivery, pushing an incident to Linear, importing traces from Langfuse |

Some of the same apps appear in both, and that's expected. In **Tools & MCP** they're tools *you* use through chat; in **Integrations** they're wired into Neatlogs workflows. Connecting Linear in one place does not connect it in the other.

---

#### Frequently asked questions

##### Why doesn't Neatlogs AI use my connected apps in a project?

Connected apps work in projects where you're a Project Member or Project Admin, not a Project Viewer. If chat reports that the organization's plan doesn't allow integration tools, ask an organization owner.

##### Can an AI evaluator use my connected apps?

Only when the evaluator's evidence includes **Connected tools & MCP**, and only for read-only calls. See [AI evaluators](https://docs.neatlogs.com/docs/evals/ai-evaluator#connect-tools-when-required).

##### Is this the same as the Neatlogs MCP server?

No. This page connects outside tools *into* Neatlogs. The [Neatlogs MCP server](https://docs.neatlogs.com/integrations/mcp) works the other way: it lets your own coding agent query Neatlogs from your editor.

---

#### Related

- [Search across production](https://docs.neatlogs.com/docs/investigate/search-production): Ask Neatlogs AI in Investigate, using the apps you've connected.
- [Integrations](https://docs.neatlogs.com/docs/workspace/integrations): Slack, Linear, Jira, GitHub, coding agents, trace imports, and webhooks for the team.
- [MCP Server](https://docs.neatlogs.com/integrations/mcp): Let your own coding agent query traces, detections, and incident fixes from your editor.

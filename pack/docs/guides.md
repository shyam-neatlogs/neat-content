## Guides

https://docs.neatlogs.com/guides

End-to-end recipes for tracing real agent stacks with Neatlogs.

Hands-on, copy-paste walkthroughs for the setups we see most. Each guide takes a real architecture — not a toy example — and wires it up with Neatlogs end to end.

### Architectures

- [RAG Pipeline](https://docs.neatlogs.com/guides/rag-pipeline): Trace retrieval, reranking, and generation as one tree — and catch retrieval misses.
- [Multi-Agent with LangGraph](https://docs.neatlogs.com/guides/multi-agent-langgraph): Follow a graph of agents across hand-offs with a single conversation id.
- [CrewAI Multi-Agent Crew](https://docs.neatlogs.com/guides/multi-framework): Instrument a CrewAI crew with per-agent system prompts and per-task user prompts.
- [Custom Orchestration](https://docs.neatlogs.com/guides/custom-orchestration): No framework? Instrument your own orchestrator with spans and workflows.

### Sessions & long-running work

- [Chatbot Sessions](https://docs.neatlogs.com/guides/chatbot-sessions): Group multi-turn conversations so every turn lands in the same session.
- [Long-Running Sessions](https://docs.neatlogs.com/guides/long-running-sessions): Follow a Cursor cloud agent run from an incident until it opens a pull request.

### Machine interfaces

- [MCP Integration](https://docs.neatlogs.com/guides/mcp-integration): Let coding agents search traces, create detections, and work on incident fixes over MCP.
- [llms.txt](https://docs.neatlogs.com/guides/llms-txt): The discovery file that teaches AI agents what Neatlogs can do.

---

## Chatbot Sessions

https://docs.neatlogs.com/guides/chatbot-sessions

Group multi-turn chatbot traces into a single session by passing a session id per turn.

This guide shows how to instrument a multi-turn chatbot so every conversation turn appears as its own trace and all turns for a conversation are grouped together in the neatlogs platform.

The key idea: **each turn is its own trace, and you pass the same `session_id` (your conversation id) on every turn** so Neatlogs groups them. See [Sessions](https://docs.neatlogs.com/sdk/sessions) for the full model.

#### Setup

```python
import os
import neatlogs

neatlogs.init(
    api_key=os.environ["NEATLOGS_API_KEY"],
    workflow_name="support-chatbot",
    instrumentations=["openai"],
)

from openai import OpenAI
client = OpenAI()
```

#### Instrument the turn

Decorate the per-turn agent function with `@neatlogs.span(kind="WORKFLOW")` and pass `session_id` (your conversation id) on it. Each call produces one trace; all turns that pass the same `session_id` group into one session. Set the `end_user_id` here too if you track users.

[Long code sample left out. It is on the page.]

#### Run a multi-turn conversation

Generate one conversation id at the start of the chat and pass it on every turn:

[Long code sample left out. It is on the page.]

#### On a server (many users)

On a web server, the conversation id comes from your request (a thread/conversation row in your DB), not a local variable — read it per request and pass it on the turn's root, exactly as above. If your turn handler only uses a wrapped client and opens no root of its own, bind identity with `identify()` instead:

```python
client = neatlogs.wrap(OpenAI())

@app.post("/chat")
def chat(req):
    with neatlogs.identify(session_id=req.conversation_id, end_user_id=str(req.user.id)):
        return client.chat.completions.create(...)   # the LLM root inherits both
```

#### What you'll see in the dashboard

A session timeline showing all conversation turns in order. Each turn is an individual trace. With the decorated turn above, the `chatbot_turn` `WORKFLOW` span is the root and the `LLM` work nests under it; in the `identify()` server example, the parentless `LLM` span is the root. Because the turns share a `session_id`, the dashboard groups them under one session view, attributed to one end-user.

---

## Custom Orchestration

https://docs.neatlogs.com/guides/custom-orchestration

Instrument a pure Python agent without a framework using @span, trace(), and custom tool attributes.

This guide shows how to instrument a custom Python agent that doesn't use a framework for tool dispatch. Framework tools are auto-instrumented; custom tools need explicit spans and attributes.

#### Setup

```python
import os
import neatlogs

neatlogs.init(
    api_key=os.environ["NEATLOGS_API_KEY"],
    workflow_name="research-agent",
)

from openai import OpenAI

# wrap() patches this specific client; every call it makes is traced.
client = neatlogs.wrap(OpenAI())
```

#### Framework Tools vs. Custom Tools

If you use LangChain or LangGraph, pass the Neatlogs callback handler at the chain/graph invocation. Tool calls inside that callback run are captured without another Neatlogs span around each tool:

```python
from langchain_core.tools import tool

@tool
def lookup_order(order_id: str) -> str:
    """Look up order status by order ID."""
    ...

handler = neatlogs.langchain_handler()
result = chain.invoke(input, config={"callbacks": [handler]})
```

For a custom Python function not wrapped by a framework, use `@neatlogs.span(kind="TOOL")`. The decorator records its arguments as `input.value` and return value as `output.value`. When called without an active trace, current Python and TypeScript SDKs add one workflow parent automatically; when called inside an existing trace, the tool remains a normal child:

```python
@neatlogs.span(kind="TOOL", tool_name="web_search", description="Search the web for recent articles")
def web_search(query: str) -> list:
    # Your search implementation
    return [{"title": "Result", "snippet": "..."}]
```

When using `with neatlogs.trace()` for inline tool logic, the span has no function wrapper. Set `neatlogs.tool.*` attributes and `output.value` yourself:

[Long code sample left out. It is on the page.]

#### Define the Agent

Use `@neatlogs.span(kind="AGENT")` on the reasoning loop. Place both `compile()` calls and the LLM call **inside** `with neatlogs.trace(kind="LLM", ...)` so the template, compiled values, and LLM response are all captured on the same span:

[Long code sample left out. It is on the page.]

#### Define the Workflow

Wrap the entry point with `@neatlogs.span(kind="WORKFLOW")`:

```python
@neatlogs.span(kind="WORKFLOW", name="research_workflow")
def run(question: str) -> str:
    return research_agent(question)
```

#### Run It

```python
result = run("What are the latest advances in transformer architectures?")
print(result)

neatlogs.flush()
neatlogs.shutdown()
```

#### What You'll See in the Dashboard

A `WORKFLOW` span containing:

- `AGENT` span for `research_agent`
  - `LLM` spans for each reasoning step: prompt template, compiled variables, token counts
  - `TOOL` spans for `web_search`: `neatlogs.tool.name`, `neatlogs.tool.description`, `input.value` (arguments), `output.value` (return value)

---

## llms.txt File

https://docs.neatlogs.com/guides/llms-txt

Machine-readable index, scoped context bundles, and per-page Markdown endpoints for AI coding agents.

[`/llms.txt`](https://docs.neatlogs.com/llms.txt) is a public index for AI coding agents and developers. An agent loads it whole to decide where to go next.

The file opens with a short briefing for agents. It says which interface to use, how to start and how to get help. After the briefing it lists every hand-written docs page with a link to its Markdown version. It also links the context bundles below and [Neatlogs Agent Skills](https://github.com/neatlogs/skills).

### How the files are split

The generated reference pages are too long for one file. They sit in three more files, and the root file links each one:

| File | What it lists |
| - | - |
| [`/api-reference/llms.txt`](https://docs.neatlogs.com/api-reference/llms.txt) | Public API endpoint pages, part 1. |
| [`/api-reference/llms-2.txt`](https://docs.neatlogs.com/api-reference/llms-2.txt) | Public API endpoint pages, part 2. |
| [`/cli/llms.txt`](https://docs.neatlogs.com/cli/llms.txt) | CLI command pages. |

Every page link in these files ends in `.md`, so an agent gets plain Markdown. Together with the root file, they cover every docs page in the [sitemap](https://docs.neatlogs.com/sitemap.xml).

### Scoped context bundles

Instead of downloading megabytes of generated REST schemas into an agent's context window, load only the bundle that matches your task:

| Endpoint | Best for | What it contains |
| - | - | - |
| [`/llms.txt`](https://docs.neatlogs.com/llms.txt) | Discovery and routing | Agent briefing, all hand-written pages, the bundles below, Agent Skills, and links to the API and CLI page lists. |
| [`/llms-app.txt`](https://docs.neatlogs.com/llms-app.txt) | Product workflows and concepts | Complete product guides (`/docs/**` and `/guides/**`): traces, detections, incidents, evals, experiments (beta), collaboration, and workspace settings. |
| [`/llms-sdk.txt`](https://docs.neatlogs.com/llms-sdk.txt) | Instrumenting an application | Python, TypeScript, Go, and Browser SDKs, HTTP/OTLP ingest, SDK Doctor, PII redaction, and framework integrations. |
| [`/llms-cli-mcp.txt`](https://docs.neatlogs.com/llms-cli-mcp.txt) | Terminal, CI, and MCP setup | Standalone `neatlogs-cli` guides, MCP servers and tool contracts, Agent Skills, and Public API authentication, errors, and availability. |
| [`/llms-full.txt`](https://docs.neatlogs.com/llms-full.txt) | Broad single-file context | Curated full prose bundle across all guides, SDKs, integrations, and CLI/API overviews (excludes verbose per-endpoint OpenAPI schema tables). |

### Per-page Markdown and targeted search

- **Any single page as Markdown:** Append `.md` to any documentation URL (for example, `https://docs.neatlogs.com/docs/experiments.md` or `https://docs.neatlogs.com/sdk/python.md`) to fetch clean Markdown with zero HTML chrome.
- **Targeted search API:** Query `GET https://docs.neatlogs.com/api/retrieve?q=<query>&section=<section>&limit=5` (where `section` is optional: `docs`, `guides`, `sdk`, `integrations`, `cli`, or `api`). Each result includes a direct `markdownUrl`.
- **Machine-readable API schema:** Download [`/openapi/public-api.json`](https://docs.neatlogs.com/openapi/public-api.json) for exact Public API request and response schemas.

### Using Agent Skills

Choose the skill that matches your goal from [Agent Skills](https://docs.neatlogs.com/integrations/skills):

- `neatlogs-py`, `neatlogs-ts`, `neatlogs-go`, or `neatlogs-ingest` to **send telemetry** from your application.
- `neatlogs-public-api-cli` to **read traces and operate a cloud project** via the Public API or standalone `neatlogs-cli`.
- `neatlogs-local-testing` to **run Experiments (beta)** A/B tests against your agent locally.

---

## Long Running Sessions Integration

https://docs.neatlogs.com/guides/long-running-sessions

Follow a Cursor cloud agent run from an incident until it opens a pull request.

When you send an incident fix to a cloud agent, the agent works on its own for minutes. Neatlogs tracks the run for you. You see its status, branch, pull request link, duration, and any error on the incident.

Cursor is the cloud agent you can use today. Claude Code and Codex appear in the same menu with a **Coming soon** label and cannot be selected yet.

### Connect Cursor

1. Open **Settings → Account → Coding agents** and choose **Cursor**.
2. Paste your Cursor User API Key and connect.
3. Make sure the repository you want to fix is authorized in Cursor for GitHub push and pull request creation.

The key is personal to your account. Repository access is configured through GitHub.

### Start a run

1. Open an incident and finish an investigation. The cloud agent option stays off until the investigation is complete.
2. Open the **Fix in** menu and choose **Cursor** under **Cloud Agent**.
3. In **Send to Cursor Background Agent**, select a repository, set an optional branch (the default branch is used when empty), and pick a model: **GPT-5**, **Claude Sonnet 4.5**, or **GPT-5 Codex**.
4. Review the prompt. It holds the incident context and you can edit it.
5. Select **Dispatch**.

If Cursor is not connected, the dialog links you to **Settings → Account → Coding agents**.

### Follow the run

Runs appear in the **Cloud agent runs** section of the incident. An active run opens by default.

Each run shows:

| Data | Description |
| - | - |
| **Status** | `pending`, `running`, `succeeded`, `failed`, or `cancelled` |
| **Branch** | The branch where the agent made changes |
| **Pull request** | A link once the agent opens one |
| **Model** | The model you chose |
| **Duration** | Time from start to finish |
| **Error** | The failure message when a run fails |
| **Timeline** | Run started, branch created, pull request opened, and run finished |

Neatlogs polls Cursor and keeps these fields current.

### What to do next

- **Succeeded:** open the pull request and review it. Merge it as you would any change, then verify the fix with new traces. See [Verify a fix](https://docs.neatlogs.com/docs/incidents/verify-a-fix).
- **Failed:** read the error. Check that your Cursor key is valid and that the repository is authorized in Cursor, then dispatch again.
- **Cancelled:** the run was stopped. Start a new run if the fix is still needed.

For a local editor instead of a cloud run, choose an app under **Open in** in the same **Fix in** menu. See [Review and hand off a fix](https://docs.neatlogs.com/docs/incidents/hand-off-a-fix).

---

## MCP Integration

https://docs.neatlogs.com/guides/mcp-integration

Connect with user OAuth, discover permitted NeatLogs actions, and distinguish user MCP from legacy project-key tools.

User-scoped MCP lets an AI client discover and use NeatLogs operations as the signed-in person. Current organization/project roles, OAuth scopes, enabled capabilities and limits still apply to every action. Signing in does not grant additional roles.

> **Note:** This guide covers native remote setup once it is enabled and qualified in your deployment. Use the connection instructions shown by **Home → Connect MCP** for your deployment. Until that flow is enabled and qualified, follow its existing proxy instructions. The native clients covered here are Codex, Claude Code, Cursor, current VS Code, Gemini CLI and the current Devin Local generation of Windsurf. Each still requires live acceptance on the deployed regional endpoint; legacy Windsurf/Cascade requires an upgrade for this native flow.

### User OAuth connection

For ordinary work, connect your AI client directly to the regional `/mcp/user` endpoint, approve access in your browser, then choose an accessible organization or project. You do not need to install the NeatLogs CLI, create an OAuth application, find your user ID or paste a project API key.

Your AI client manages its OAuth credentials and refresh. Existing roles, scopes, confirmations, feature availability and limits still control every action. Credential-producing actions use the optional local custody companion described below.

#### Get the correct connection instructions

Open **Home → Connect MCP**. Copy the server URL and commands supplied there. The URL identifies the deployment and region; use it for an EU or dedicated deployment instead of guessing a host.

The examples below use the US endpoint. Replace it with your setup's URL when different. The new connection is named `neatlogs-remote`, separate from an existing legacy `neatlogs` or proxy `neatlogs-user` entry. Inspect existing connections before adding the same name: a client may replace its configuration, including tool restrictions and approval settings.

#### Codex

Use a current Codex release with CIMD support. If sign-in reports `Dynamic client registration not supported`, update your Codex installation and retry. No NeatLogs CLI installation is required for this connection.

Run in your terminal and complete browser consent when prompted:

```bash
codex mcp add neatlogs-remote --url https://ingest.neatlogs.com/mcp/user
```

Codex can start OAuth during `mcp add`. Only if sign-in did not complete, run:

```bash
codex mcp login neatlogs-remote
```

Then inspect the connection and open Codex:

```bash
codex mcp list
codex
```

Inside Codex, `/mcp` shows the active connection. On later days, open Codex normally; reconnect or sign in again when required. Source: [Codex MCP documentation](https://learn.chatgpt.com/docs/extend/mcp).

#### Claude Code

Run in an interactive terminal:

```bash
claude mcp add --transport http --scope user neatlogs-remote https://ingest.neatlogs.com/mcp/user
claude mcp login neatlogs-remote
claude mcp list
claude
```

Approve access in the browser. You can also authenticate from `/mcp` inside Claude Code. If a coding agent cannot complete interactive sign-in, the user performs that step in their own terminal. `--scope user` saves the client configuration across projects on this machine; it does not change NeatLogs account roles. Source: [Claude Code MCP documentation](https://code.claude.com/docs/en/mcp).

#### Cursor

Merge into `~/.cursor/mcp.json` (personal) or `.cursor/mcp.json` (project):

```json
{"mcpServers":{"neatlogs-remote":{"url":"https://ingest.neatlogs.com/mcp/user","auth":{"CLIENT_ID":"neatlogs-native/v1/cursor","scopes":["context:read","observability:read","offline_access"]}}}}
```

Open Customize → MCPs, enable the server and sign in. The public client ID is not a credential. Cursor uses `http://localhost:8787/callback` on desktop and `https://www.cursor.com/agents/mcp/oauth/callback` on web. No fabricated `cursor mcp add` command is needed. Source: [Cursor MCP documentation](https://cursor.com/docs/mcp).

#### Windsurf / current Devin Local

The current Windsurf documentation redirects to Devin Local. Merge into `~/.config/devin/mcp_config.json` (personal; Windows: `%APPDATA%\devin\mcp_config.json`) or `.devin/mcp_config.json` (project):

```json
{"mcpServers":{"neatlogs-remote":{"url":"https://ingest.neatlogs.com/mcp/user","transport":"http","oauthClientId":"neatlogs-native/v1/windsurf","oauthScopes":["context:read","observability:read","offline_access"]}}}
```

Open Customize → MCPs → Authenticate. The current local harness uses an ephemeral `http://127.0.0.1:PORT/callback` receiver. For **Devin CLI**, the equivalent commands are:

```bash
devin mcp add --scope user neatlogs-remote https://ingest.neatlogs.com/mcp/user --oauth-client-id neatlogs-native/v1/windsurf --scopes context:read,observability:read,offline_access
devin mcp login neatlogs-remote
devin mcp list
devin
```

These commands require Devin CLI; do not run them as a `windsurf` command. Legacy Cascade's `serverUrl` format and DCR-only flow are not this supported generation: upgrade to current Devin Local rather than installing a mandatory bridge or copying a bearer token. Sources: [current Devin Local customization](https://docs.devin.ai/desktop/devin-local/customizations), [pre-registered OAuth clients](https://docs.devin.ai/cli/extensibility/mcp/configuration), [command reference](https://docs.devin.ai/cli/reference/commands).

#### VS Code / GitHub Copilot

Use a current VS Code with `oauth.clientId` support (documented in 1.123). Merge into `.vscode/mcp.json`, or use **MCP: Open User Configuration** for personal configuration:

```json
{"servers":{"neatlogs-remote":{"type":"http","url":"https://ingest.neatlogs.com/mcp/user","oauth":{"clientId":"neatlogs-native/v1/vscode"}}}}
```

Run **MCP: List Servers**, start/trust NeatLogs, sign in and enable its tools in Copilot agent chat. URL-only Add Server is insufficient for this pre-registered client. No client secret is required. Use the desktop flow. Browser-only VS Code requires separate regional OAuth and CORS qualification; the native URL-handler fallback is not a claim of browser-hosted support. Sources: [configuration reference](https://code.visualstudio.com/docs/agents/reference/mcp-configuration), [static client support](https://code.visualstudio.com/updates/v1_123), [OAuth callback implementation](https://github.com/microsoft/vscode/blob/main/src/vs/base/common/oauth.ts).

#### Gemini CLI

Merge into `~/.gemini/settings.json` (personal) or `.gemini/settings.json` (project):

```json
{"mcpServers":{"neatlogs-remote":{"httpUrl":"https://ingest.neatlogs.com/mcp/user","oauth":{"enabled":true,"clientId":"neatlogs-native/v1/gemini-cli","scopes":["context:read","observability:read","offline_access"]}}}}
```

Then run:

```bash
gemini mcp list
gemini
```

Inside Gemini:

```text
/mcp auth neatlogs-remote
/mcp list
```

The CLI add command alone does not configure this pre-registered client ID; use the manual configuration rather than inventing an OAuth flag. Endpoint discovery remains enabled. Do not set an explicit `issuer` requiring an `iss` response that NeatLogs does not advertise. The callback is `http://localhost:PORT/oauth/callback`. Source: [Gemini CLI OAuth documentation](https://geminicli.com/docs/tools/mcp-server/).

The examples with explicit scope lists request a read-oriented starting grant. VS Code discovers the resource scopes and can request write scopes when the configured ceiling permits them; inspect the browser consent screen before approval. **Home → Connect MCP** supplies the current approved scopes for other permitted actions. A public OAuth client ID is not a secret or a user identity. All six native remote clients use browser authorization with S256 PKCE; the existing CLI device flow remains separate.

##### Manual setup for Codex and Claude Code

Codex can merge this into `~/.codex/config.toml`, then run `codex mcp login neatlogs-remote` if needed:

```toml
[mcp_servers.neatlogs-remote]
url = "https://ingest.neatlogs.com/mcp/user"
```

Claude Code can merge this into project `.mcp.json`, accept the project-server trust prompt and sign in through `/mcp`:

```json
{"mcpServers":{"neatlogs-remote":{"type":"http","url":"https://ingest.neatlogs.com/mcp/user"}}}
```

Keep other servers and existing tool approvals when merging a configuration. Use the URL and current scopes from setup for the selected deployment.

#### Verify identity, context and one operation

Ask:

```text
Use NeatLogs to list my projects, then ask which project to use.
```

This first check uses `context:read`. If the grant also includes `observability:read`, select a project and ask for its failed traces from the last 24 hours.

The agent discovers an action, reads its descriptor, prepares it and uses the declared execution tool. The descriptor supplies required inputs, scopes, permissions, limits, confirmation and recovery. A successful read should match the equivalent native Public API/CLI request. Copying commands or marking a Home step done does not verify a connection.

#### Optional local secret custody

For credential-producing actions, choose your client in **Home → Connect MCP**, then open **Advanced → View local companion setup**. When a compatible published companion version is configured, it supplies a version-pinned `npx` command, approved companion client ID, endpoint, issuer and consent scopes. Production uses a qualified stable published pin such as `neatlogs-cli@0.2.2`. After the updated backend is serving, a missing pin or prerelease candidate leaves the companion unavailable; native remote MCP remains available. Follow the availability message instead of using a developer test package. Package publication alone does not qualify a deployment. Node.js 22 or 24 is needed for this companion path. The remote client and companion have separate OAuth bindings.

Run the supplied companion sign-in command, then its Codex or Claude Code add command. The client launches `neatlogs mcp proxy` as a local child process. The proxy keeps wrapped-secret results outside the model and returns an invocation or local receipt ID.

Copy the supplied reveal command, replace `INVOCATION_ID` with that receipt ID and run it yourself in a local terminal. Never paste the revealed secret, access token or refresh token into a conversation or configuration. A browser chat cannot launch a companion on your computer. See the [optional companion reference](https://docs.neatlogs.com/cli/user-mcp) for commands and credential-vault behavior.

#### Disconnect and revoke access

For Codex:

```bash
codex mcp logout neatlogs-remote
codex mcp remove neatlogs-remote
```

The inspected Codex CLI version removes local OAuth credentials during logout; it does not call the NeatLogs revocation endpoint. Removing configuration also does not prove server-side revocation. If immediate server revocation is required, arrange it with the authorized operator before discarding the credentials. This rollout does not add an account-level remote-grant revoke screen.

For Claude Code:

```bash
claude mcp logout neatlogs-remote
claude mcp remove neatlogs-remote --scope user
```

Claude Code documents issuer revocation during logout. Verify that outcome for the deployed regional endpoint before treating access as revoked.

For the optional companion, use the supplied `npx ... mcp logout` command with the same endpoint, issuer and companion client ID used for sign-in. A server/network failure retains the local credential and reports an error. Companion logout cannot revoke a separate remote client's grant; ordinary CLI `auth logout` also manages a different credential binding.

Signing out does not cancel accepted jobs, delete saved results or roll back completed actions. Inspect accepted work through its declared lifecycle.

### How CLI, Public API and MCP connect

```text
Person/script → CLI → Public REST API ──────────────────┐
                                                       ├→ Registered policies/handlers → Feature services
AI host → remote HTTP / optional local proxy → /mcp/user → Executor ───────┘                              ↓
                                                                         Databases, queues, workers

Backend operation definitions → live catalog → CLI discovery / MCP search and describe
```

The CLI is a terminal interface for explicit commands and scripts. MCP is a protocol through which an AI host discovers and calls tools. The CLI package includes an optional MCP bridge, `neatlogs mcp proxy`, for local custody. Ordinary remote connections go directly from the AI host to `/mcp/user`. Both interfaces reuse registered product behavior; MCP dispatches internally instead of making an HTTP loopback request.

The [user MCP catalog reference](https://docs.neatlogs.com/integrations/user-mcp) explains discovery, credential exclusions, execution and recovery. Public API/CLI and MCP share contracts, while authentication, transport, secret custody and applicable limits can differ. The action list is deployment- and credential-dependent; discovery is not execution permission.

### Activity and recovery

Applicable canonical operation attempts are recorded in access auditing with actor, operation, context, request ID and outcome. Feature and credential lifecycle audits record their own events. Audit visibility still requires its normal entitlement and role. This is not a complete transcript of your conversation, every metadata lookup or every rejected pre-authentication request.

Short-lived invocation state supports coordination and recovery; it is separate from durable activity auditing. After a lost response, inspect the original invocation or use its declared durable recovery path. Do not create a new mutation or job merely because a client timed out. A cancellation request does not prove that accepted work rolled back.

An explicit pre-preparation capacity rejection can be resumed after normal expiry. Do not clear accounting/receipt ledgers, change identities or switch projects to bypass a limit. Large results use the declared complete-result/chunk protocol, not silent truncation.

### Legacy project-key MCP

The remaining sections document the existing `/mcp` project-key connection and its named tools. Keep an existing legacy configuration if you still use that interface. It is separate from `/mcp/user`; adding OAuth support does not silently migrate project-key configurations. The legacy wizard below is not the user-OAuth setup flow.

The Model Context Protocol (MCP) is a standard that allows AI agents and IDEs to interact with external systems through a unified tool interface. Neatlogs exposes an MCP server that lets coding agents and IDE plugins access observability data, search traces, author detections, and work on the fixes behind incidents directly from an agent workflow.

[Neatlogs MCP integration](https://www.youtube.com/embed/tzdAsQqXeq4)

---

#### What You Can Do

With Neatlogs MCP, your agents can:

- **Search production traces** - Free-text query with filters for workflow, framework, model, detection, duration, token count, errored spans, and cost
- **Get full trace context** - Fetch a trace's spans with inputs, outputs, code locations, detections, and evaluations
- **Read analytics** - Pull dashboard KPIs, cost, errors, latency, and tool breakdowns for a time window
- **List detections** - See which detections (Hallucination, Jailbreak, Task Failure, …) the project runs
- **Track detection trends** - Analyze hourly/daily/weekly occurrence rates
- **Author detections** - Dry-run a regex or conditional rule, then create the detection with a 14-day backfill
- **Read fixes** - List the fixes behind incidents, with root cause, evidence, and recommended actions
- **Manage fixes** - Accept, dismiss, update status, and edit fix fields
- **Review fix history** - List, fetch, and restore saved content versions
- **Log agent work** - Push traces back to Neatlogs from your agent's execution
- **Investigate** - Reload the investigation trail that produced a fix

> **Note:** In the dashboard, fixes appear with their incidents on the **Incidents** page. The MCP tools that work with them keep legacy names: the `triage_` prefix, `triage_id` parameters, and "fix" in descriptions and errors.

---

#### Getting Started

##### Step 1: Get Your API Key

Each Neatlogs project has its own API key. Open **Settings → Project → API keys** in the dashboard with the project selected, and copy its key.

> **Warning:** A project API key reads your project's data, and through MCP it can also log traces, create detections, and update fixes. Treat it like a password and never commit it to version control. Store it in environment variables or a secrets manager.

##### Step 2: Connect Your Agent or IDE

The fastest path is the wizard, which wires the MCP server into Claude Code or Cursor for you:

```bash
npx @neatlogs/wizard@latest mcp
```

It prompts for the project API key. For an EU project, add `--region eu`.

To connect manually, add a `neatlogs` entry to your client's MCP config (`.mcp.json` for Claude Code, `.cursor/mcp.json` for Cursor). The config file reads the key from an environment variable, so the key never goes into the file. Open a terminal at the root of your project. Set the variable there, then start your client from the same terminal:

###### Claude Code

```bash
export NEATLOGS_MCP_AUTH="YOUR_API_KEY"
claude
```

```json title=".mcp.json"
{
  "mcpServers": {
    "neatlogs": {
      "type": "http",
      "url": "https://ingest.neatlogs.com/mcp",
      "headers": {
        "Authorization": "Bearer ${NEATLOGS_MCP_AUTH}"
      }
    }
  }
}
```

###### Cursor

Quit Cursor first. If it is already open, it does not see the new variable.

```bash
export NEATLOGS_MCP_AUTH="YOUR_API_KEY"
cursor .
```

```json title=".cursor/mcp.json"
{
  "mcpServers": {
    "neatlogs": {
      "type": "http",
      "url": "https://ingest.neatlogs.com/mcp",
      "headers": {
        "Authorization": "Bearer ${env:NEATLOGS_MCP_AUTH}"
      }
    }
  }
}
```

> **Note:**
>
> - **Set the key for one project only.** Each key belongs to one project. Do not export it in a shell profile such as `~/.zshrc`. To load the key when you enter the project folder, you can use [direnv](https://direnv.net). Put the `export` line in an `.envrc` file and add that file to `.gitignore`.
> - **Do not use `NEATLOGS_API_KEY` for this.** The neatlogs CLI reads that name and uses it instead of your saved sign-in.
> - **You can choose another name, but do not end it in `_KEY`, `_TOKEN` or `_SECRET`.** Some Cursor versions on macOS and Linux do not pass those variables to MCP servers.

> **Warning:** Never commit a project API key. The wizard writes the key itself into `.mcp.json` or `.cursor/mcp.json`. Before you commit either file, replace the key with the environment variable shown for your client.

The MCP server lives at `/mcp` on the **same host as your SDK endpoint**: `https://ingest.neatlogs.com/mcp` in the US region, `https://eu.ingest.neatlogs.com/mcp` in the EU region, or your dedicated deployment's ingest host.

**Authentication:** Include the key in either header:

- `Authorization: Bearer <your-api-key>` (preferred — what most MCP clients send)
- `x-api-key: <your-api-key>` (legacy, still accepted)

##### Step 3: Verify and Start Using Tools

Restart your editor and the Neatlogs tools appear in your agent's tool list. If you connected manually, start it again from the terminal where you set the key. An editor opened from the Dock, Spotlight or the Start menu does not see that variable. Ask the agent to call `ping` to verify the connection, and `whoami` to confirm which project the session is bound to. From there it can call any tool — for example, search traces for a specific error.

---

#### Connection Methods

##### HTTP Streamable (Recommended)

**Best for:** Claude Code, Cursor, agents, IDE plugins

Stateful sessions that you can reuse for multiple requests. The first `initialize` request creates a session; the server returns its id in the `mcp-session-id` response header.

```
POST https://ingest.neatlogs.com/mcp
Authorization: Bearer <your-api-key>
Content-Type: application/json
Accept: application/json, text/event-stream

{
  "jsonrpc": "2.0",
  "id": 1,
  "method": "initialize",
  "params": {
    "protocolVersion": "2024-11-05",
    "capabilities": {},
    "clientInfo": { "name": "my-agent", "version": "1.0" }
  }
}
```

Then call tools on the session, passing the id back in the `mcp-session-id` header:

[Long code sample left out. It is on the page.]

**Features:**

- Stateful sessions (reuse connections)
- Include `mcp-session-id` header to resume
- GET, POST, DELETE supported
- POST bodies must be `Content-Type: application/json`, up to 1 MB
- Tool calls count toward the project's [rate limit](https://docs.neatlogs.com/guides/mcp-integration#rate-limiting)
- Best for agents and IDEs

##### SSE Streaming (Legacy)

**Best for:** Legacy clients that don't speak streamable HTTP

Event-based streaming with persistent connections.

```
GET https://ingest.neatlogs.com/mcp/sse
Authorization: Bearer <your-api-key>

# Connection opens, receives events
# Then POST messages to:
POST https://ingest.neatlogs.com/mcp/messages?sessionId=<session-id>
```

**Features:**

- Server-sent events (SSE)
- Keep connection alive for streaming
- The GET stream is not rate-limited (won't break long-lived connections); tool calls posted to `/mcp/messages` are

---

#### Authentication Patterns

##### Bearer Token (Standard)

```
Authorization: Bearer <your-project-api-key>
```

Preferred by MCP clients. Works with any integration.

##### Legacy Header (x-api-key)

```
x-api-key: <your-project-api-key>
```

Older integrations. Still supported for backward compatibility.

##### Scope

API keys are unique per project. Each key grants access to one project only - the session sees only that project's traces, detections, and fixes.

##### Service accounts

An organization service-account token (`nlsa_` prefix) can also open a session. Send the target project in an `x-project-id` header. These sessions expose only read tools, each checked against the account's permissions and scopes. See the [MCP Tools Reference](https://docs.neatlogs.com/integrations/mcp-tools#service-account-sessions).

---

#### Session Management

##### Creating a Session

The `initialize` request creates a new session:

```
POST https://ingest.neatlogs.com/mcp
Authorization: Bearer <your-api-key>
```

The server returns the session id in the `mcp-session-id` response header. Store this for subsequent calls.

##### Resuming a Session

Reuse an existing session by including the header:

```
POST https://ingest.neatlogs.com/mcp
Authorization: Bearer <your-api-key>
mcp-session-id: a1b2c3d4-e5f6-7890-abcd-ef1234567890
```

Same session, same tools advertised, same context. Sessions are bound to the project and key that created them - reusing a session id with a different key returns `403`.

##### Cleaning Up

Send DELETE to tear down a session:

```
DELETE https://ingest.neatlogs.com/mcp
Authorization: Bearer <your-api-key>
mcp-session-id: a1b2c3d4-e5f6-7890-abcd-ef1234567890
```

Sessions also close when the underlying connection closes or after 10 minutes without requests. If a session id stops resolving (`404 Session not found`), initialize a new one.

##### Capacity

Neatlogs caps concurrent sessions at 128 per project and 256 per organization. Beyond that, new sessions get `429` with a `Retry-After` header. Reuse sessions instead of opening one per request.

---

#### Rate Limiting

- **Limit:** 60 tool calls per 60 seconds per project by default
- **Shared by:** every session and key for the project
- **Counts:** `tools/call` requests, except `ping`
- **Doesn't count:** `initialize`, `tools/list`, session teardown, and GET/SSE streams
- **Response:** `429` with code `MCP_TOOL_CALL_RATE_LIMITED`, `retryAfterSeconds`, and a `Retry-After` header. Responses also carry `RateLimit-Limit`, `RateLimit-Remaining`, and `RateLimit-Reset` headers.

Retry after the indicated delay, with backoff. Each tool call has a 15-second time limit.

---

#### Tool Overview

The default project-key catalog includes the 26 tools below. Deployments and authentication scope can change which tools are available; use the authenticated session's `tools/list` as the source of truth.

| Tool | Purpose | Use Case |
| - | - | - |
| **ping** | Health check | Verify connection |
| **whoami** | Get project ID | Confirm authentication |
| **search_traces** | Keyword or semantic search | Find errors, slow or expensive traces |
| **get_trace_context** | Fetch a trace's spans and metrics | View execution details |
| **get_trace_evaluations** | Read evaluation answers and judge runs | Check how a run was scored |
| **log_trace** | Push traces | Agent reports its work |
| **get_project_analytics** | Dashboard aggregates | KPIs, cost, errors for a window |
| **list_detections** | List detections | See what's being monitored |
| **get_detection_trend** | Trend analysis | Track detection frequency |
| **get_detection_status** | Detection state | Check activation and backfill |
| **get_detection_capabilities** | Detection engines and schemas | Plan a new detection |
| **list_detection_groups** | List detection groups | Pick a `group_id` |
| **create_detection_group** | Create a group | When no group fits |
| **preview_detection** | Dry-run a rule | Check matches before creating |
| **create_detection** | Create a detection | Start monitoring with a 14-day backfill |
| **triage_list** | List fixes | See open work |
| **triage_get** | Fix details | Review root cause + action |
| **triage_get_investigation** | Investigation context | Read investigation thread |
| **triage_list_steps** | Investigation steps | See agent's analysis steps |
| **triage_list_versions** | List fix versions | Browse saved content versions |
| **triage_get_version** | Fetch fix version | Read one version snapshot by number |
| **triage_restore_version** | Restore fix version | Roll content back to an older version |
| **triage_accept** | Accept fix | Move a draft onto the board |
| **triage_dismiss** | Dismiss fix | Archive a false positive |
| **triage_update_status** | Change status | Move across `in_progress` / `resolved` / `archived` |
| **triage_update** | Edit fix fields | Update title, severity, label, content |

See the [MCP Tools Reference](https://docs.neatlogs.com/integrations/mcp-tools) for detailed schemas and examples.

---

#### Common Workflows

##### Workflow 1: Agent Debugging Its Own Output

```
1. Agent completes a task
2. Calls log_trace() to push execution trace
3. Calls search_traces(query: "timeout", min_duration: 5000) to find similar slow traces
4. Calls get_trace_context(trace_id) to compare
5. Uses context to improve next attempt
```

##### Workflow 2: IDE Plugin Finding Root Causes

```
1. Developer sees error in IDE
2. Plugin calls search_traces(query: error_message)
3. Fetches matching production traces
4. Shows top detections via list_detections()
5. Links to the matching incident in Neatlogs
```

##### Workflow 3: Agent Working on a Fix

```
1. Agent calls triage_list(status: "draft") and finds five drafts
2. Calls triage_get(triage_id) to review root cause
3. Asks the user for their team email, then calls triage_accept(triage_id, user_email)
4. Calls triage_update_status(triage_id, user_email, "in_progress") and implements the change
5. After deployment, calls triage_update_status(triage_id, user_email, "resolved", resolution_note)
```

##### Workflow 4: Monitoring Regressions

```
1. Agent calls list_detections()
2. Picks a detection to watch, e.g. "Hallucination"
3. Calls get_detection_trend(detection_name: "hallucination", period: "7d", granularity: "day")
4. If trending up, digs into matching traces via search_traces(detection_name: "hallucination")
```

##### Workflow 5: Creating a Detection

```
1. Agent calls list_detection_groups() and picks a group_id (or create_detection_group)
2. Calls preview_detection(type: "regex", config: { output_pattern: "payment failed" })
3. If total_count > 0, calls create_detection(display_name, group_id, type, config)
4. Calls get_detection_status(detection_id) to follow the 14-day backfill
```

---

#### Error Handling

##### Authentication Errors

| Status | Reason | Fix |
| - | - | - |
| 401 | Missing API key | Include the Authorization header |
| 401 | Invalid API key | Check the key against **Settings → Project → API keys** |
| 403 | Session belongs to a different project or key | Use the key that created the session, or initialize a new one |

##### Validation Errors

| Status | Reason | Fix |
| - | - | - |
| 400 | Missing `mcp-session-id` on DELETE | Include the session header |
| 404 | Unknown session id | Initialize a new session |
| 415 | POST without `Content-Type: application/json` | Send JSON with that content type |

##### Server Errors

| Status | Reason | Fix |
| - | - | - |
| 429 | Tool-call rate limit or session capacity exceeded | Wait for `Retry-After`, then retry |
| 503 | Server draining or capacity temporarily unavailable | Retry after `Retry-After` |
| 500 | Internal server error | Retry with backoff; contact support if persistent |

Transport errors return JSON with an `error` field. A tool that fails returns a normal result with `isError: true` and an `errorCode` such as `invalid_argument`, `not_found`, or `not_enabled`; see [Errors](https://docs.neatlogs.com/integrations/mcp-tools#errors). Calling a tool that isn't enabled returns a JSON-RPC error - disabled tools are never advertised in `tools/list`, so a well-behaved client won't hit this.

---

#### Best Practices

> **Note:** **Do's:**
>
> - Store API keys securely (env vars, secrets manager)
> - Reuse sessions when making multiple calls
> - Verify the connection with `ping` / `whoami` before relying on it
> - Set reasonable client timeouts (15-30 seconds)
> - Ask the user before calling write tools, which record their email as the actor
> - Log tool calls for debugging

> **Warning:** **Don'ts:**
>
> - Hardcode API keys in code
> - Create a new session for each request
> - Assume a tool is available — check the advertised `tools/list` for the session
> - Make synchronous requests that block your workflow
> - Share API keys across teams (each key exposes its whole project)

---

#### Troubleshooting

##### "API key required"

Missing or malformed Authorization header. Ensure the header is present and the format is correct.

##### "Invalid API key"

Key doesn't match any project. Copy it again from **Settings → Project → API keys**, and check that the MCP URL matches the project's region.

If you connected manually, your client may not see the environment variable. It then sends the text `${NEATLOGS_MCP_AUTH}` or `${env:NEATLOGS_MCP_AUTH}` instead of the key. Quit the client, set the variable in a terminal, and start the client from that terminal.

##### "Too many requests"

The project's tool-call budget (60 per minute by default) is used up, across all of its sessions. Wait for `Retry-After` and reduce call frequency.

##### "Session not found" / "Unknown sessionId"

Session was torn down, expired after 10 idle minutes, or the connection closed. Initialize a new session (omit the `mcp-session-id` header on the next `initialize`).

##### "Session belongs to a different project"

The session was created with a different key. Create a new session with the key you're using now.

##### A tool or parameter returns `not_enabled`

Some advertised parameters, such as `fields` on `search_traces` and selective-context options on `get_trace_context`, are not enabled yet. Omit them.

##### A tool is missing from `tools/list`

Tools are enabled per deployment and authentication scope. Initialize an authenticated session and call `tools/list` to see the tools that session can use. Call `ping` to check connectivity. Refresh your client if it is pinned to an older tool list; the hosted `/mcp/health` endpoint is not a public, unauthenticated check.

---

#### Next Steps

- Read the [MCP Tools Reference](https://docs.neatlogs.com/integrations/mcp-tools) for detailed tool schemas
- Check [Span Kinds](https://docs.neatlogs.com/sdk/span-kinds) for MCP_TOOL documentation
- See [Long-Running Sessions](https://docs.neatlogs.com/guides/long-running-sessions) to follow a Cursor cloud agent run from an incident until it opens a pull request

---

## Multi-Agent LangGraph

https://docs.neatlogs.com/guides/multi-agent-langgraph

Instrument a LangGraph multi-agent workflow with Neatlogs.

**LangGraph** is a popular Python library for building agents as a graph of steps. A common pattern is a "supervisor" step that reads the user's request and routes it to the right specialist agent (e.g. a knowledge-base agent or an orders agent). This guide traces such a workflow so you can see which agent the supervisor chose and what each one did.

If you're new to spans and traces, start with [Your First Trace](https://docs.neatlogs.com/sdk/python#your-first-trace).

#### Setup

```python
import os
import neatlogs

neatlogs.init(
    api_key=os.environ["NEATLOGS_API_KEY"],
    workflow_name="customer-support",
)

from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, SystemMessage
from langgraph.graph import END, START, StateGraph

handler = neatlogs.langchain_handler()
```

#### Define State and Agents

[Long code sample left out. It is on the page.]

#### Build and Run the Graph

[Long code sample left out. It is on the page.]

This example is synchronous (`app.invoke`, `llm.invoke`), so the handler propagates to every node automatically. If you run the graph **async** (`app.ainvoke` / `astream`) on **Python 3.10**, nodes must accept and forward `config` so their LLM calls inherit the handler — see the [async note in the LangChain integration](https://docs.neatlogs.com/integrations/langchain#langgraph). On Python 3.11+ no change is needed.

#### What You'll See in the Dashboard

A `WORKFLOW` span containing:

- Spans for each graph node (`supervisor`, `knowledge_agent`, `orders_agent`)
- LLM spans for each provider call with prompt templates attached

---

## CrewAI Multi-Agent Crew

https://docs.neatlogs.com/guides/multi-framework

Instrument a CrewAI crew with per-agent prompt templates and per-task user prompts.

This guide shows how to instrument a CrewAI crew where agents and tasks are defined in separate files.

CrewAI manages LLM calls internally, so you cannot wrap them with `with neatlogs.trace(kind="LLM"):`. Neatlogs provides two helpers instead:

- `neatlogs.bind_templates(llm, system_tpl)`: attach a system prompt template to an LLM before passing it to an agent
- `neatlogs.register_crewai_task(task, user_tpl)`: associate a user prompt template with a task after creating it

#### Setup

```python
import os
import neatlogs

neatlogs.init(
    api_key=os.environ["NEATLOGS_API_KEY"],
    workflow_name="support-crew",
)

from crewai import Agent, Task, Crew, LLM
```

The crew itself is traced by wrapping it with `neatlogs.wrap(crew)` (shown in `main.py` below) — no `instrumentations=[...]` needed. `wrap()` captures agents, tasks, tools, and LLM calls.

#### agents.py: Bind System Prompts

Create a `SystemPromptTemplate` for each agent's system prompt, then pass it to `neatlogs.bind_templates(llm, system_tpl)`. Use the bound LLM when constructing the agent.

[Long code sample left out. It is on the page.]

#### tasks.py: Register User Prompts

After creating each `Task`, call `neatlogs.register_crewai_task(task, user_tpl)` to associate a `UserPromptTemplate` with it.

[Long code sample left out. It is on the page.]

#### main.py: Run the Workflow

Decorate the function that starts the workflow with `@neatlogs.span(kind="WORKFLOW")`. This can be the function that directly calls `crew.kickoff()`, or any function further up the call stack that represents the entry point:

[Long code sample left out. It is on the page.]

#### What You'll See in the Dashboard

A `WORKFLOW` span for `research_crew` containing:

- Agent spans for `researcher` and `writer` (captured automatically by `neatlogs.wrap(crew)`)
- LLM spans with system prompts from `bind_templates` and user prompts from `register_crewai_task`

#### Summary

| What | How |
| - | - |
| System prompt on an agent | `neatlogs.bind_templates(llm, system_tpl)`: pass bound LLM to `Agent(llm=...)` |
| User prompt on a task | `neatlogs.register_crewai_task(task, user_tpl)`: call after `Task(...)` |
| Workflow span | `@neatlogs.span(kind="WORKFLOW")` on the function that starts the workflow |

---

## RAG Pipeline

https://docs.neatlogs.com/guides/rag-pipeline

Instrument a retrieval-augmented generation pipeline with RETRIEVER, RERANKER, and LLM spans.

A **RAG pipeline** ("retrieval-augmented generation") answers a question in three steps: **retrieve** relevant documents, optionally **rerank** them to keep the best few, then ask the LLM to **generate** an answer using those documents. This guide adds a span to each step so the dashboard shows you what was retrieved, what was kept, and exactly what the model was given — the usual places a RAG answer goes wrong.

New to spans? Read [Your First Trace](https://docs.neatlogs.com/sdk/python#your-first-trace) first.

#### Setup

```python
import os
import json
import neatlogs

neatlogs.init(
    api_key=os.environ["NEATLOGS_API_KEY"],
    workflow_name="rag-api",
    instrumentations=["openai", "chromadb"],  # or your vector DB
)

# Import the LLM library AFTER init() so it's auto-instrumented.
from openai import OpenAI
```

#### The Pipeline

[Long code sample left out. It is on the page.]

#### What You'll See in the Dashboard

A single trace with a `CHAIN` span at the top, containing:

- `RETRIEVER` span: query, top_k, retrieved documents
- `RERANKER` span: input/output documents
- `LLM` span: prompt template, variables, token counts, response

If your vector DB is in the supported list (e.g., ChromaDB via `instrumentations=["chromadb"]`), the `RETRIEVER` span is created automatically. Remove the manual `trace()` block in `retrieve()`.

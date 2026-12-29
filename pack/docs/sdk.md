## SDK Overview

https://docs.neatlogs.com/sdk

Pick your platform and instrument your application in minutes.

The Neatlogs SDKs capture traces, spans, token usage, and logs from your LLM application. Initialize the SDK, then use the integration mechanism documented for your library: an explicit wrapper, callback handler, processor, hook, plugin, or (where Python documents it) an auto-instrumentation key.

### Pick your SDK

- [Python](https://docs.neatlogs.com/sdk/python): The primary SDK — auto-instrumentation, @span decorator, trace(), log capture, and the full init() reference.
- [TypeScript / Node.js](https://docs.neatlogs.com/sdk/typescript): Instrument Node.js backends and scripts with explicit wrappers, handlers, processors, hooks, and plugins.
- [Go](https://docs.neatlogs.com/sdk/go): Instrument Go LLM apps — wrap a Google Gemini client or open spans explicitly, on an isolated private OpenTelemetry provider.
- [Browser](https://docs.neatlogs.com/sdk/browser): Capture traces from browser applications.

> **Note:** Working without an SDK? Send traces directly over HTTP — see the [HTTP API reference](https://docs.neatlogs.com/sdk/http-injection) — or point any OpenTelemetry exporter at Neatlogs over [OTLP](https://docs.neatlogs.com/sdk/opentelemetry).

### Configuration

- [Sessions](https://docs.neatlogs.com/sdk/sessions): Group related traces into user or conversation sessions.
- [Tags](https://docs.neatlogs.com/sdk/tags): Label traces for filtering and analytics.
- [Workflow Name](https://docs.neatlogs.com/sdk/workflow-name): Name your pipelines for cleaner dashboards.
- [Multiple Workflows](https://docs.neatlogs.com/sdk/multiple-workflows): One process, many features — each its own distinct workflow.
- [Custom Attributes](https://docs.neatlogs.com/sdk/custom-attributes): Attach business context to spans and traces.
- [Prompt Templates](https://docs.neatlogs.com/sdk/prompt-templates): Track prompt template versions across traces.
- [PII Redaction](https://docs.neatlogs.com/sdk/pii-redaction): Scrub sensitive data before it leaves your app.
- [Flush and Shutdown](https://docs.neatlogs.com/sdk/lifecycle): Drain telemetry safely in scripts, servers, workers, streams, and tests.

### Concepts

- [Span Kinds](https://docs.neatlogs.com/sdk/span-kinds): The span taxonomy: LLM, tool, agent, retrieval, and more.

---

## Browser SDK

https://docs.neatlogs.com/sdk/browser

Send traces to Neatlogs directly from front-end web apps with the zero-dependency browser client.

The browser SDK (`neatlogs/browser`) is a tiny, zero-dependency client for sending traces straight from a web app. It has only `fetch`, so it bundles cleanly into front-end code. It POSTs plain JSON to the backend, which generates the trace and span IDs, builds the hierarchy from your nesting and infers cost from model + tokens.

> **Warning:** **Use a write key, not your project key.** Browser code is public, and a project key can read your traces as well as send them. Use your personal write key (`nlw_…`) instead: open **Settings → Project → API keys**, find the **HTTP ingest key** section, and select **Generate key** (or **Reveal key** to copy an existing one). It is ingest-only: it can send traces to `/v1/trace` but never read data. It is personal and works for any project in your organization, so pass the target project's **name** as `project`. If it leaks, select **Rotate key**.

### Install

```bash
npm install neatlogs
```

### Quick start

> **Note:** **EU projects:** add `endpoint: 'https://eu.ingest.neatlogs.com'` to `new Neatlogs({...})`. Use the base URL, without `/v1/trace`.

```typescript
import { Neatlogs } from 'neatlogs/browser';

const nl = new Neatlogs({
  apiKey: 'nlw_your_write_key',   // ingest-only write key
  project: 'my-web-app',          // your project NAME (required with a write key)
});

// One AI interaction → a one-span LLM trace
await nl.trackAI({
  name: 'chat',
  model: 'gpt-4o',
  input: 'What is the capital of France?',
  output: 'Paris.',
  tokens: { prompt: 12, completion: 3 },
});
```

That's the whole setup — the call renders as a trace in your dashboard. Telemetry never throws into your app: transport errors go to `onError` (default `console.warn`). Each call returns `{ ok, trace_id?, spans?, error? }`. The browser SDK does not send `HTTP` spans.

### Sending a nested trace

Pass a tree of spans via `children`; the backend wires up the parent/child hierarchy. The root node's `name` becomes the workflow name.

```typescript
await nl.trace({
  name: 'support-chat',
  children: [
    { name: 'retrieve', kind: 'RETRIEVER', query: userQuestion, documents: docs },
    { name: 'answer', model: 'gpt-4o', input: prompt, output: reply,
      tokens: { prompt: 240, completion: 60 } },
  ],
});
```

### Streaming: start then finish

When the output arrives incrementally, open the trace up front and complete it when done — nothing is sent until `finish()`:

```typescript
const t = nl.startTrace({ name: 'chat', model: 'gpt-4o', input: prompt });
// … stream tokens …
await t.finish({ output: fullText, tokens: { prompt: 20, completion: 130 } });
```

### Span fields

Each span node accepts these shortcut fields (all optional except `name`):

| Field | Type | For |
| - | - | - |
| `name` | `string` | **Required.** The span label (root `name` = workflow name). |
| `kind` | span kind | Optional — the backend infers it from the fields present when omitted. |
| `input` / `output` | `unknown` | The step's input and output. |
| `model` | `string` | LLM model name. |
| `tokens` | `{ prompt, completion, total }` | Token usage. |
| `query` / `documents` | `unknown` | Retriever / reranker query and results. |
| `tool_name` | `string` | Tool / MCP tool identifier. |
| `passed` / `score` | `boolean` / `number` | Guardrail result. |
| `status` / `error` | `string` | Span status and error message. |
| `start` / `end` | ISO 8601 `string` | Start and end time. Optional. |
| `duration_ms` | `number` | Latency (simplest way — `end` is derived from `start + duration_ms`). |
| `metadata` | `object` | Arbitrary metadata. |
| `attributes` | `object` | Escape hatch — any canonical `neatlogs.*` attribute (e.g. `{ "neatlogs.llm.temperature": 0.7 }`). Explicit `attributes` win over the shortcut fields. |
| `children` | `span[]` | Nested spans. |
| `logs` | `{ level, message, timestamp }[]` | Structured logs on the span. |
| `endUserId` | `string` | **Root only.** The end-user this conversation belongs to (overrides the client default). One end-user per session — stamp the same id on every turn's trace root. |
| `endUserMetadata` | `object` | **Root only.** Arbitrary end-user fields (e.g. `{ plan: 'pro' }`), overrides the client default. |
| `sessionId` | `string` | **Root only.** The session (conversation) this trace belongs to (overrides the client default). A one-shot run is one trace; a multi-turn conversation is one trace per turn, all sharing the same `sessionId`. |

### Constructor options

| Option | Type | Default | Description |
| - | - | - | - |
| `apiKey` | `string` | — | **Required.** Your write key (`nlw_…`), not a project API key. The constructor throws if it is missing. |
| `project` | `string` | — | Target project **name**. Required with a write key. Ignored with a full project key. |
| `endpoint` | `string` | `https://ingest.neatlogs.com` | Backend base URL; set to `https://eu.ingest.neatlogs.com` for EU projects. |
| `enabled` | `boolean` | `true` | Set `false` to validate calls without sending. |
| `onError` | `(err) => void` | `console.warn` | Called on transport errors instead of throwing. |
| `endUserId` | `string` | — | Default end-user (the person using your app) for every trace. Overridden by a per-call `endUserId`. |
| `endUserMetadata` | `object` | — | Default arbitrary end-user fields (e.g. `{ plan: 'pro' }`). |
| `sessionId` | `string` | — | Default session (conversation) for every trace. Overridden by a per-call `sessionId`. Set it per conversation. |

### Sessions & end-users

Identify **who** each trace belongs to and **which conversation** it's part of. Set defaults on the client, or override per call — only the trace root carries them.

[Long code sample left out. It is on the page.]

The browser SDK uses the **same field names as the Node/Python SDKs** (`endUserId`, `endUserMetadata`, `sessionId`). An **end-user is per session** — a session (conversation) belongs to one person; stamp the same `endUserId` on every turn. See [Sessions](https://docs.neatlogs.com/sdk/sessions) and [End-user identity](https://docs.neatlogs.com/sdk/end-user-identity) for the full model and how to filter by them.

> **Note:** Under the hood the browser SDK calls the same `POST /v1/trace` endpoint documented in the [HTTP API](https://docs.neatlogs.com/sdk/http-injection) — use that directly from any language or runtime that isn't JavaScript.

---

## Custom Attributes

https://docs.neatlogs.com/sdk/custom-attributes

neatlogs.* attributes for TOOL, RETRIEVER, RERANKER, GUARDRAIL, and VECTOR_STORE spans.

When building custom logic, set `neatlogs.*` attributes on your spans so the dashboard can render the right visualizations. These are the same attributes automatically populated by supported libraries. Setting them manually on custom implementations gives you identical dashboard views.

#### TOOL

The `@span(kind="TOOL", tool_name="...", description="...")` decorator sets these automatically. Use the context manager when you need finer control:

```python
import neatlogs

with neatlogs.trace("search_web", kind="TOOL") as span:
    span.set_attribute("neatlogs.tool.name", "search_web")
    span.set_attribute("neatlogs.tool.description", "Search the web for information")
    result = my_search_api(query)
```

| Attribute | Type | Description |
| - | - | - |
| `neatlogs.tool.name` | `str` | Tool identifier |
| `neatlogs.tool.description` | `str` | What the tool does |
| `neatlogs.tool.parameters` | `str` (JSON) | Parameter schema |

#### RETRIEVER

```python
import neatlogs

with neatlogs.trace("retrieve_docs", kind="RETRIEVER") as span:
    span.set_attribute("neatlogs.retriever.query", query)
    span.set_attribute("neatlogs.retriever.top_k", top_k)
    docs = my_custom_retriever.search(query, k=top_k)
    for i, doc in enumerate(docs):
        span.set_attribute(f"neatlogs.retriever.documents.{i}", doc)
```

| Attribute | Type | Description |
| - | - | - |
| `neatlogs.retriever.query` | `str` | Search query |
| `neatlogs.retriever.top_k` | `int` | Number of results requested |
| `neatlogs.retriever.documents.{i}` | `str` | Each retrieved document, indexed (`.0`, `.1`, …) |

#### RERANKER

```python
import json
import neatlogs

with neatlogs.trace("rerank", kind="RERANKER") as span:
    span.set_attribute("neatlogs.reranker.query", query)
    span.set_attribute("neatlogs.reranker.top_k", top_n)
    span.set_attribute("neatlogs.reranker.model_name", "cohere-rerank-v3")
    span.set_attribute("neatlogs.reranker.input_documents", json.dumps(docs))
    reranked = my_reranker.rerank(query, docs, top_n=top_n)
    span.set_attribute("neatlogs.reranker.output_documents", json.dumps(reranked))
```

| Attribute | Type | Description |
| - | - | - |
| `neatlogs.reranker.query` | `str` | Original search query |
| `neatlogs.reranker.top_k` | `int` | Number of results to keep |
| `neatlogs.reranker.model_name` | `str` | Reranker model name (optional) |
| `neatlogs.reranker.input_documents` | `str` (JSON) | Documents before reranking |
| `neatlogs.reranker.output_documents` | `str` (JSON) | Documents after reranking |

#### GUARDRAIL

```python
import neatlogs

with neatlogs.trace("safety_check", kind="GUARDRAIL") as span:
    span.set_attribute("neatlogs.guardrail.input", content_to_check)
    passed, message = run_safety_check(content_to_check)
    span.set_attribute("neatlogs.guardrail.passed", passed)
    span.set_attribute("neatlogs.guardrail.output", message)
```

| Attribute | Type | Description |
| - | - | - |
| `neatlogs.guardrail.input` | `str` | Content being checked |
| `neatlogs.guardrail.passed` | `bool` | Whether the check passed (the dashboard shows **Passed** / **Blocked**) |
| `neatlogs.guardrail.output` | `str` | Validation result or failure reason |

#### VECTOR_STORE

```python
import neatlogs

with neatlogs.trace("index_documents", kind="VECTOR_STORE") as span:
    span.set_attribute("neatlogs.vectordb.index_name", "support_kb")
    span.set_attribute("neatlogs.vectordb.embedding_model", "text-embedding-3-small")
    span.set_attribute("neatlogs.vectordb.vector_dimension", 1536)
    my_custom_store.upsert(docs)
```

| Attribute | Type | Description |
| - | - | - |
| `neatlogs.vectordb.index_name` | `str` | Collection or index name |
| `neatlogs.vectordb.embedding_model` | `str` | Embedding model used |
| `neatlogs.vectordb.vector_dimension` | `int` | Dimension of stored vectors |
| `neatlogs.vectordb.similarity_algorithm` | `str` | Distance metric (e.g., cosine) |

---

## Distributed Tracing

https://docs.neatlogs.com/sdk/distributed-tracing

Continue one Neatlogs trace across a service boundary — inject the active span on the way out, extract it on the way in.

When a request crosses from one process to another — a TypeScript agent runtime calling a Go tool service, a gateway calling a worker — you usually want **one logical trace**, not two disconnected ones. Neatlogs carries the active span across that boundary as standard **W3C `traceparent`/`tracestate`** headers: the caller **injects**, the callee **extracts**, and the remote service's spans join the same `trace_id` with the caller's span as their parent.

> **Note:** Because the wire format is **W3C trace context**, the headers are **language-agnostic** — Python, TypeScript, and Go can each inject an active span and extract an inbound `traceparent` into Neatlogs' private context. Any SDK can therefore be either the caller or the callee without touching the process-global OpenTelemetry context.

#### Why it's explicit

Every Neatlogs SDK runs on a **private OpenTelemetry propagator** and never reads or replaces the process-global one (see [OpenTelemetry isolation](https://docs.neatlogs.com/sdk/opentelemetry#isolation--co-existing-with-other-opentelemetry-tracing)). That isolation is what lets Neatlogs run beside Datadog, Sentry, or another OTel setup without either side capturing the other's spans — but it also means cross-process continuity **can't** ride the global propagator. So you opt in **at the exact boundary**: call the inject helper right before the outbound request, and the extract helper right after the inbound one.

#### The two sides

| Direction | Python | TypeScript | Go |
| - | - | - | - |
| **Inject** (caller, before sending) | `inject_trace_context(carrier)` | `injectTraceContext(carrier)` | `InjectTraceContext(ctx, carrier)` |
| **Extract** (callee, on receipt) | `extract_trace_context(carrier, …)` | `extractTraceContext(carrier, fn)` | `ExtractTraceContext(ctx, carrier)` · `StartToolSpanFromHeaders(...)` |

> **Warning:** Identity is not part of W3C `traceparent`. Re-bind the session, lineage/custom fields, and end-user from your own request body or headers after extracting.

`carrier` is anything the SDK can write headers onto: a plain `Record<string,string>` / `map[string]string`, a `Headers` object, or a `propagation.HeaderCarrier(req.Header)` in Go.

> **Warning:** Inject is a **no-op when no Neatlogs span is active** — TypeScript's `injectTraceContext` returns `false`, and Go's `InjectTraceContext` writes nothing. Guard on that return (or just send the request; an un-parented remote trace is still valid, it's simply not linked).

### End-to-end: a TypeScript agent calling a Go service

This is the common shape: a TypeScript agent runtime owns the turn's trace and proxies a tool call to a Go microservice. Inject on the `fetch`, extract on the handler, and the Go work lands inside the TypeScript trace.

#### Caller — TypeScript

```typescript
import { injectTraceContext } from 'neatlogs';

const headers: Record<string, string> = { 'content-type': 'application/json' };

// Write the active Neatlogs span onto the outbound headers as W3C traceparent.
injectTraceContext(headers);

await fetch(`${goServiceUrl}/runtime/tools/${toolName}`, {
  method: 'POST',
  headers,
  body: JSON.stringify({ input }),
});
```

#### Callee — Go

You have two options on the receiving side.

**Continue the trace and open your own spans** — use this when the remote already owns the canonical span for the operation and you just want your Go-side work (retrievers, DB calls, logs) filed under the same trace:

[Long code sample left out. It is on the page.]

**Extract, identify, and open a `tool` span in one call** — use `StartToolSpanFromHeaders` when the Go service is the one that should own the tool span:

```go
ctx, tool := neatlogs.StartToolSpanFromHeaders(
    c.Request.Context(),
    c.Request.Header,
    "get_account",           // tool name
    input,                    // serialized input
    neatlogs.IdentifyOptions{SessionID: sessionID, EndUserID: userID},
)
defer tool.End()

result := doWork(input)
tool.SetOutput(result)
```

> **Warning:** **Don't create the same span twice.** If the calling service already owns the canonical `TOOL` span (e.g. a Mastra/agent runtime that traces every proxied tool call), continue with `ExtractTraceContext` and open only your *own* child spans — using `StartToolSpanFromHeaders` there would produce a second, duplicate `tool` span with the same name. Pick `StartToolSpanFromHeaders` only when the remote is the span's true owner.

#### Identity does not ride the wire

The `traceparent` carries **trace and span linkage only** — not the [session](https://docs.neatlogs.com/sdk/sessions) or [end-user](https://docs.neatlogs.com/sdk/end-user-identity). Re-bind identity on the remote from the request payload (that's why both examples call `Identify` / pass `IdentifyOptions`). Send the ids you need — `session_id`, `end_user_id` — in your request body or your own headers, then bind them on the far side.

### TypeScript callee

`extractTraceContext(carrier, fn)` runs its callback under the inbound W3C parent in Neatlogs' private context. It returns whatever the callback returns, including a Promise. Invalid or absent headers are a fail-open passthrough.

```typescript
import { extractTraceContext, identify, trace } from 'neatlogs';

export async function handle(req: Request) {
  return extractTraceContext(req.headers, () =>
    identify({
      sessionId: req.body.sessionId,
      parentSessionId: req.body.parentSessionId,
      endUserId: req.body.endUserId,
    }, () =>
      trace({ name: 'do_tool' }, async () => {
        // This span joins the caller's trace.
      }),
    ),
  );
}
```

### Python

Python is a **full participant** — it both injects and extracts, mirroring Go. Import the two helpers straight off the package.

> **Warning:** Use the **explicit helpers below**, not a bare `opentelemetry.propagate.inject(headers)`. The bare call reads the **global** OpenTelemetry propagator, which under Neatlogs' private-provider isolation does **not** see the active Neatlogs span — so it writes an empty carrier. `neatlogs.inject_trace_context(...)` resolves the active span from Neatlogs' private context and injects *that*.

#### Caller — inject before sending

```python
import neatlogs

with neatlogs.trace("py_caller"):
    headers = {"content-type": "application/json"}
    # Write the active Neatlogs span onto the outbound headers as W3C traceparent.
    if neatlogs.inject_trace_context(headers):
        requests.post(url, headers=headers, json=payload)
```

`inject_trace_context(carrier)` takes any mutable header mapping (a plain `dict`, a `requests` `CaseInsensitiveDict`, …). It returns `True` when a Neatlogs span was active and headers were written, `False` when there was nothing to propagate — the carrier is left untouched. An upstream `traceparent` already on the carrier is preserved, never overwritten.

#### Callee — extract on receipt

```python
import neatlogs

@app.post("/tool")
def handle(req):
    # Continue the caller's Neatlogs trace for the enclosed block.
    with neatlogs.extract_trace_context(
        req.headers,
        session_id=req.session_id,   # identity does NOT ride the wire — re-bind it
        end_user_id=req.user_id,
    ):
        with neatlogs.trace("do_tool"):   # joins the caller's trace as a child
            ...
```

`extract_trace_context(carrier, *, session_id=None, end_user_id=None, end_user_metadata=None)` is a context manager. Inside it, the next `trace()` / `@span` / `wrap()` root nests under the remote span and shares its `trace_id` instead of starting a fresh root. When the carrier has no valid `traceparent` it's a no-op passthrough (any identity you pass still binds).

> **Note:** **Isolation-safe.** The remote parent is threaded on Neatlogs' **private** context key, never the OTel global current-span — so a co-tenant instrumentor (Datadog / Langfuse / OpenLLMetry) neither sees it nor parents from it, and Neatlogs never adopts *their* active span when injecting. This is the same private-provider guarantee described in [OpenTelemetry isolation](https://docs.neatlogs.com/sdk/opentelemetry#isolation--co-existing-with-other-opentelemetry-tracing).

### See also

- [OpenTelemetry isolation](https://docs.neatlogs.com/sdk/opentelemetry#isolation--co-existing-with-other-opentelemetry-tracing) — why propagation is opt-in and how Neatlogs stays separate from a co-tenant tracer.
- [Python SDK](https://docs.neatlogs.com/sdk/python#cross-process-propagation) — `inject_trace_context` / `extract_trace_context` reference.
- [TypeScript SDK](https://docs.neatlogs.com/sdk/typescript#propagating-trace-context-across-a-boundary) — `injectTraceContext` / `extractTraceContext` reference.
- [Go SDK](https://docs.neatlogs.com/sdk/go#cross-process-propagation) — `InjectTraceContext` / `ExtractTraceContext` / `StartToolSpanFromHeaders` reference.
- [Sessions](https://docs.neatlogs.com/sdk/sessions) · [End-User Identity](https://docs.neatlogs.com/sdk/end-user-identity) — the identity you re-bind on the remote side.

---

## SDK Doctor

https://docs.neatlogs.com/sdk/doctor

Validate the installed Neatlogs SDK locally, then verify one controlled trace through the hosted trace pipeline.

SDK Doctor answers two different questions without editing your application:

1. **Local:** can this installed SDK create, normalize, mask, validate, and flush
   a controlled trace in memory?
2. **Probe:** can the same installed SDK send a controlled trace through the
   normal write path and read that exact finalized trace back with the same
   project key?

These checks are intentionally separate from verification of your real user
workflow. A synthetic Doctor probe can prove the telemetry path works, but it
cannot prove that your application's entry point, wrappers, hooks, or shutdown
behavior are correct.

### Use a Doctor-capable SDK

Use the latest published stable SDK from the language's package registry. Do
not pin one patch release as the complete support list. A compatible SDK Doctor
must emit all of these values:

- `format_version: "neatlogs.doctor/v2"`
- the project's language in `runtime.language`
- `runtime.schema_version: "2"`

Run Doctor from the application root through the active Python interpreter,
the detected Node package manager, or a Go binary built from the project's
resolved module version. Compare `runtime.sdk_version` with the installed
project package or module to make sure that the command did not select another
copy.

If the installed SDK does not expose Doctor v2, check the canonical registry
for the latest published stable release. Upgrade only with your normal package
manager and your approval. Accept a newer compatible release and never
downgrade it. If the latest stable release still lacks Doctor v2, stop and use
manual or support-led remediation instead of a development build.

The setup Wizard can run the same checks for you. From the application root,
`npx @neatlogs/wizard@latest doctor --local --json` (or `--probe`) discovers the
Doctor command of the SDK installed in the project, runs it, and validates its
`neatlogs.doctor/v2` result; it never substitutes another language runtime. Add
`--region eu` for an EU project so the probe uses the EU ingest host. The
Wizard's own exit status is `1` on failure rather than the SDK statuses listed
under [Exit statuses](https://docs.neatlogs.com/sdk/doctor#exit-statuses).

#### Install the Go CLI at the project module version

Adding the Go module to `go.mod` does not install the `neatlogs` command. First,
read the project's resolved module version:

```bash
go list -m -f '{{.Version}}' github.com/neatlogs/neatlogs-go
```

Replace `<resolved-module-version>` below with that exact result. Review and
approve the command before running it:

```bash
go install github.com/neatlogs/neatlogs-go/cmd/neatlogs@<resolved-module-version>
```

Do not use `go run`, `@latest`, or an unversioned download as a substitute. Run
local Doctor after installation and require the binary and project module
versions to match. Check the binary with `go version -m "$(command -v neatlogs)"`:
its `mod` line names the module version it was built from. For Go, do not rely on
`runtime.sdk_version` alone; it comes from a constant that can lag the module
tag (the published v0.1.15 module still reports `0.1.9`).

> **Warning:** Fail closed when the command is absent, the JSON is invalid, or the Doctor
> reports the wrong format, language, schema, or installed-package identity.
> Do not edit instrumentation until local Doctor passes.

### Local mode

Run local Doctor before changing instrumentation:

```bash tab="Python"
python -m neatlogs doctor --local --json
```

```bash tab="npm"
npm exec --offline --no -- neatlogs doctor --local --json
```

```bash tab="pnpm"
pnpm exec neatlogs doctor --local --json
```

```bash tab="Yarn"
yarn run neatlogs doctor --local --json
```

```bash tab="Bun"
bun --no-install run neatlogs doctor --local --json
```

```bash tab="Go"
neatlogs doctor --local --json
```

Local mode is read-only and network-free. It requires no project credential and
uses generated, non-user content. It validates the SDK's controlled in-process
capture, including IDs, one root, hierarchy, semantic kinds, JSON input/output,
sampling, masking boundary, and flush outcome.

A local pass proves the installed SDK can produce a valid controlled envelope.
It does **not** prove any of the following:

- your application is instrumented;
- your real workflow ran;
- the exporter reached Neatlogs;
- the backend finalized a trace; or
- the trace is visible to the project.

### Probe mode

Probe mode requires a project key. Put `NEATLOGS_API_KEY` in your shell, service,
or CI secret store and inject it as an environment variable. Do not put the key
in a command argument, source file, committed `.env` file, log, support message,
or Doctor JSON. Local mode should be run without adding any credential.

The probe sends to `NEATLOGS_ENDPOINT` when it is set and to the US ingest host
`https://ingest.neatlogs.com` otherwise. For an EU project, set
`NEATLOGS_ENDPOINT=https://eu.ingest.neatlogs.com` in the same environment. A key
sent to the other region's host fails authentication.

The Python CLI also accepts `--endpoint <url>` on `doctor --probe`. Python also installs a `neatlogs-doctor` command that is the same as `neatlogs doctor`.

Then run the installed SDK's probe command:

```bash tab="Python"
python -m neatlogs doctor --probe --json
```

```bash tab="npm"
npm exec --offline --no -- neatlogs doctor --probe --json
```

```bash tab="pnpm"
pnpm exec neatlogs doctor --probe --json
```

```bash tab="Yarn"
yarn run neatlogs doctor --probe --json
```

```bash tab="Bun"
bun --no-install run neatlogs doctor --probe --json
```

```bash tab="Go"
neatlogs doctor --probe --json
```

The probe uses the same project key for both operations:

```text
installed SDK
  → POST /v1/traces with x-neatlogs-doctor: v1
  → normal trace processing
  → GET /api/traces/v3/{trace_id}
  → exact finalized trace validation
```

The marker identifies controlled Doctor traffic. It does not bypass normal
authentication, select a project, or create a privileged processing path.

#### The controlled trace

Every passing probe must read back exactly this meaningful hierarchy:

```text
doctor.probe.root (WORKFLOW)
├── doctor.probe.agent (AGENT)
│   └── doctor.probe.llm (LLM)
└── doctor.probe.tool (TOOL)
```

A pass requires all of these conditions:

- the captured and read-back trace IDs match exactly;
- the trace is finalized and visible through the authenticated product read
  path;
- there are exactly four spans, one meaningful root, and no duplicate spans;
- names, kinds, parents, required attributes, input/output, and SDK metadata
  match the fixture; and
- token values remain JSON numbers. The deterministic fixture is 11 prompt, 7
  completion, and 18 total tokens.

An exporter flush or an HTTP 2xx response does not establish these facts. Flush
only reports a client-side drain attempt, while HTTP acceptance does not prove
finalization or exact authenticated readback.

### Result JSON

Doctor writes one sanitized result to stdout. Messages and `details` contain
public diagnostic facts only; they do not contain credentials, user prompts,
raw response bodies, or private service topology.

[Long code sample left out. It is on the page.]

`first_failure` is the `reason_code` of the first failed check. Warning results
have `first_failure: null`. Reason and remediation codes are open-ended so newer
SDKs can add codes without breaking older consumers. Preserve an unknown code
and use manual or support-led remediation; do not guess an automatic fix.

### Exit statuses

Python, TypeScript, and Go use the same CLI status meanings:

| Exit | Meaning |
| -: | - |
| `0` | All required checks for the selected mode passed. |
| `1` | Local checks completed with a warning; review it before continuing. |
| `2` | Local capture or validation failed. |
| `3` | The authenticated probe failed or remained unverified. |
| `4` | The command or mode arguments were invalid. |

Always use the JSON `status`, `first_failure`, and checks as the diagnostic
record. The process exit status is only a compact automation signal.

### Reason-code guide

The exact result is authoritative. These public reason codes are stable;
additional codes may be added over time. Common families include:

| Codes | What to check |
| - | - |
| `INSTRUMENTOR_INACTIVE`, `PROVIDER_OWNERSHIP_AMBIGUOUS` | Initialization and capture ownership. Do not add a second wrapper or provider blindly. |
| `TRACE_ID_INVALID`, `SPAN_ID_INVALID`, `SPAN_ID_DUPLICATE` | Trace/span identity in the controlled local envelope. |
| `PARENT_ID_INVALID`, `PARENT_MISSING`, `ROOT_MISSING`, `ROOT_MULTIPLE`, `ROOT_NOT_ENDED` | Parent propagation, one meaningful root, and span lifecycle. |
| `INPUT_JSON_INVALID`, `OUTPUT_JSON_INVALID` | Canonical JSON capture before export. |
| `TOOL_CALL_MISSING`, `TOOL_EXECUTION_MISSING`, `CHOICE_LOSS`, `STREAM_FRAGMENT_MISSING` | Semantic fidelity for model output, tools, choices, and streams. |
| `PAYLOAD_ATTACHMENT_REQUIRED`, `SAMPLING_INCONSISTENT`, `FLUSH_TIMEOUT` | Payload, trace-level sampling, or bounded drain behavior. |
| `CREDENTIAL_MISSING`, `AUTH_FAILED`, `ENDPOINT_INVALID` | Probe credential or endpoint setup. Do not solve these by editing instrumentation. |
| `TRACE_READBACK_TIMEOUT`, `BACKEND_CONNECTION_FAILED`, `BACKEND_HTTP_ERROR`, `TRACE_READBACK_INVALID` | Probe readback: the trace did not become readable before the deadline, the read path was unreachable, it returned an unexpected HTTP status, or it returned an unusable response. |
| `INGESTION_PIPELINE_FAILED` | Probe readback reported a terminal ingestion failure for the controlled trace. Retrying the same trace will not help. |
| `BACKEND_PROBE_UNAVAILABLE` | The exact trace could not be proved through the normal write/read path. Retry safely or contact support with the reason code and trace ID only. |

### Troubleshooting

#### Command missing or capability unsupported

Confirm the active Python environment, Node lockfile and package manager, or Go
module version before changing code. Check the latest stable release in the
canonical registry. If an upgrade is available, review the package-manager
command before running it. Never downgrade a newer compatible installation. If
the latest stable release lacks Doctor v2, stop and contact support instead of
downloading another Doctor silently.

#### Missing credential or authentication failure

Keep the project key in the environment or secret manager. Confirm it belongs
to the project you expect and is available to the Doctor process. Do not paste
it into a command, log, chat, or issue. `CREDENTIAL_MISSING` means no authenticated
probe could start; `AUTH_FAILED` means the normal product endpoint rejected the
key.

#### Timeout, backend unavailability, or finalization delay

`TRACE_READBACK_TIMEOUT`, `BACKEND_CONNECTION_FAILED`, `BACKEND_HTTP_ERROR`, and
`BACKEND_PROBE_UNAVAILABLE` are not passes. The SDK may have flushed or received
HTTP acceptance without the exact trace becoming finalized and readable before
the bounded deadline. When the read path reports ingestion progress, the failing
check's `details` include `ingestion_state`, `current_stage`, and, after a
failure, `failed_stage`; the TypeScript SDK also reports `http_status` for
`BACKEND_HTTP_ERROR`. Retry once with the same installed version and stable
network. Each retry creates new controlled IDs and validates only its own exact
trace. If it repeats, contact support with the SDK version, reason code, and
trace ID; omit credentials and raw payloads.

#### Hierarchy, duplicates, or token validation failed

Do not rewrite application code to make the synthetic probe pass. Preserve the
reported codes and treat this as an SDK or hosted-contract issue. In particular,
token counts must remain numeric; a redacted string or numeric-looking string is
not equivalent to a number.

### Verify the real workflow separately

After local Doctor passes, instrument the application and run its normal
approved checks. Run probe mode as the separate controlled pipeline check, then
restart any long-running process and exercise one representative user path.
Verify the exact resulting project trace and its full finalized span tree.

The three conclusions must remain distinct:

- **Local pass:** the installed SDK's controlled local envelope is valid.
- **Probe pass:** the controlled four-span trace survived exact hosted
  write/finalize/readback verification.
- **Real-workflow pass:** the application's own exercised path produced the
  expected finalized user trace without duplicate or missing meaningful spans.

---

## End-User Identity

https://docs.neatlogs.com/sdk/end-user-identity

Attach your app's end-user to every trace to analyze usage, cost, and errors by customer and segment.

The **end-user** is the user of *your* application — the person interacting with the AI product you built. Attaching it to every trace turns raw telemetry into customer analytics: you can slice usage, cost, latency, and errors by user and by segment (plan tier, region, cohort), see who your power users are versus who's churning, spot the one customer a bug actually affects, and pull up a specific person's history when they reach out to support. Anonymous traces answer "is the agent working?"; end-user identity answers "for *whom*, at what cost, and are they coming back?"

> **Note:** End-user is **not** the operator `user_id`. `user_id` (set on `init()`) identifies whoever **runs the SDK** — a developer, a service account. `end_user_id` identifies **your application's user**.

#### The model: one end-user per session

End-user is **session-level** — a [session](https://docs.neatlogs.com/sdk/sessions) belongs to one end-user. A multi-turn chat is one session with many traces, all the same person; a single workflow run is a session of one trace (where `session_id = trace_id`). Either way, every trace in the session carries the same end-user.

You declare it on the **trace root** of each turn — the `WORKFLOW` decorator or the top-level `trace()` — in the **same place, and the same way, you set the `session_id`**. Pass the same `end_user_id` on every turn of a conversation. Setting it on a nested child span has no effect; the root owns the identity, and Neatlogs rolls it up to the trace and its session.

#### On the trace root (the common case)

On a server that handles many users, read the id from your per-request context and set it on the root you open in the handler — never hardcode it. Set the session here too:

```python tab="Python"
@app.post("/chat")
def chat(req):
    with neatlogs.trace(
        "chat",
        session_id=f"conv_{req.conversation_id}",
        end_user_id=str(req.user.id),
        end_user_metadata={"plan": req.user.plan},   # optional, arbitrary fields
    ):
        return run_agent(req.message)   # child spans inherit the trace's identity
```

```typescript tab="TypeScript"
app.post('/chat', async (req, res) => {
  const out = await trace(
    {
      name: 'chat',
      sessionId: `conv_${req.body.conversationId}`,
      endUserId: String(req.user.id),
      endUserMetadata: { plan: req.user.plan },   // optional
    },
    async () => runAgent(req.body.message),
  );
  res.json(out);
});
```

```go tab="Go"
// Identify binds session + end-user onto the context; Trace reads them.
ctx = neatlogs.Identify(ctx, neatlogs.IdentifyOptions{
    SessionID:       fmt.Sprintf("conv_%s", req.ConversationID),
    EndUserID:       req.UserID,
    EndUserMetadata: map[string]any{"plan": req.Plan},
})
ctx, span, end := neatlogs.Trace(ctx, "chat")
defer end()
runAgent(ctx, req.Message)
```

#### Decorated workflow root

When your entry point is a decorated function, set it on the decorator:

```python tab="Python"
@neatlogs.span(kind="WORKFLOW", session_id=f"conv_{cid}", end_user_id=str(user_id))
def handle_request(request):
    ...
```

```typescript tab="TypeScript"
const handle = span(
  { kind: 'WORKFLOW', sessionId: `conv_${cid}`, endUserId: String(userId) },
  async () => { /* ... */ },
);
```

#### Wrapper-only code: `identify()`

If you only use a wrapper and don't open a root yourself, bind the end-user (and session) with `identify()` — the parentless `LLM` root in Python/TypeScript, or the generated workflow root in Go, picks it up:

```python tab="Python"
client = neatlogs.wrap(OpenAI())

with neatlogs.identify(
    session_id=f"conv_{cid}",
    end_user_id=str(user_id),
    end_user_metadata={"plan": "pro"},
):
    client.chat.completions.create(...)   # the LLM root carries the end-user
```

```typescript tab="TypeScript"
const client = wrapOpenAI(new OpenAI());

await neatlogs.identify(
  { sessionId: `conv_${cid}`, endUserId: String(userId), endUserMetadata: { plan: 'pro' } },
  async () => { await client.chat.completions.create(...); },
);
```

```go tab="Go"
gc := nlgenai.WrapGenAI(client) // from contrib/genai

turnCtx := neatlogs.Identify(ctx, neatlogs.IdentifyOptions{
    SessionID:       fmt.Sprintf("conv_%s", cid),
    EndUserID:       userID,
    EndUserMetadata: map[string]any{"plan": "pro"},
})
gc.GenerateContent(turnCtx, "gemini-2.5-flash", ...)   // auto-root carries the end-user
```

> **Warning:** End-user is **per-request**, so it is **not** set on `init()`. On a shared server, a process-global default would tag every user's traces with the same id. Always set it at the request boundary — on the trace root, or via `identify()` for wrapper-only code.

#### Browser SDK

In `neatlogs/browser`, set the end-user once on the client, or per call:

```typescript
const nl = new Neatlogs({
  apiKey: 'nlw_...',
  project: 'my-app',
  endUserId: 'u_812',                       // default for every trace
  endUserMetadata: { plan: 'pro' },
  sessionId: conversationId,                // pair the end-user with their session
});

// or per call (overrides the client default):
await nl.trackAI({ name: 'chat', model: 'gpt-4o', input, output, endUserId: 'u_999' });
```

The browser SDK uses the **same field names as the Node/Python SDKs** — `endUserId`, `endUserMetadata`, `sessionId`. It also takes a first-class `sessionId` (client default or per call) — see [Sessions](https://docs.neatlogs.com/sdk/sessions#browser-sdk).

#### Filtering by end-user

Once traces carry an end-user, open **Traces** and add the **User ID** filter from the filter bar - `is`, `contains`, `starts with`, etc. - exactly like the **Workflow** filter. Use **View by** → **Users** to see one row per end-user. Custom fields in `end_user_metadata` are filterable with the keyed **Metadata** filter (for example key `plan`, value `pro`).

#### Reference

| | Python | TypeScript | Go |
| - | - | - | - |
| On the root | `trace(end_user_id=, end_user_metadata=)` · `@span(...)` | `trace({endUserId, endUserMetadata})` · `span({...})` | `Identify(ctx, IdentifyOptions{EndUserID, EndUserMetadata})` then `Trace(ctx, name)` |
| Wrapper-only | `with identify(end_user_id=, end_user_metadata=)` | `identify({endUserId, endUserMetadata}, fn)` | `Identify(ctx, IdentifyOptions{...})` (same) |
| Canonical attributes | `neatlogs.end_user.id` · `neatlogs.end_user.metadata` (root span) | same | same |

Related: [Sessions](https://docs.neatlogs.com/sdk/sessions) · [Tags](https://docs.neatlogs.com/sdk/tags) · [PII Redaction](https://docs.neatlogs.com/sdk/pii-redaction)

---

## Go SDK

https://docs.neatlogs.com/sdk/go

Install, initialize, and instrument Go LLM and agent apps with Neatlogs.

The Go SDK installs as `github.com/neatlogs/neatlogs-go`. Use the latest published stable release. It is built on OpenTelemetry, but keeps to a **private tracer provider** — one `Init` call configures it and exports spans to Neatlogs over OTLP/HTTP, without ever touching process-global OpenTelemetry state. You instrument explicitly: wrap a `google.golang.org/genai` client, or open spans directly with a small set of helpers. This page covers everything from install to the full `Config` reference; use the contents on the right to jump around.

> **Note:** New to tracing? A **trace** is the record of one run of your app; a **span** is one step inside it (an LLM call, a tool call). You **instrument** once, then read traces in the dashboard. See [Traces, spans and sessions](https://docs.neatlogs.com/docs/core-concepts/traces-spans-sessions).

### Install

```bash
go get github.com/neatlogs/neatlogs-go
```

Requires Go ≥ 1.25. The Gemini wrapper lives in a separate module so the heavy `google.golang.org/genai` dependency stays out of apps that only need the core helpers:

```bash
go get github.com/neatlogs/neatlogs-go/contrib/genai
```

The wrapper is built against `google.golang.org/genai` 1.71.0.

The Google ADK integration is also a separate module: `go get github.com/neatlogs/neatlogs-go/contrib/adk`.

### Check the installed SDK with Doctor

Resolve the project module version from the application root:

```bash
go list -m -f '{{.Version}}' github.com/neatlogs/neatlogs-go
```

Adding the module to `go.mod` does not install the CLI. If the `neatlogs` binary
is missing, replace `<resolved-module-version>` below with the exact result from
the previous command. Review and approve the installation before running it:

```bash
go install github.com/neatlogs/neatlogs-go/cmd/neatlogs@<resolved-module-version>
```

Do not use `go run`, `@latest`, or an unversioned download. Run the network-free
local check:

```bash
neatlogs doctor --local --json
```

After instrumenting and running your normal checks, set the project key through
your environment or secret manager and run the authenticated probe separately:

```bash
neatlogs doctor --probe --json
```

For an EU project, also set `NEATLOGS_ENDPOINT=https://eu.ingest.neatlogs.com`
in that environment; the probe otherwise targets the US ingest host.

Require Doctor v2 format, Go runtime, and schema `2`. The installed binary must
come from the project module version: confirm it with
`go version -m "$(command -v neatlogs)"`, whose `mod` line names the module
version. `runtime.sdk_version` comes from a constant that can lag the module tag
(published `v0.1.16` modules may report an earlier constant), so treat it as
supporting evidence rather than the version match. Manual spans created with `StartSpan` automatically record caller source location (`code.filepath`, `code.lineno`, `code.function`) unless you supply explicit attributes. If the module lacks Doctor v2, check the canonical
module tags for the latest published stable release and ask before upgrading.
Accept newer compatible releases and never downgrade one. A local pass validates
controlled in-process capture only. A probe pass additionally proves exact
finalized readback of its own four-span trace, but neither replaces testing your
real workflow. See [SDK Doctor](https://docs.neatlogs.com/sdk/doctor) for the full pass criteria, reason
codes, and safe troubleshooting steps.

### Your first trace

Call `neatlogs.Init` once at startup and `defer` the returned shutdown so buffered spans flush before the process exits. Then wrap your Gemini client with `genai.WrapGenAI` from `contrib/genai` — the wrapper has the same method signatures as `client.Models`, so wrapping is a one-line change.

> **Note:** **EU projects:** set `Endpoint: "https://eu.ingest.neatlogs.com"` in `neatlogs.Config`. Use the base URL, without `/v1/traces`.

```go
shutdown, err := neatlogs.Init(ctx, neatlogs.Config{
    APIKey:   os.Getenv("NEATLOGS_API_KEY"),
    Endpoint: "https://eu.ingest.neatlogs.com",
})
```

[Long code sample left out. It is on the page.]

Run it and a trace appears under `my-first-app` within a few seconds. `WrapGenAI` opens a `workflow` root automatically (named after your `WorkflowName`) with the `llm` span nested inside — no extra wrapper needed.

> **Warning:** Always `defer shutdown(ctx)` (or call `neatlogs.Flush(ctx)`) before a short-lived program exits — export runs on a background batch processor, so a process that ends immediately can drop its last spans. Long-running servers export continuously; call shutdown once on server shutdown. See [Flush and Shutdown](https://docs.neatlogs.com/sdk/lifecycle) for workers, streams, tests, and secondary clients.

For long-running services, workers, and stream consumers, initialize once and
call shutdown once after graceful shutdown stops new work. Do not flush for
every request, job, or stream item. A serverless handler should end its spans
and call `neatlogs.Flush(ctx)` before returning; reserve shutdown for actual
runtime teardown. Tests can flush before export assertions and call shutdown in
test cleanup. For streams, end spans on completion, error, or cancellation
before flushing.

### Isolation — a private provider

`Init` creates a **private** OpenTelemetry `TracerProvider` and never calls `otel.SetTracerProvider` or `otel.SetTextMapPropagator`. It doesn't touch process-global OpenTelemetry state at all. Parent/child linkage rides on a private slot in `context.Context`, not the standard OTel active-span slot.

The guarantee is bidirectional: a co-tenant tracer (Datadog, Braintrust, …) can never export, parent, or be parented by Neatlogs spans, and vice-versa. The trade-off is that frameworks which resolve their tracer only from the global OTel API are **not** auto-instrumented — you instrument them explicitly with the helpers below or an injected private provider.

> **Note:** Earlier releases let Google ADK flow through the global provider. That
> passthrough is retired. The supported `contrib/adk` integration now uses
> `InstrumentConfig` and `Run` to create Neatlogs-owned spans on the private
> provider. See [Google ADK](https://docs.neatlogs.com/integrations/google-adk#go).

### Capturing Gemini calls — `WrapGenAI`

`genai.WrapGenAI` (import `nlgenai "github.com/neatlogs/neatlogs-go/contrib/genai"`) wraps a `*genai.Client` and traces each call with full request/response detail: input/output messages, tool definitions and calls, invocation parameters, token usage, and finish reason. It detects the Vertex AI backend from the client config and tags it distinctly from the Gemini API.

```go
gc := nlgenai.WrapGenAI(client)

// Same signatures as genai's client.Models:
resp, err := gc.GenerateContent(ctx, "gemini-2.5-flash", contents, config)
for resp, err := range gc.GenerateContentStream(ctx, "gemini-2.5-flash", contents, config) {
	// streaming chunks
}
emb, err := gc.EmbedContent(ctx, "text-embedding-004", contents, nil)
tok, err := gc.CountTokens(ctx, "gemini-2.5-flash", contents, nil)
```

Any method the wrapper doesn't trace is reachable via `gc.Raw()`, which returns the underlying `*genai.Models`.

### Explicit span helpers

For direct provider SDKs (OpenAI, Anthropic, …), retrieval, and service boundaries, open spans yourself. Every helper auto-roots under a `workflow` span when there's no active parent and uses the private provider only — no OpenTelemetry types in your call sites. Set `NEATLOGS_AUTO_ROOT=false` (or `0`, `no`, `off`) to turn the automatic root off.

#### Custom code — `Trace` / `StartSpan`

`Trace` opens a `workflow` root; `StartSpan` opens an explicitly-typed span at a framework or service boundary. Both return `(ctx, span, end)` — call `end()` once (usually via `defer`) and **thread the returned `ctx` into children** so nesting is correct.

```go
ctx, span, end := neatlogs.Trace(ctx, "handle_request") // workflow root
defer end()
_ = neatlogs.SetTraceInput(span, map[string]any{"question": "Where is order 123?"})

result := map[string]any{"status": "shipped"}
_ = neatlogs.SetTraceOutput(span, result)

// A typed child span (e.g. a TOOL) at a boundary:
ctx, toolSpan, endTool := neatlogs.StartSpan(ctx, "lookup_account", "tool")
defer endTool()
_ = toolSpan
```

> Running several independent features in one service? Create a separate `neatlogs.NewClient` per workflow (even with the same API key) so they appear as separate filterable workflows in the dashboard. A named `workflow` root under one `Init` sets the trace title only. See [Multiple Workflows in One Codebase](https://docs.neatlogs.com/sdk/multiple-workflows).

#### Direct LLM calls — `StartLLMSpan`

Instrument any provider call `WrapGenAI` doesn't cover. Records provider/model/system, input messages, invocation params, output message, token usage, finish reason, and response id.

```go
ctx, llm := neatlogs.StartLLMSpan(ctx, neatlogs.LLMCallOptions{
	Provider: "openai",
	Model:    "gpt-5.5",
	Messages: []neatlogs.LLMMessage{
		{Role: "system", Content: "You are concise."},
		{Role: "user", Content: "What is the capital of France?"},
	},
})
defer llm.End()

// ... make the real provider call ...
llm.SetOutputMessage("assistant", "Paris.")
llm.SetUsage(12, 3, 15)      // prompt, completion, total
llm.SetFinishReason("stop")
```

`SetModel` / `SetProvider` allow a post-call override (e.g. alias resolution or a primary→fallback switch). The span name defaults to `"{provider}.chat"`.

#### Retrieval — `StartRetrieverSpan`

For vector search, RAG lookups, and agent memory recall (all `retriever` kind). Every completed retrieval gets an explicit output — an empty result set is recorded as `"[]"`, never omitted.

```go
ctx, r := neatlogs.StartRetrieverSpan(ctx, "search_docs", query, 5) // name, query, topK
defer r.End()

docs := vectorStore.Search(query, 5)
r.SetDocuments(docs, len(docs))
```

#### Service boundaries — `StartToolSpanFromHeaders`

Continue a Neatlogs trace carried on an inbound request's headers, bind identity, and open a `tool` span in one call:

```go
ctx, tool := neatlogs.StartToolSpanFromHeaders(ctx, r.Header, "get_account", input, neatlogs.IdentifyOptions{})
defer tool.End()

result := doWork(input)
tool.SetOutput(result)
```

#### Cross-process propagation

`InjectTraceContext` / `ExtractTraceContext` carry the active Neatlogs span across an HTTP/RPC boundary as W3C `traceparent`/`tracestate`, using a **private** propagator — they never read or replace the global OTel propagator.

```go
// Caller — inject before sending:
neatlogs.InjectTraceContext(ctx, propagation.HeaderCarrier(req.Header))

// Remote — extract to continue the trace:
ctx = neatlogs.ExtractTraceContext(ctx, propagation.HeaderCarrier(r.Header))
```

For the full cross-language flow — a TypeScript caller injecting and a Go service extracting — see [Distributed Tracing](https://docs.neatlogs.com/sdk/distributed-tracing).

### Sessions & end-user identity

Identity is **per-request**, bound on the `context.Context` - never set on `Init`. `Identify` returns a derived context; pass it into `Trace`, `StartLLMSpan`, wrapped calls, etc. A later `Identify` overrides only the fields it sets. It stamps **root spans only** (`neatlogs.session.id`, the optional `neatlogs.session.parent_id`, `neatlogs.session.feature.name`, and `neatlogs.session.entry_point`, and end-user identity); the backend rolls the session and end-user up to the trace and session.

```go
// Same SessionID every turn → one session; EndUserID attributes it to your user.
ctx = neatlogs.Identify(ctx, neatlogs.IdentifyOptions{
	SessionID:          fmt.Sprintf("conv_%s", conversationID),
	ParentSessionID:    parentConversationID,
	SessionFeatureName: "assistant",
	SessionEntryPoint:  "api",
	EndUserID:          userID,
	EndUserMetadata:    map[string]any{"plan": "pro"},
})
gc.GenerateContent(ctx, "gemini-2.5-flash", genai.Text(message), nil)
```

A **standalone workflow** (a one-off job, not a conversation) must omit `SessionID` — Neatlogs then sets `session_id = trace_id`, so the run is its own single-turn session, still attributed to the end-user. See [Sessions](https://docs.neatlogs.com/sdk/sessions) and [End-User Identity](https://docs.neatlogs.com/sdk/end-user-identity).

### Span kinds

The SDK normalizes every span into the shared `neatlogs.*` namespace with one of these kinds. The genai wrapper produces `llm` and `embedding` spans; the explicit helpers add `llm`, `retriever`, and `tool`; `Trace`/`StartSpan` produce `workflow` and any kind you name. The full taxonomy (`llm`, `tool`, `agent`, `chain`, `workflow`, `retriever`, `embedding`, `reranker`, `guardrail`, `mcp_tool`, and more) is shared across all Neatlogs SDKs — see [Span Kinds](https://docs.neatlogs.com/sdk/span-kinds).

### Transport

The SDK exports with standard OTLP/HTTP to `{endpoint}/v1/traces`, with your API key in the `x-api-key` header. Attribute normalization to the `neatlogs.*` namespace happens at the exporter boundary, so spans from any source — your `WrapGenAI` calls or explicit helpers — are translated before they leave the process. Export is batched on a background goroutine and never blocks your agent code.

### Config reference

```go
shutdown, err := neatlogs.Init(ctx, neatlogs.Config{ /* … */ })
```

| Field | Type | Default | Description |
| - | - | - | - |
| `APIKey` | `string` | `NEATLOGS_API_KEY` env | Project API key. Export disabled (spans dropped) if unset. |
| `Endpoint` | `string` | `NEATLOGS_ENDPOINT` env, then `https://ingest.neatlogs.com` | OTLP/HTTP ingest base URL; set to `https://eu.ingest.neatlogs.com` for EU projects. |
| `WorkflowName` | `string` | `<parent dir>.<file>` of the file that calls `Init` (for example `genai.main.go`), else `neatlogs-app` | Label all traces appear under. |
| `Tags` | `[]string` | — | Tags attached to every span. |
| `Debug` | `bool` | `false` | Verbose diagnostics on stderr. |
| `SampleRate` | `*float64` | `1.0` | Parent-based whole-trace sampling probability in the inclusive range `0..1`. |
| `DisableExport` | `bool` | `false` | Build spans but skip export (useful in tests). `NEATLOGS_DISABLE_EXPORT=true` (or `1`, `yes`) does the same. The env var cannot re-enable export that `Config` disables. |
| `Mask` | `MaskFunc` | — | Context-aware client-side telemetry transform after canonicalization. Error, panic, timeout, cancellation, or `nil` fails closed and drops the span. |
| `EnableUploads` | `bool` | `false` | Enable authenticated typed-media and oversized-OTLP uploads; can also be enabled with `NEATLOGS_UPLOADS_ENABLED`. |
| `EnableSignalHandlers` | `bool` | `false` | Opt into bounded `SIGINT`/`SIGTERM` shutdown. The host owns signals by default. |

> **Note:** `Config` has **no** session or end-user field — identity is per-request via `Identify` (above), not process-global.

**Lifecycle:** `Init` returns a `ShutdownFunc` - `defer shutdown(ctx)` to flush and release resources. `neatlogs.Flush(ctx)` exports buffered spans immediately without shutting down (a no-op if not initialized). Repeating `Init` with the same `Config` and no `Mask` is a no-op; a different `Config`, or any repeated `Init` with a `Mask`, returns an error until the earlier shutdown has run. A secondary `Client` (`neatlogs.NewClient`) owns its own `Flush` and `Shutdown`; there is no process-wide `FlushAll` in Go. See [Secondary Clients](https://docs.neatlogs.com/sdk/secondary-clients).

**Version:** `neatlogs.Version` is an exported const carrying the SDK version. It is stamped on every trace as the `service.version` resource attribute and as the instrumentation-scope version, so you can tell which SDK build produced a span from the dashboard.

Building in another language? See the [Python SDK](https://docs.neatlogs.com/sdk/python) and [TypeScript SDK](https://docs.neatlogs.com/sdk/typescript).

---

## HTTP Trace Injection

https://docs.neatlogs.com/sdk/http-injection

Send traces to Neatlogs via plain HTTP — no SDK, no OpenTelemetry. Post one nested JSON trace from any language or runtime.

When the SDK isn't an option, send traces straight to Neatlogs over HTTP. This is useful when you want to:

- Use Neatlogs from a **language with no SDK** (Ruby, Rust, Java, shell, …)
- Integrate with **custom frameworks or orchestration tools**
- Send traces from **external systems or agents** that can't load the SDK
- Build a **lightweight integration** without any dependencies

The endpoint takes one **nested JSON trace** — you describe the span tree by nesting, and Neatlogs generates the trace and span IDs for you. (This is the same `POST /v1/trace` endpoint the [Browser SDK](https://docs.neatlogs.com/sdk/browser) uses; if you're in JavaScript, prefer that thin wrapper.)

---

### Quick Start

Send a POST request to `/v1/trace` with a single trace object. Nesting via `children` expresses the hierarchy — no IDs to manage:

[Long code sample left out. It is on the page.]

The root object **is** the trace — its `name` becomes the workflow name, and it's stored as the `WORKFLOW` root span. Everything in `children` nests underneath.

---

### Authentication

Pass your write key as a Bearer token:

```
Authorization: Bearer <your-write-key>
```

The `x-api-key: <key>` header is also accepted.

Use a **write key (`nlw_…`)** - an ingest-only, per-user credential (it can POST traces but never read data, so it's the only key to embed in browser / untrusted clients). Generate, reveal, or rotate it in **Settings → Project → API keys**, under **HTTP ingest key** (one key per user, shared across your projects).

A write key identifies *you*, not a project, so you **must** name the target project with a root-level `project` field (the project's name) on every trace - see the [Browser SDK](https://docs.neatlogs.com/sdk/browser).

From a server you control, the project API key (the same key the SDKs use) is also accepted; it is already bound to one project, so `project` is ignored. Never put a project key in browser or other untrusted code: it can read the project's traces as well as send them.

---

### Endpoint

> **Note:** **Endpoint:** `POST /v1/trace`
>
> **Base URL:** `https://ingest.neatlogs.com` (the SDK default; point at your own host if self-hosting)
>
> **Full URL:** `https://ingest.neatlogs.com/v1/trace`
>
> **EU projects:** `https://eu.ingest.neatlogs.com/v1/trace`

This is the **simple JSON** receiver. For an OpenTelemetry exporter, point it at the OTLP route `POST /v1/traces` instead — that path speaks OTLP protobuf (and gRPC), not the JSON below. See [OpenTelemetry (OTLP)](https://docs.neatlogs.com/sdk/opentelemetry).

---

### Request Format

Send a single trace object. Every field except `name` is optional, and the same fields apply to the root and to any node in `children`:

[Long code sample left out. It is on the page.]

> **Note:** **`project` is root-only.** Send it once on the top-level trace object (not on `children`). It's **required** when authenticating with a write key and ignored on child spans.

> **Note:** **No IDs.** You never send `span_id`, `parent_span_id`, or a `trace_id` — Neatlogs generates them from the tree shape. Parent/child relationships come purely from how you nest `children`.

The convenience fields above are shortcuts for the most common attributes. For the full canonical surface, set any `neatlogs.*` key directly under `attributes` (e.g. `neatlogs.agent.role`, `neatlogs.tool.parameters`) — explicit `attributes` win over the shortcut fields. Keys outside the canonical namespace are dropped.

#### Response

**Success (200 OK):**

```json
{
  "success": true,
  "trace_id": "a1b2c3d4e5f6...",
  "spans": 2
}
```

`trace_id` is the generated 32-character hex ID for the trace (use it to correlate); `spans` is the number of spans ingested.

**Validation error (400):**

```json
{
  "error": "Validation error",
  "details": { "fieldErrors": { "name": ["Required"] } }
}
```

---

### Span Kinds

Set `kind` on any node, or omit it and let Neatlogs infer it from the fields present. Inference is checked in this order: `tool_name` → `TOOL`; `passed`/`score` → `GUARDRAIL`; `model`/`tokens` → `LLM`; `query`/`documents` → `RETRIEVER`; otherwise the root → `WORKFLOW`, a node with `children` → `CHAIN`, and a bare leaf → `TOOL`. An explicit `kind` always wins. The canonical kinds:

| Kind | Use for |
| - | - |
| `WORKFLOW` | Top-level entry point (the root is always rooted as one) |
| `LLM` | A language-model call (`model` + `tokens`) |
| `TOOL` | An external tool / API call (`tool_name`) |
| `AGENT` | An agent step |
| `CHAIN` | A fixed sequence of steps |
| `TASK` | A discrete unit of work |
| `RETRIEVER` | A retrieval step (`query` + `documents`) |
| `EMBEDDING` | Embedding generation |
| `VECTOR_STORE` | A vector-store operation |
| `RERANKER` | Document re-scoring |
| `GUARDRAIL` | A safety / validation check (`passed` + `score`) |
| `EVALUATOR` | A scoring / evaluation step |
| `MCP_TOOL` | A tool called over the Model Context Protocol |
| `HTTP` | An actionable HTTP failure from legacy or external telemetry |

Do not emit successful provider-transport requests as `HTTP`. Represent the AI
operation as `LLM`, `EMBEDDING`, `RERANKER`, `TOOL`, or another semantic kind.
The `HTTP` compatibility kind exists only so actionable failures from external
or legacy telemetry can be retained.

---

### Attributes by Span Kind

There are two ways to populate a span:

1. **Convenience fields** (`model`, `tokens`, `query`, `tool_name`, …) — the easy path. The backend translates them into the canonical `neatlogs.*` attributes for you. **Only some kinds have convenience fields** (see below).
2. **The `attributes` object** — set any canonical `neatlogs.*` key directly. This is required for anything the convenience fields don't cover (e.g. `neatlogs.llm.temperature`), and it's the **only** way to add detail to kinds that have no convenience fields (AGENT, CHAIN, WORKFLOW, TASK, EVALUATOR, VECTOR_STORE). Keys outside the `neatlogs.*` namespace are dropped.

`input` and `output` work on **every** kind (stored as `neatlogs.<kind>.input` / `.output`). The sections below list what each kind accepts.

#### LLM

| Convenience field | Maps to |
| - | - |
| `model` | `neatlogs.llm.model_name` |
| `tokens.prompt` / `.completion` / `.total` | `neatlogs.llm.token_count.prompt` / `.completion` / `.total` |
| `input` / `output` | `neatlogs.llm.input` / `.output` |
| `tool_calls` (array) | `neatlogs.llm.tool_calls.0.id`, `.name`, `.arguments`, … |
| `tools` (array) | `neatlogs.llm.tools.0.name`, `.description`, `.input_schema`, … |

Common extras via `attributes`: `neatlogs.llm.provider`, `neatlogs.llm.temperature`, `neatlogs.llm.top_p`, `neatlogs.llm.top_k`, `neatlogs.llm.max_tokens`, `neatlogs.llm.frequency_penalty`, `neatlogs.llm.presence_penalty`, `neatlogs.llm.finish_reason`, `neatlogs.llm.stop_sequences`, `neatlogs.llm.is_streaming`, `neatlogs.llm.system_prompt`, `neatlogs.llm.invocation_parameters`, `neatlogs.llm.response_id`, `neatlogs.llm.token_count.reasoning` / `.cache_read` / `.cache_write`.

```json
{
  "name": "answer",
  "kind": "LLM",
  "model": "gpt-4o",
  "input": "What is the capital of France?",
  "output": "Paris.",
  "tokens": { "prompt": 12, "completion": 3 },
  "attributes": {
    "neatlogs.llm.provider": "openai",
    "neatlogs.llm.temperature": 0.7,
    "neatlogs.llm.top_p": 0.9,
    "neatlogs.llm.max_tokens": 256
  }
}
```

#### TOOL / MCP_TOOL

| Convenience field | Maps to |
| - | - |
| `tool_name` | `neatlogs.tool.name` |
| `input` / `output` | `neatlogs.tool.input` / `.output` (or `neatlogs.mcp_tool.*` for `MCP_TOOL`) |

Common extras via `attributes`: `neatlogs.tool.description`, `neatlogs.tool.parameters` (JSON schema string), `neatlogs.tool.json_schema`, `neatlogs.tool.id`.

```json
{
  "name": "lookup_account",
  "kind": "TOOL",
  "tool_name": "get_account",
  "input": { "customer_id": "cust_123" },
  "output": { "status": "active" },
  "attributes": {
    "neatlogs.tool.description": "Fetch a customer account by id",
    "neatlogs.tool.parameters": "{\"customer_id\": \"string\"}"
  }
}
```

#### RETRIEVER

| Convenience field | Maps to |
| - | - |
| `query` | `neatlogs.retriever.query` |
| `documents` (array) | `neatlogs.retriever.documents.0`, `.1`, … |
| `input` / `output` | `neatlogs.retriever.input` / `.output` |

Common extras via `attributes`: `neatlogs.retriever.top_k`.

```json
{
  "name": "retrieve_docs",
  "kind": "RETRIEVER",
  "query": "how do I reset my password?",
  "documents": ["doc: reset flow", "doc: account recovery"],
  "attributes": { "neatlogs.retriever.top_k": 5 }
}
```

#### RERANKER

| Convenience field | Maps to |
| - | - |
| `query` | `neatlogs.reranker.query` |
| `model` | `neatlogs.reranker.model_name` |
| `documents` (array) | `neatlogs.reranker.input_documents` (and indexed `.0.document.content`, …) |
| `output_documents` (array) | `neatlogs.reranker.output_documents` (and indexed `.0.document.content`, …) |

Common extras via `attributes`: `neatlogs.reranker.top_k`.

```json
{
  "name": "rerank",
  "kind": "RERANKER",
  "query": "reset password",
  "model": "cohere-rerank-v3",
  "documents": ["doc1", "doc2", "doc3"],
  "attributes": { "neatlogs.reranker.top_k": 2 }
}
```

#### EMBEDDING

| Convenience field | Maps to |
| - | - |
| `model` | `neatlogs.embedding.model_name` |
| `input` | `neatlogs.embedding.text` |

Common extras via `attributes`: `neatlogs.embedding.vector`, `neatlogs.embedding.token_count`, `neatlogs.embedding.invocation_parameters`.

```json
{
  "name": "embed_query",
  "kind": "EMBEDDING",
  "model": "text-embedding-3-small",
  "input": "how do I reset my password?",
  "attributes": { "neatlogs.embedding.token_count": 8 }
}
```

#### GUARDRAIL

| Convenience field | Maps to |
| - | - |
| `passed` | `neatlogs.guardrail.passed` |
| `score` | `neatlogs.guardrail.score` |
| `input` / `output` | `neatlogs.guardrail.input` / `.output` |

Use the `passed` / `score` **convenience fields** (not the `attributes` object) — the dashboard reads `neatlogs.guardrail.passed` to show **Passed** / **Blocked**, and `passed: false` also marks the span as an error.

```json
{
  "name": "safety_check",
  "kind": "GUARDRAIL",
  "input": "user message to validate",
  "passed": false,
  "score": 0.82,
  "output": "blocked: prompt injection detected"
}
```

#### AGENT, CHAIN, WORKFLOW, TASK, EVALUATOR, VECTOR_STORE

These kinds have **no convenience fields beyond `input` / `output`** — add detail through the `attributes` object with canonical keys:

- **AGENT** — `neatlogs.agent.name`, `neatlogs.agent.role`
- **TASK** — `neatlogs.task.id`, `neatlogs.task.key`
- **WORKFLOW** — `neatlogs.workflow.name`
- **VECTOR_STORE** — `neatlogs.vectordb.index_name`, `neatlogs.vectordb.embedding_model`, `neatlogs.vectordb.vector_dimension`, `neatlogs.vectordb.similarity_algorithm`, `neatlogs.vectordb.retrieval_query`, `neatlogs.vectordb.retrieval_documents`

```json
{
  "name": "research_agent",
  "kind": "AGENT",
  "input": "Plan the response",
  "output": "Drafted a 3-step plan",
  "attributes": {
    "neatlogs.agent.name": "researcher",
    "neatlogs.agent.role": "Gathers and synthesizes sources"
  }
}
```

---

### Sessions & end-users

Tag a trace with **who** it belongs to (the end-user of your app) and **which conversation** it's part of (the session). Set both as canonical attributes on the **root** object — they are ignored on child spans.

| Attribute | Meaning |
| - | - |
| `neatlogs.session.id` | The session (conversation) id. Every trace sharing this value groups into one session. |
| `neatlogs.end_user.id` | The end-user this conversation belongs to (the person using your app, not the operator). |
| `neatlogs.end_user.metadata` | Arbitrary end-user fields, as a JSON **string** (e.g. `"{\"plan\":\"pro\"}"`). |

```json
{
  "name": "chat_turn",
  "project": "my-app",
  "attributes": {
    "neatlogs.session.id": "conv_42",
    "neatlogs.end_user.id": "u_812",
    "neatlogs.end_user.metadata": "{\"plan\":\"pro\"}"
  },
  "children": [
    { "name": "answer", "kind": "LLM", "model": "gpt-4o", "input": "hi", "output": "hello" }
  ]
}
```

**The model:** one turn = one trace; a session groups the turns of a conversation. To record a multi-turn chat, POST **one trace per turn**, each with the **same** `neatlogs.session.id`. A one-shot run is a session of a single trace. An **end-user is per session** — put the same `neatlogs.end_user.id` on every turn of the conversation.

> **Note:** Put identity on the **root** object only. `WORKFLOW`, `CHAIN`, `AGENT`, `MCP_TOOL`, and `LLM` are valid parentless root kinds. If a single-node payload uses a non-root kind such as `TOOL`, the HTTP converter supplies its required workflow boundary; placing `neatlogs.session.id` / `neatlogs.end_user.id` on child spans has no effect.

Once ingested, open **Traces** and use **View by** to switch to **Sessions** or **Users**, or filter the trace list by **Session ID** and **User ID**. See [Sessions](https://docs.neatlogs.com/sdk/sessions) and [End-user identity](https://docs.neatlogs.com/sdk/end-user-identity).

---

### Example: Python

[Long code sample left out. It is on the page.]

---

### Example: JavaScript / TypeScript

[Long code sample left out. It is on the page.]

In JavaScript runtimes, the [Browser SDK](https://docs.neatlogs.com/sdk/browser) wraps exactly this call (`nl.trace({ name, children })`) with a typed API and safe error handling.

---

### Nested Spans

Express hierarchy by nesting `children` — Neatlogs wires up the parent/child links and assigns IDs:

```json
{
  "name": "workflow",
  "children": [
    {
      "name": "step_one",
      "kind": "CHAIN",
      "children": [
        { "name": "nested_tool", "kind": "TOOL", "tool_name": "search" }
      ]
    }
  ]
}
```

---

### Error Spans

Mark a failed step with `status: "ERROR"` and an `error` message:

```json
{
  "name": "api_call",
  "kind": "TOOL",
  "tool_name": "weather_api",
  "status": "ERROR",
  "error": "Connection timeout after 30s"
}
```

---

### Logs on a Span

Attach structured logs to any node with `logs` — they render as `LOG` children in the timeline:

```json
{
  "name": "rag_pipeline",
  "kind": "CHAIN",
  "logs": [
    { "level": "info", "message": "retrieved 42 documents" },
    { "level": "warning", "message": "low top score: 0.41" }
  ]
}
```

---

### Timestamps

Timestamps are optional ISO 8601 strings. The easiest approach is to skip them and just pass `duration_ms` per span — the backend anchors the trace so it ends at ingest time and derives each `end` from `start + duration_ms`. A child span with no explicit `start` inherits its parent's start. Pass explicit `start`/`end` only when you have absolute times:

```javascript
// Easiest: pass a duration, skip start/end
{ "name": "step", "duration_ms": 1200 }

// Or explicit ISO timestamps
{ "name": "step", "start": "2026-06-05T14:32:10Z", "end": "2026-06-05T14:32:15Z" }
```

---

### When to Use HTTP vs. SDK

| Method | Best for | Pros | Cons |
| - | - | - | - |
| **SDK (Python / TypeScript / Go)** | Native applications | Tested wrappers/helpers, custom spans, batching, masking, lifecycle | Language-specific |
| **HTTP `/v1/trace`** | Any language / runtime | Language-agnostic, zero dependencies | Manual span tree |
| **Browser SDK** | Front-end JavaScript | Typed wrapper over `/v1/trace`, never throws | JS only |

---

### Limits

> **Note:**
>
> - **Max payload:** 50 MB per request (larger payloads are rejected).
> - **Max size of one trace:** by default 10,000 spans and 64 levels of nesting per request; exceeding either returns HTTP `413`.
> - **Latency:** traces typically appear within 1–2 seconds.
> - Batch a whole run as one nested trace rather than posting spans individually.

---

### See Also

- [OpenTelemetry (OTLP)](https://docs.neatlogs.com/sdk/opentelemetry) — send traces from any OpenTelemetry exporter, over gRPC or HTTP/protobuf
- [Browser SDK](https://docs.neatlogs.com/sdk/browser) — a typed JavaScript wrapper over this same endpoint
- [Span Kinds](https://docs.neatlogs.com/sdk/span-kinds) — the complete span-type reference
- [Custom Attributes](https://docs.neatlogs.com/sdk/custom-attributes) — the `neatlogs.*` attribute namespace

---

## Flush and Shutdown

https://docs.neatlogs.com/sdk/lifecycle

Drain buffered telemetry safely in scripts, servers, workers, streams, and tests.

Neatlogs batches telemetry outside your application's request path. Ending a process does not guarantee that its final batch was sent. A **flush** waits for buffered logs and spans to be handed to the exporter; **shutdown** drains the SDK and closes SDK-owned resources.

### Which call to use

| Runtime | Required lifecycle |
| - | - |
| Script or CLI | Flush, then shut down in `finally`/`defer` before exiting. |
| Long-running server | Do not flush per request. Shut down once from the server's graceful-termination hook. |
| Reused serverless instance | Await a bounded flush at the end of each invocation. Do not shut down after every invocation if the runtime may reuse the process. |
| Queue worker | Stop accepting work, await active jobs and streams, then shut down once. |
| Streaming call | Consume, cancel, or close the stream first; then flush. Otherwise the span may still be active and contain only partial output. |
| Test process | Flush before assertions that depend on exported data; shut down in suite teardown so no background work leaks into another test. |

Use a deadline appropriate to your host. If the deadline expires, treat the result as possible telemetry loss; do not hold process termination indefinitely.

### Repeated initialization

Calling `init()` (Go: `Init`) again with the same configuration while the SDK is running is a no-op. Calling it with different configuration fails until you shut the SDK down: Python raises `NeatlogsConfigurationError`, TypeScript rejects with `NeatlogsConfigurationError` (code `CONFLICTING_INIT`), and Go returns an error. In Go, any repeated `Init` with a `Mask` counts as different configuration. After shutdown completes, you may initialize a new SDK generation. To send traces to a second project without shutting down the first, use a [secondary client](https://docs.neatlogs.com/sdk/secondary-clients).

### Python

```python
try:
    run_application()
finally:
    neatlogs.flush(timeout_millis=10_000)
    neatlogs.shutdown(timeout_millis=10_000)
```

`neatlogs.flush_all()` drains every live Neatlogs client in the process, including secondary `Client` instances. It is scoped to Neatlogs-owned clients and does not flush a foreign or process-global OpenTelemetry provider. Use an individual client's `flush()` when you only want that client's pipeline.

### TypeScript

```typescript
try {
  await runApplication();
} finally {
  await flush();
  await shutdown();
}
```

`flushAll(timeoutMs)` drains all registered Neatlogs clients (default timeout 30 seconds). It does not flush or shut down a foreign/global tracer provider. `shutdown()` resets the default client so a later explicit `init()` can create a new SDK generation.

When an integration returns an `AsyncIterable`, `ReadableStream`, or other lazy stream, await its completion or cancellation before this block. Starting a stream without consuming it does not produce a completed response.

### Go

```go
shutdown, err := neatlogs.Init(ctx, cfg)
if err != nil {
    return err
}
defer func() {
    shutdownCtx, cancel := context.WithTimeout(context.Background(), 10*time.Second)
    defer cancel()
    _ = shutdown(shutdownCtx)
}()
```

`neatlogs.Flush(ctx)` drains the default provider without closing it. A secondary `Client` has its own `Flush(ctx)` and `Shutdown(ctx)`. Go intentionally has no process-wide `FlushAll`: clients are explicit and their lifecycles remain independent.

---

## Multiple Workflows in One Codebase

https://docs.neatlogs.com/sdk/multiple-workflows

One codebase, many independent features. Give each its own Client or process init() so they appear as distinct, filterable workflows in the dashboard.

Most real services do more than one thing. A single deployment might run a support chat, a summarizer, a nightly report generator, and a background evaluation job. Each is an **independent workflow** with its own inputs, shape, and success criteria. You want them to appear in the dashboard as *separate* workflows you can filter and compare, not as one undifferentiated group.

This is **not** done by calling `init()` several times. `init()` configures the SDK **once per process** and sets a single, process-wide `neatlogs.workflow_name` resource label. Calling `init()` again with a different name raises a configuration error until the SDK is shut down (see [Workflow Name](https://docs.neatlogs.com/sdk/workflow-name)).

To emit multiple separately filterable workflows from one codebase, use **separate processes** (each calling `init()`). Inside one process, use **separate `Client` instances** (even with the same project API key).

> **Note:** This page covers multiple workflows in the **same project** (same API key). Each `Client` also accepts a different API key for a **different project** (such as per-tenant isolation). See [Secondary Clients](https://docs.neatlogs.com/sdk/secondary-clients).

> **Note:** This pattern is **language-agnostic**. Every SDK supports independent `Client` instances (`neatlogs.Client` in Python, `new Client` in TypeScript, `neatlogs.NewClient` in Go), each with its own `TracerProvider` and OpenTelemetry `Resource` carrying its own `neatlogs.workflow_name`.

### The two ways to create separate workflows

There are two ways a codebase splits into separately filterable dashboard workflows, and a large service often uses both:

1. **Separate process / boot path → separate `init()`.** Services that boot independently (such as an HTTP server and a standalone worker) each call `init()` with their own `workflow_name`. Different processes mean different `init()` calls and different workflow resource labels. You cannot re-`init()` inside one process to switch names.

2. **One process, many features → one `Client` per workflow.** Construct one `Client` per workflow with the same project API key and each feature's `workflow_name`, then reuse it. Activate the matching `Client` at that feature's entry point. Each `Client` owns its own `TracerProvider` and OpenTelemetry `Resource`. OTLP intake routing, the root span, child spans, and the trace-level workflow all carry that client's `neatlogs.workflow_name`.

### Name vs. workflow: two different dashboard dimensions

A trace carries two separate fields that are easy to conflate:

| | What it is | Set by |
| - | - | - |
| **Root span name** | The **title** of an individual trace (e.g. `"support-chat-turn"`) | The `name` you pass when opening the root span (`trace()` / `Trace()` / `@span`) |
| **Workflow** | The **group** a trace belongs to: the dashboard's Workflow column, filter, and analytics | The OpenTelemetry resource attribute `neatlogs.workflow_name`, set by `init()` or a `Client` (root-span attributes affect only that root span and trace-level workflow) |

> **Warning:** **A named `WORKFLOW` root span sets the trace title (root span name).** Setting `neatlogs.workflow_name` on a root span changes that root span and the trace-level **Workflow** label. OTLP intake routing and child spans keep `init()`'s resource label. That splits span-level rows from the trace-level workflow. Use one `Client` per workflow so intake routing, every span, and every dashboard dimension carry one label.

### Create one `Client` per workflow in a single process

Construct your workflow clients once at startup and reuse them across requests. Do not create a new `Client` per request. Activate the right client at each feature's entry point. Open a named `WORKFLOW` root inside that scope when you want a custom trace title or want to group several calls under one root.

#### Python

Create one `neatlogs.Client` per workflow with the same project API key and activate it with `with client.activate():`. Activation uses a `ContextVar`, so concurrent coroutines and threads stay isolated. Newly spawned threads and `run_in_executor` workers do not inherit an active `ContextVar` automatically, so activate the client inside them:

[Long code sample left out. It is on the page.]

If you wrap an LLM client with `neatlogs.wrap(...)` once at startup, calls route to whichever `Client` is active at call time. On graceful shutdown, call `support_chat_client.shutdown()` and `report_client.shutdown()` (or `neatlogs.flush_all()`).

#### TypeScript

Create one `new Client(...)` per workflow with the same project API key and run each feature inside `client.activate(async () => ...)`. Activation uses `AsyncLocalStorage`, so concurrent requests stay isolated:

[Long code sample left out. It is on the page.]

On graceful shutdown, await `supportChatClient.shutdown()` and `reportClient.shutdown()` (or call `flushAll()` to flush every registered client).

#### Go

Create one `neatlogs.NewClient` per workflow with the same project API key and bind the matching client to the request `ctx` with `neatlogs.WithClient(ctx, client)` (or `client.Context(ctx)`). Thread that `ctx` into `neatlogs.Trace` and all downstream wrappers and span helpers:

[Long code sample left out. It is on the page.]

On graceful shutdown, call `supportChatClient.Shutdown(ctx)` and `reportClient.Shutdown(ctx)`. Go clients do not install signal handlers.

### When you only need distinct trace titles under one workflow

Sometimes every feature in a process can share one dashboard workflow, and you only want readable trace titles (root span names). In that case, keep a single `init()` and open a named `WORKFLOW` root:

- **Python:** `with neatlogs.trace("summarize-doc", kind="WORKFLOW"):` (or `@neatlogs.span(kind="WORKFLOW")`)
- **TypeScript:** `await trace({ name: 'summarize-doc', kind: 'WORKFLOW' }, async () => ...)`
- **Go:** `ctx, _, end := neatlogs.Trace(ctx, "summarize-doc"); defer end()`

Those traces display `"summarize-doc"` as the trace title while rolling up under `init()`'s `workflow_name` in the dashboard **Workflow** column.

### A worked example

Picture one FastAPI process that runs several independent features:

- **Optional default `init()`** at startup sets a coarse process label (`workflow_name="ai-service"`). It covers any trace that runs outside an explicit feature client.
- **One long-lived `Client` per feature** (same project API key): `support-chat`, `doc-summarizer`, and `report-generation`. Each handler enters `with <feature>_client.activate():`. Every span exports under that client's `neatlogs.workflow_name` resource attribute and appears as a distinct filterable workflow.
- **A separately booted worker runs its own `init()`.** A standalone nightly worker boots in its own process and calls `init(workflow_name="nightly-eval")`. It gets its own workflow without needing a secondary `Client`.

Keep the workflow-to-client mapping in a small startup registry (keyed by workflow name) so handlers stay one line and clients are never recreated per request.

### Choosing workflow boundaries

Treat each of these as its own workflow:

- **Distinct product features** — a support chat, a summarizer, an autocomplete flow, a report generator. Different users, different shapes, different metrics.
- **Distinct trigger types for the same logic** — the synchronous API path vs. the background/queue path, if you want to analyze them separately.
- **Distinct jobs in a worker** — each scheduled or event-driven job function.

Keep it **one workflow per feature area**, not per request and not per code file. Use a stable, human-readable label (`"support-chat"`, `"report-generation"`). Environment and version belong in [tags](https://docs.neatlogs.com/sdk/tags), and the per-user/per-conversation dimension belongs in [sessions](https://docs.neatlogs.com/sdk/sessions) and [end-user identity](https://docs.neatlogs.com/sdk/end-user-identity), not in the workflow name.

### See also

- [Workflow Name](https://docs.neatlogs.com/sdk/workflow-name) — the process-wide default set on `init()`.
- [Secondary Clients](https://docs.neatlogs.com/sdk/secondary-clients) — full `Client` options, lifecycle, and routing to different projects (API keys).
- [Sessions](https://docs.neatlogs.com/sdk/sessions) · [End-User Identity](https://docs.neatlogs.com/sdk/end-user-identity) — the per-conversation and per-user dimensions, orthogonal to the workflow.
- [Tags](https://docs.neatlogs.com/sdk/tags) — environment / version labels that cut across workflows.
- [Distributed Tracing](https://docs.neatlogs.com/sdk/distributed-tracing) — when a single workflow spans multiple processes and you want them in one trace.

---

## OpenTelemetry (OTLP)

https://docs.neatlogs.com/sdk/opentelemetry

Point any OpenTelemetry gRPC trace exporter at Neatlogs and your spans are ingested — no Neatlogs SDK required.

Neatlogs speaks **OTLP** (the OpenTelemetry Protocol) over gRPC, so an application that already emits OpenTelemetry spans can send traces without installing a Neatlogs SDK. Point any OpenTelemetry trace exporter from an OpenTelemetry Collector, an instrumentation library like [OpenLLMetry](https://github.com/traceloop/openllmetry), or a framework that emits the OpenTelemetry GenAI semantic conventions.

> **Note:** Prefer a Neatlogs SDK when one exists for your language ([Python](https://docs.neatlogs.com/sdk/python), [TypeScript](https://docs.neatlogs.com/sdk/typescript), [Go](https://docs.neatlogs.com/sdk/go)). For an unsupported language, default to the dependency-free [HTTP ingest endpoint `POST /v1/trace`](https://docs.neatlogs.com/sdk/http-injection). Use OTLP/gRPC when the application already has OpenTelemetry instrumentation or a Collector.

---

### Endpoint

> **Note:** **EU projects (OTLP/gRPC):** use `eu.ingest.neatlogs.com:443` with TLS and send your project key as `x-api-key` metadata.

> **Note:** **gRPC endpoint:** `ingest.neatlogs.com:443`

---

### Authentication

Authenticate with your **project key** — the same key you pass to `init()` — sent as `x-api-key` in the gRPC **metadata**:

> **Warning:** Use the **`x-api-key`** metadata key — not an `Authorization: Bearer` token.

---

### Getting started

Configure a standard OpenTelemetry gRPC trace exporter with the Neatlogs endpoint and your `x-api-key`, then register it on your tracer provider.

#### Python

[Long code sample left out. It is on the page.]

#### TypeScript

[Long code sample left out. It is on the page.]

#### Go

[Long code sample left out. It is on the page.]

Already running an OpenTelemetry app? Point it at Neatlogs without touching code via the standard environment variables:

```bash
export OTEL_EXPORTER_OTLP_TRACES_PROTOCOL=grpc
export OTEL_EXPORTER_OTLP_TRACES_ENDPOINT=https://ingest.neatlogs.com
export OTEL_EXPORTER_OTLP_TRACES_HEADERS=x-api-key=<your-project-key>
```

For an EU project, configure the gRPC exporter with:

```bash
export OTEL_EXPORTER_OTLP_TRACES_PROTOCOL=grpc
export OTEL_EXPORTER_OTLP_TRACES_ENDPOINT=https://eu.ingest.neatlogs.com
export OTEL_EXPORTER_OTLP_TRACES_HEADERS=x-api-key=<your-eu-project-key>
```

#### OTLP over HTTP

The Neatlogs SDKs themselves export with OTLP over HTTP (protobuf). You can do the same from any OpenTelemetry exporter. Send to `https://ingest.neatlogs.com/v1/traces` (EU: `https://eu.ingest.neatlogs.com/v1/traces`) with your project key in the `x-api-key` header:

```bash
export OTEL_EXPORTER_OTLP_TRACES_PROTOCOL=http/protobuf
export OTEL_EXPORTER_OTLP_TRACES_ENDPOINT=https://ingest.neatlogs.com/v1/traces
export OTEL_EXPORTER_OTLP_TRACES_HEADERS=x-api-key=<your-project-key>
```

#### Retrieval semantic conventions

Both OTLP transports normalize the OpenTelemetry GenAI retrieval attributes to
the canonical Neatlogs retriever namespace:

| OpenTelemetry attribute | Neatlogs attribute |
| - | - |
| `gen_ai.retrieval.query.text` | `neatlogs.retriever.query` |
| `gen_ai.retrieval.top_k` | `neatlogs.retriever.top_k` |
| `gen_ai.retrieval.documents` | `neatlogs.retriever.documents` |

Use `neatlogs.retriever.*` when setting Neatlogs attributes directly. The older
`neatlogs.retrieval.*` spelling is accepted only as an ingestion compatibility
alias and is normalized before storage.

---

### Isolation & co-existing with other OpenTelemetry tracing

The Neatlogs SDKs keep their spans on a **private tracer provider** rather than the process-global one, so they can run alongside another OpenTelemetry setup (Datadog, Braintrust, a Collector, your own provider) without either side capturing, parenting, or shutting down the other's spans.

#### Python

Neatlogs always uses a private provider and never registers, adopts, or shuts down the process-global provider. The deprecated `isolate` argument cannot disable this behavior. If you need Neatlogs to use a provider you own, pass a provider that you have **not** installed globally; Neatlogs adds its processors and flushes it, while provider shutdown remains your responsibility:

```python
import neatlogs
from opentelemetry.sdk.trace import TracerProvider

# Use a caller-owned private provider. Do not install this provider globally.
neatlogs.init(api_key="...", tracer_provider=TracerProvider())
```

#### TypeScript

Neatlogs always uses a private provider and never registers globally or adopts a foreign global provider. To route Neatlogs spans into a provider **you** own, pass it — the SDK adds its processors and flushes it, but never registers it globally or shuts it down:

```typescript
import { init } from 'neatlogs';
import { BasicTracerProvider } from '@opentelemetry/sdk-trace-base';

await init({
  apiKey: process.env.NEATLOGS_API_KEY,
  tracerProvider: new BasicTracerProvider(),
  // beforeExit/SIGTERM/SIGINT flush+shutdown — defaults true when Neatlogs owns
  // the provider, false when you pass tracerProvider (you own its lifecycle).
  registerShutdownHandlers: false,
});
```

#### Go

`neatlogs.Init` always configures a private provider and **never** calls `otel.SetTracerProvider` / `otel.SetTextMapPropagator`, so isolation is automatic and needs no flag. A co-tenant tracer can neither export nor parent Neatlogs spans, and vice-versa. Frameworks that resolve their tracer only from the global OTel API are not passively captured. Google ADK uses the explicit [`contrib/adk` integration](https://docs.neatlogs.com/integrations/google-adk#go), which injects Neatlogs-owned model/tool callbacks and a run wrapper without changing global OTel state. See the [Go SDK](https://docs.neatlogs.com/sdk/go#isolation--a-private-provider).

---

### Troubleshooting

> **Warning:** **End spans, then drain the batch.** Scripts and CLI tools should shut the
> provider down before exit. Long-running services, workers, and stream
> consumers should initialize once, stop accepting work during graceful
> shutdown, then shut down the provider once. Serverless handlers should force
> flush before returning and reserve shutdown for actual runtime teardown.
> Tests should force flush before export assertions and shut down in suite
> teardown. For streams, end spans on completion, error, or cancellation;
> flushing cannot export a span that remains open. Use your language's standard
> provider `forceFlush`/`ForceFlush` and `shutdown`/`Shutdown` methods.

> **Warning:** **Export hangs or fails with `DEADLINE_EXCEEDED`?** If the connection stalls before any span arrives, it's almost always **client-side gRPC DNS resolution** failing in a restricted network — a minimal container, a CI runner or behind a corporate proxy. Force the system resolver:
>
> - **Python and other gRPC C-core exporters:** set `GRPC_DNS_RESOLVER=native`.
> - **Go:** use the endpoint `passthrough:///ingest.neatlogs.com:443` so the host is passed to the dialer verbatim.

---

### See also

- [HTTP Trace Injection](https://docs.neatlogs.com/sdk/http-injection) — a dependency-free JSON receiver, no OpenTelemetry required.
- [Go SDK](https://docs.neatlogs.com/sdk/go) — a native OTLP-based SDK that wraps the exporter setup above.
- [Span Kinds](https://docs.neatlogs.com/sdk/span-kinds) — the span taxonomy Neatlogs maps OTLP spans into.

---

## PII Redaction

https://docs.neatlogs.com/sdk/pii-redaction

Automatically redact personally identifiable information from traces before storage.

Neatlogs has two independent controls:

| Control | Where it runs | What it protects | Failure behavior |
| - | - | - | - |
| SDK `mask` callback | In your process, after Neatlogs canonicalizes telemetry and before batching/export | Telemetry sent by that SDK client: span attributes and typed I/O, events/exceptions, logs, and sanctioned resource fields | Fail closed. A callback exception, timeout, cancellation, or invalid result drops the affected telemetry item instead of exporting the unmasked original. |
| Server-side PII redaction | In Neatlogs ingestion before user-visible span storage | Configured fields and span kinds for the project | If redaction cannot finish, normal asynchronous trace ingestion must fail closed and retry the event. It does not forward the original content to user-visible span storage. |

These controls are not aliases. Server PII options do not run local hashing/redaction, and a local mask does not change the project's server-side policy.

This server behavior applies to normal asynchronous trace ingestion. Other
product endpoints and helpers have their own documented contracts. Do not infer
their failure behavior from this trace-ingestion guarantee. If data must not
leave your infrastructure, use the SDK `mask` callback as the first control.

[SDK Doctor](https://docs.neatlogs.com/sdk/doctor) local mode is network-free, so it cannot exercise
server-side redaction. Probe mode uses the normal authenticated trace pipeline
and verifies its exact persisted result without reproducing or exposing private
classification rules.

### Client-side masking

```python tab="Python"
def redact(item, *, context=None):
    attrs = item.get("attributes", {})
    for key in list(attrs):
        if "email" in key.lower() or "phone" in key.lower():
            attrs[key] = "***"
    return item

neatlogs.init(mask=redact)
```

```typescript tab="TypeScript"
await init({
  mask: async (item, context) => {
    const attrs = item.attributes ?? {};
    for (const key of Object.keys(attrs)) {
      if (/email|phone/i.test(key)) attrs[key] = '***';
    }
    return item;
  },
});
```

```go tab="Go"
shutdown, err := neatlogs.Init(ctx, neatlogs.Config{
    Mask: func(ctx context.Context, item neatlogs.SpanData) (*neatlogs.SpanData, error) {
        // Return a transformed clone. Return nil or an error to drop this span.
        return &item, nil
    },
})
```

Python accepts synchronous and awaitable callbacks. TypeScript accepts values or promises. Go supplies a cancellable `context.Context`. Masking runs on a bounded export worker rather than the application span-end path.

Always return the item you want exported. In every language a `None`/null/nil result intentionally drops the item; Python SDK releases before 1.4.23 instead treated `None` as "no change", so a mask that only mutates in place must now `return item`. In every language, callback failure or timeout drops data rather than sending the original secret.

#### Per-span masking

Python and TypeScript also accept `mask` on `span()`/`trace()`. A per-span callback applies only to that span and takes precedence over the client's global callback; it does not automatically apply to sibling or child spans.

```python
@neatlogs.span(kind="TOOL", mask=redact)
def lookup_customer(email: str):
    ...
```

### Server-side PII redaction

Configure the project policy in **Settings → Project → PII redaction**: enabled state, detected entity types (**What to redact**), included span kinds (**Where to apply**), and the replacement behavior (**How to transform**). Saving the policy requires the **Project Admin** role; other members can inspect it and try it in the **Playground** tab, and should ask a project admin to save changes. It can cover core I/O, LLM messages and completions, prompt-template telemetry, tool arguments/results, retrieval and reranker documents, and MCP request/response values.

Python can persist project-level overrides during `init()`:

```python
neatlogs.init(
    pii_enabled=True,
    pii_entities=["PERSON", "EMAIL_ADDRESS"],
    pii_span_types=["LLM", "TOOL"],
)
```

> **Warning:** These are project settings, not per-process filters. Supplying them changes the saved project policy seen by other applications and in the dashboard. Omit an option to preserve the existing setting. TypeScript's legacy `pii` and `piiSpanTypes` options likewise describe server processing; a value such as `hash` does not hash content inside the TypeScript process. Go currently has no SDK-side project-policy override.

### Managed prompts are a separate data path

Telemetry masking applies to trace/log export only. It does **not** rewrite prompt content sent through `getPrompt`/`createPrompt` or Python's managed-prompt methods. Prompt CRUD is an intentional authenticated product-data request; see [Managed prompt privacy, ownership, and retention](https://docs.neatlogs.com/sdk/prompt-templates#managed-prompt-privacy-ownership-and-retention).

If prompt content must be transformed before storage, transform it explicitly in application code before calling the prompt API. Neatlogs does not currently expose a prompt transform option, and enabling telemetry masking must not be treated as proof that managed-prompt content was masked.

---

## Prompt Templates and Managed Prompts

https://docs.neatlogs.com/sdk/prompt-templates

Track prompt templates in telemetry and use the separate authenticated managed-prompt API.

Prompt templates let you capture both the template structure and the runtime variable values for every LLM call, linking them to the span in the dashboard. This makes it possible to see exactly what was sent to the model for any trace, and compare how different variable values affect outputs.

#### `SystemPromptTemplate` and `UserPromptTemplate`

`SystemPromptTemplate` is for the system/instruction prompt. `UserPromptTemplate` is for the user/human turn. Both accept either a plain string or a list of message dicts, with `{{variable}}` placeholders.

```python
from neatlogs import SystemPromptTemplate, UserPromptTemplate

system_template = SystemPromptTemplate([
    {"role": "system", "content": "You are a {{role}} assistant. Context: {{context}}"},
])

user_template = UserPromptTemplate([
    {"role": "user", "content": "{{question}}"},
])
```

> `PromptTemplate` (and the `prompt_template=` keyword on `trace()`) are kept as backward-compatible aliases for `SystemPromptTemplate` / `system_prompt_template=`. Both work; new code should use the canonical names.

Call `.compile(**variables)` to fill in the placeholders and get the rendered messages:

```python
system_messages = system_template.compile(role="support", context=context_text)
# Returns: [{"role": "system", "content": "You are a support assistant. Context: ..."}]
```

`.compile()` also stores the template and variable values in context so Neatlogs can link them to the next LLM span.

#### Using Templates with `trace(kind="LLM")`

Wrap the `.compile()` call and the LLM invocation inside `with neatlogs.trace(kind="LLM", system_prompt_template=...)`. Place this at the **smallest unit** containing the actual LLM call:

[Long code sample left out. It is on the page.]

#### Templates in TypeScript

TypeScript has the same two classes, `PromptTemplate` (system prompt) and `UserPromptTemplate`. Pass them to `trace()` as `promptTemplate` and `userPromptTemplate`:

```typescript
import { PromptTemplate, UserPromptTemplate, trace } from 'neatlogs';

const system = new PromptTemplate([
  { role: 'system', content: 'You are a {{role}} assistant. Context: {{context}}' },
]);
const user = new UserPromptTemplate([{ role: 'user', content: '{{question}}' }]);

await trace(
  { name: 'answer_prompt', kind: 'LLM', promptTemplate: system, userPromptTemplate: user },
  async () => {
    const systemMessages = system.compile({ role: 'support', context });
    const userMessages = user.compile({ question });
    // call your LLM with [...systemMessages, ...userMessages]
  },
);
```

`compile()` throws if a variable is missing.

---

### Managed Prompts

For teams managing prompts centrally in the Neatlogs dashboard (**improve** → **prompts**, marked **beta** in the sidebar; see [Test a change](https://docs.neatlogs.com/docs/evals/test-a-change)), Python and TypeScript expose authenticated prompt clients after `init()`. Managed-prompt reads and writes are product API requests; they are separate from trace/log export.

Unpinned prompt reads use a 60-second in-process cache by default. A fresh entry returns immediately. After expiry, the current SDKs use stale-while-revalidate: the caller receives the last usable value while one background refresh updates the cache. A refresh failure preserves that stale value and a later lookup retries. Request a specific `version` when a deployment must remain pinned.

> **Note:** `neatlogs.init()` must be called before module-level prompt methods (`get_prompt`, `create_prompt`, etc.). An explicitly constructed `PromptClient` or `AsyncPromptClient` uses its own API key and endpoint and does not require `init()`.

### Managed-prompt privacy, ownership, and retention

| Concern | Contract |
| - | - |
| Data path | Prompt content, messages, variables, labels, tags, and configuration are sent intentionally to the managed-prompt API. This is not OTLP telemetry. |
| Authentication | The SDK sends the project API key configured by `init()` as bearer/API-key authentication. Keep the key in a secret manager or environment variable, never in source. |
| Endpoint | The client uses the SDK base endpoint; hosted Neatlogs defaults to `https://ingest.neatlogs.com` (EU projects: `https://eu.ingest.neatlogs.com`). A custom/self-hosted endpoint applies to both telemetry and managed-prompt calls. |
| Ownership | A project API key is bound to one project. Prompt names and versions are resolved inside that project; a caller cannot select another project while using that key. Dashboard sessions are separately checked for project membership. |
| Retention | Versions are stored as project data. Deleting a managed-prompt version removes it from active reads by soft deletion; the API does not promise immediate physical erasure or a fixed purge interval. Organization/account deletion cascades project prompt data. Use your account's retention agreement for deletion-time guarantees. |

> **Warning:** Telemetry `mask=` callbacks do not run on managed-prompt HTTP requests. Enabling local masking or server-side telemetry PII redaction does not mean prompt CRUD content was transformed. If content must be redacted before prompt storage, transform it explicitly before calling the prompt API. There is no prompt-transform option today.

```python
import os
import neatlogs

neatlogs.init(
    api_key=os.environ["NEATLOGS_API_KEY"],
)

prompt = neatlogs.get_prompt("support-system-prompt")
```

```typescript tab="TypeScript"
import { getPrompt, init } from 'neatlogs';

await init({ apiKey: process.env.NEATLOGS_API_KEY });
const prompt = await getPrompt('support-system-prompt');
```

#### Get and use a prompt

Fetch the prompt, wrap in a `SystemPromptTemplate` for tracking, and pass it to `with neatlogs.trace(kind="LLM", system_prompt_template=...)`:

[Long code sample left out. It is on the page.]

By a specific label:

```python
prompt = neatlogs.get_prompt("support-system-prompt", label="staging")
```

By a specific version:

```python
prompt = neatlogs.get_prompt("support-system-prompt", version=3)
```

TypeScript uses the same selectors:

```typescript
const staging = await getPrompt('support-system-prompt', { label: 'staging' });
const v3 = await getPrompt('support-system-prompt', { version: 3 });
```

#### List

```python
# All prompts
prompts = neatlogs.list_prompts()

# Filter by name or label
prompts = neatlogs.list_prompts(name="support-system-prompt", label="production")
```

#### Create

[Long code sample left out. It is on the page.]

#### Promote a version (update labels)

Move a label to a specific version, for example to promote `v3` to production:

```python
neatlogs.update_prompt(
    name="support-system-prompt",
    version=3,
    new_labels=["production"],
)
```

#### Save as new version

```python
neatlogs.save_as_version(
    prompt_name="support-system-prompt",
    messages=[
        {"role": "system", "content": "You are an expert {{role}} assistant."},
    ],
    labels=["staging"],
    commit_message="More assertive tone",
)
```

#### Delete a prompt version

Soft-deletes a specific version by name and version number:

```python
neatlogs.delete_prompt("support-system-prompt", version=1)
```

#### Remove a tag

Remove a tag from a specific prompt version:

```python
neatlogs.remove_tag("support-system-prompt", version=3, tag="candidate")
```

#### Async fetching

In an async application, use `neatlogs.aget_prompt(...)` — the coroutine version of `get_prompt`, with the same arguments — so you don't block the event loop on the fetch:

```python
import neatlogs

prompt = await neatlogs.aget_prompt("support-system-prompt", label="production")
```

For repeated fetches you can hold an `AsyncPromptClient` directly (call `await client.close()` when done). Direct clients use the credentials passed to their constructor. The module-level `neatlogs.fetch_prompt(name, label=...)` returns a raw `CachedPrompt` and requires `init()` first.

#### Manage prompts in TypeScript

The TypeScript functions take object arguments. `listPrompts()` returns every prompt, `deletePrompt`, `setLabel`, `addTag`, and `removeTag` act on the latest version unless you pass a selector (`{ version }`, `{ label }`, or `{ promptId }`):

[Long code sample left out. It is on the page.]

#### TypeScript cache controls

The module-level functions share the `PromptClient` created by `init()`. Construct a client directly when you need an explicit cache lifetime or a separate project:

```typescript
import { PromptClient } from 'neatlogs';

const prompts = new PromptClient({
  baseUrl: 'https://ingest.neatlogs.com',
  apiKey: process.env.NEATLOGS_API_KEY!,
  cacheTtlMs: 60_000,
});

try {
  const current = await prompts.getPrompt('support-system-prompt');
  const pinned = await prompts.getPrompt('support-system-prompt', { version: 3 });
} finally {
  prompts.close();
}
```

Concurrent TypeScript cache misses for the same name/label/version share one request. Successful create, update, save-as-version, delete, label, and tag mutations invalidate mutable cached selectors for that prompt; deletion also removes pinned versions. Prompt-client failures do not flush, shut down, or reconfigure the telemetry provider.

---

### Best Practices

#### Set `workflow_name` for prompt versioning

When Neatlogs auto-captures prompts from LLM spans, it uses the `workflow_name` to scope prompt records:

```
{workflow_name}/{span_name}_prompt
```

This ensures prompts from different workflows are tracked separately, with a clean version history per workflow. Set it in `neatlogs.init()`:

```python
neatlogs.init(workflow_name="customer-support")
```

#### Use `SystemPromptTemplate` for full control

For the best prompt tracking experience, pass a `SystemPromptTemplate` to `neatlogs.trace()`. This gives you named prompts, variable tracking, and clear version history in the dashboard:

```python
from neatlogs import SystemPromptTemplate

template = SystemPromptTemplate("You are a {{role}} assistant. Context: {{context}}")

with neatlogs.trace("support-agent", kind="LLM", system_prompt_template=template):
    compiled = template.compile(role="support", context=context_text)
    response = llm.invoke([HumanMessage(content=compiled)])
```

---

## Python SDK

https://docs.neatlogs.com/sdk/python

Install, initialize, and instrument Python LLM and agent apps with Neatlogs.

The Python SDK installs from PyPI as `neatlogs`. Use the latest published stable release. Wrap the AI clients you already use, add spans to your own functions, and track prompt templates — every call is captured as a trace in your dashboard. This page covers everything from install to the full `init()` reference; use the contents on the right to jump around.

> **Note:** New to tracing? A **trace** is the record of one run of your app; a **span** is one step inside it (an LLM call, a tool call). You **instrument** once, then read traces in the dashboard. See [Traces, spans and sessions](https://docs.neatlogs.com/docs/core-concepts/traces-spans-sessions).

### Install

```bash tab="pip"
pip install -U neatlogs
```

```bash tab="poetry"
poetry add neatlogs@latest
```

```bash tab="uv"
uv add -U neatlogs
```

To auto-instrument a specific library, install its extra (same `-U` rule applies):

```bash
pip install -U "neatlogs[openai]"      # OpenAI
pip install -U "neatlogs[anthropic]"   # Anthropic
pip install -U "neatlogs[langchain]"   # LangChain / LangGraph
pip install -U "neatlogs[crewai]"      # CrewAI
```

Requires Python 3.10 to 3.14 (`>=3.10,<3.15`). See [Supported Libraries](https://docs.neatlogs.com/sdk/python#supported-libraries) for every key.

### Check the installed SDK with Doctor

From the application root, run the network-free check before changing
instrumentation:

```bash
python -m neatlogs doctor --local --json
```

After instrumenting and running your normal checks, set the project key through
your environment or secret manager and run the authenticated probe separately:

```bash
python -m neatlogs doctor --probe --json
```

For an EU project, also set `NEATLOGS_ENDPOINT=https://eu.ingest.neatlogs.com` in that environment; the probe otherwise targets the US ingest host.

Use the active project interpreter; do not download or invoke a different
Doctor binary. Require Doctor v2 format, Python runtime, and schema `2`. If the
installed package lacks that capability, check PyPI for the latest published
stable release and ask before upgrading. Accept newer compatible releases and
never downgrade one. A local pass validates controlled in-process capture only.
A probe pass additionally proves exact finalized readback of its own four-span
trace, but neither replaces testing your real workflow. See [SDK Doctor](https://docs.neatlogs.com/sdk/doctor)
for the full pass criteria, reason codes, and safe troubleshooting steps.

### Your first trace

Call `neatlogs.init()` once, then wrap your AI client with `neatlogs.wrap(...)`. From then on every call that client makes is recorded — you use the client exactly as before.

> **Note:** **EU projects:** add `endpoint="https://eu.ingest.neatlogs.com"` to `neatlogs.init(...)`. Use the base URL, without `/v1/traces`.

```python
neatlogs.init(
    api_key=os.environ["NEATLOGS_API_KEY"],
    endpoint="https://eu.ingest.neatlogs.com",
    workflow_name="my-first-app",
)
```

[Long code sample left out. It is on the page.]

[Long code sample left out. It is on the page.]

[Long code sample left out. It is on the page.]

Run the script — a trace appears in your dashboard under `my-first-app` within a few seconds. The parentless `LLM` span is a valid trace root and shows the prompt, response, token counts, latency, and model name. No blank `WORKFLOW` wrapper is added. Standalone non-root operations such as `TOOL` receive one automatic workflow parent.

> **Note:** `neatlogs.wrap()` auto-detects the client type and works for OpenAI, Anthropic, Google GenAI, Azure OpenAI, Bedrock, Vertex AI, OpenRouter, Supermemory, and agent frameworks like CrewAI, Pydantic AI, DSPy, Agno, Google ADK, Strands, Hermes, and the Claude Agent SDK. Passing an unsupported object raises `TypeError`. You can wrap the client wherever you build it — order doesn't matter. See [Integrations](https://docs.neatlogs.com/integrations) for every supported client, with runnable examples.

Extra keyword arguments to `wrap()` are stamped on the resulting trace root as `neatlogs.workflow.<key>` attributes, so they show in the metadata drawer and are searchable:

```python
client = neatlogs.wrap(OpenAI(), project_id="p_123", route="/api/chat", surface="copilot")
```

Session and end-user identity are the exception — those go through `neatlogs.identify(...)`, not `wrap()` kwargs. See [Sessions](https://docs.neatlogs.com/sdk/sessions).

### flush() and shutdown()

The SDK batches spans and exports them in the background every few seconds. A short-lived script can exit before that fires, losing spans — so `neatlogs.flush()` forces an immediate export and `neatlogs.shutdown()` stops the background thread cleanly.

```python
neatlogs.flush()
neatlogs.shutdown()
```

Both calls take an optional `timeout_millis` (default `30000`). `flush()` and `shutdown()` return `False` if the work did not finish in time.

Always call both at the end of **scripts and CLI tools**. In **long-running servers** (FastAPI, Flask, …) the background thread exports continuously, so don't flush per request — call `flush()` + `shutdown()` **once at server shutdown** (for example, in a FastAPI lifespan handler). Reused serverless handlers should flush each invocation without shutting down a warm process. See [Flush and Shutdown](https://docs.neatlogs.com/sdk/lifecycle) for workers, streams, tests, secondary clients, and bounded teardown.

### Auto-instrumentation

Instead of `wrap()`, you can patch a library by name with `instrumentations=[...]` in `init()`. This works for providers that create clients internally.

```python
neatlogs.init(
    api_key=os.environ["NEATLOGS_API_KEY"],
    workflow_name="my-app",
    instrumentations=["openai"],
)
```

For **LangChain / LangGraph**, use the callback handler — it's the only supported path, and works identically across Python and TypeScript. `instrumentations=["langchain"]` has no self-rooting (confirmed root cause of production trace loss) and is not offered as an alternative:

```python
neatlogs.init(api_key=os.environ["NEATLOGS_API_KEY"], workflow_name="my-app")

from langchain_openai import ChatOpenAI

handler = neatlogs.langchain_handler()
llm = ChatOpenAI(model="gpt-4o")
result = llm.invoke("Hello", config={"callbacks": [handler]})
```

See [LangChain](https://docs.neatlogs.com/integrations/langchain) for the full picture, including the LangGraph-specific attachment rule (graph invocation, not per-node).

> **Warning:** **The one rule for `instrumentations=[...]`:** call `neatlogs.init()` **before** you import that library — auto-instrumentation patches it at init time, so a library imported first is missed. (`neatlogs.wrap()` has no such rule; it patches the specific client object you hand it.) If you use `load_dotenv()`, call it before `init()`. Google GenAI is stricter still: construct `genai.Client()` *after* `init()`.

`init()` creates an SDK-private tracer provider and never installs it as the process-global provider. Call it once per active SDK generation; after `shutdown()` you may explicitly initialize a new generation. Repeating `init()` with identical configuration is a no-op; a call with different configuration raises `NeatlogsConfigurationError` until you call `shutdown()`. See [Flush and Shutdown](https://docs.neatlogs.com/sdk/lifecycle#repeated-initialization).

### Instrument your own code with @span

`wrap()` and auto-instrumentation only see library calls. To make **your own functions** (custom agents, pipelines, tools) appear as steps, put `@neatlogs.span(...)` on the line directly above the function.

```python
import neatlogs

@neatlogs.span(kind="WORKFLOW")
def handle_request(user_input: str) -> str:
    return support_agent(user_input)

@neatlogs.span(kind="AGENT", name="support_agent")
def support_agent(message: str) -> str:
    ...

@neatlogs.span(kind="TOOL", tool_name="get_order_status")
def get_order_status(order_id: str) -> dict:
    return orders_db.get(order_id)
```

Works on sync and async functions. The decorator captures the arguments as `input.value` and the return value as `output.value`.

> **Note:** **Grouping calls into one trace.** A single `wrap()`-ed call renders on its own - a parentless `LLM` span is a valid root, and non-root operations such as embeddings get one automatic `WORKFLOW` parent. But each call with no surrounding context becomes its *own* trace, so when a run makes several calls (or mixes provider calls with your own functions), decorate the entry point with `@neatlogs.span(kind="WORKFLOW")` (or `AGENT`/`CHAIN`). That function becomes the single root and everything nests under it; the automatic root steps aside.

#### The WORKFLOW root

A `WORKFLOW` span is the entry point of a trace — the outermost function you call to process one request or task. Decorating it makes that function the trace's single, meaningfully-named root, and everything it calls (your own `@span` functions, wrapped provider calls, auto-instrumented libraries) nests underneath in the order it ran:

```python
@neatlogs.span(kind="WORKFLOW")
def handle_customer_request(message: str) -> str:
    intent = classify_intent(message)
    if intent == "order_status":
        return check_order_agent(message)
    return general_support_agent(message)
```

If you don't add one, a lone `LLM` call is its own root, and a lone non-root operation (an embedding, a `TOOL`) gets one automatic `WORKFLOW` parent, so it still renders cleanly. Decorate your own entry point when you want the root to carry a specific name and group several steps under it.

> Running several independent features in one process (a support chat, a summarizer, a background job)? Give each feature its own `neatlogs.Client` (even with the same API key) so they appear as distinct filterable workflows in the dashboard. A named `WORKFLOW` root under one `init()` sets the trace title only. See [Multiple Workflows in One Codebase](https://docs.neatlogs.com/sdk/multiple-workflows).

#### A complete multi-span example

[Long code sample left out. It is on the page.]

The nesting reflects the actual call hierarchy at runtime — each decorated function appears exactly where it ran, with its inputs, outputs, and timing:

```
WORKFLOW  handle_request           0.8s
  AGENT   support_agent            0.8s
    LLM   gpt-4o                   0.6s
    TOOL  get_order_status         0.0s
```

#### Decorator ordering

When you stack `@neatlogs.span` with a framework decorator that **transforms** the function (`@function_tool`, `@tool`, `@task`), put `@neatlogs.span` **below** it — closest to `def` — so it wraps the real function:

```python
# CORRECT — @function_tool wraps the span-decorated function
@function_tool
@neatlogs.span(kind="TOOL", tool_name="search")
def search(query: str) -> str:
    ...
```

Decorators that preserve the callable (`@app.get`, `@app.post`) can sit either side.

#### @span parameters

| Parameter | Kind | Description |
| - | - | - |
| `kind` | All | **Required.** The span kind (see [Span kinds](https://docs.neatlogs.com/sdk/python#span-kinds)). |
| `name` | All | The span's **label** in the tree. Defaults to the function name. |
| `role` | `AGENT` | The agent's role (also sets `agent.name`). |
| `goal` | `AGENT` | The agent's objective. |
| `tool_name` | `TOOL`, `MCP_TOOL` | The **tool identifier** (sets `tool.name`). Distinct from `name`: `name` is the label, `tool_name` is what the dashboard groups/reports on. |
| `parameters` | `TOOL` | Tool parameter schema (dict). |
| `description` | `TOOL`, `MCP_TOOL` | Human-readable tool description. |
| `capture_input` | All | Record the arguments (default `True`). |
| `capture_output` | All | Record the return value (default `True`). |
| `mask` | All | `(span_dict) -> span_dict`, applied before export for this span. |
| `version` | All | A version label for the span. |
| `tags` | All | `list[str]` of tags for this span. |
| `input_mapper` | All | Reshape the bound arguments before they are captured as input. A failure omits the input and does not affect your function. |
| `output_mapper` | All | Reshape the return value (or collected stream chunks) before it is captured as output. |
| `capture_stdout` | All | Capture `print()` output inside the function as `LOG` spans (default `False`). See [Log capture](https://docs.neatlogs.com/sdk/python#log-capture). |
| `session_id` | All | Session for this trace. Set it on the `WORKFLOW` root. See [Sessions](https://docs.neatlogs.com/sdk/sessions). |
| `end_user_id` | All | The end-user this trace belongs to. Set it on the `WORKFLOW` root. See [End-User Identity](https://docs.neatlogs.com/sdk/end-user-identity). |
| `end_user_metadata` | All | `dict` of extra end-user fields, stored as JSON on the trace. |

To omit content for one span, pass `capture_input=False` and/or `capture_output=False`. To redact or transform captured telemetry for the whole client, use `mask`; there is no global trace-content switch. See [PII Redaction](https://docs.neatlogs.com/sdk/pii-redaction).

### Span kinds

`@neatlogs.span()` accepts these kinds:

| Kind | Use for |
| - | - |
| `WORKFLOW` | Top-level entry point — one per trace root |
| `AGENT` | A reasoning step that calls an LLM and decides what to do next |
| `CHAIN` | A fixed sequence of steps with no branching LLM decisions |
| `TOOL` | A function the agent calls to interact with the world |
| `RETRIEVER` | A vector search or document lookup (custom retrievers) |
| `EMBEDDING` | A function that produces embeddings |
| `GUARDRAIL` | A safety or validation check |
| `MCP_TOOL` | A tool exposed over the Model Context Protocol |
| `EVALUATOR` | A scoring or evaluation step (exported as `EVALUATOR` from SDK 1.4.25) |
| `MEMORY` | A read, write, update, delete, or search on an agent memory store |

Passing an unsupported kind raises `ValueError`. The kinds `RERANKER` and `VECTOR_STORE` are created with `trace()` (below); `LLM` comes from `wrap()` / auto-instrumentation. For the complete catalogue of every kind, see [Span Kinds](https://docs.neatlogs.com/sdk/span-kinds).

### Inline spans with trace()

`with neatlogs.trace(...)` opens a span for a block **inside** a function — use it for prompt-template tracking (below), for custom span kinds (`RERANKER`, `VECTOR_STORE`), or to set attributes yourself on custom retrieval/guardrail logic that Neatlogs doesn't already recognize.

```python
with neatlogs.trace(
    name,
    kind=None,
    system_prompt_template=None,
    user_prompt_template=None,
    version=None,
    capture_stdout=False,
    mask=None,
    session_id=None,
    end_user_id=None,
    end_user_metadata=None,
    **attributes,
) as span:
    ...
```

Supported libraries (vector DBs, framework retrievers) are captured automatically — you only set attributes for **custom** implementations:

```python
import json
import neatlogs

@neatlogs.span(kind="CHAIN")
def rag_pipeline(query: str) -> str:
    with neatlogs.trace("retrieve", kind="RETRIEVER") as span:
        span.set_attribute("neatlogs.retriever.query", query)
        docs = my_custom_search(query, k=5)   # not a supported library
        span.set_attribute("neatlogs.retriever.documents", json.dumps(docs))
    return generate(query, docs)
```

The `neatlogs.*` attribute names each custom kind expects (`RETRIEVER`, `RERANKER`, `VECTOR_STORE`, `GUARDRAIL`, `EMBEDDING`, `TOOL`) are listed in [Custom Attributes](https://docs.neatlogs.com/sdk/custom-attributes).

Inline `trace()` spans automatically record caller source location (`code.filepath`, `code.lineno`, `code.function`) when frame inspection is allowed, while keeping any explicit attributes you pass. In `neatlogs` 1.4.31+, the exporter also uses a transport circuit breaker so temporary ingest outages never block application code.

### Prompt templates

Capture both the template structure and the runtime variable values for an LLM call, linked to its span. `SystemPromptTemplate` is the system/instruction prompt; `UserPromptTemplate` is the user turn. Pass them to `trace(kind="LLM", ...)` around the call:

[Long code sample left out. It is on the page.]

For prompts managed centrally in the dashboard, the module-level functions (`neatlogs.get_prompt`, `create_prompt`, `update_prompt`, …) are available after `init()`. See [Prompt Templates](https://docs.neatlogs.com/sdk/prompt-templates) for managed prompts and the full API.

> **Note:** `PromptTemplate` and the `prompt_template=` keyword are backward-compatible aliases for `SystemPromptTemplate` / `system_prompt_template=`. New code should use the canonical names.

### Log capture

Log capture is **opt-in** — pass `capture_logs=True` to `init()`. Neatlogs then records logs as `LOG` spans (children of the active span) so they appear inline in the trace timeline. Without it, none of the three mechanisms below capture anything.

```python
neatlogs.init(api_key="...", capture_logs=True)

@neatlogs.span(kind="CHAIN")
def rag_pipeline(query: str) -> str:
    docs = retrieve(query)
    neatlogs.log("retrieved {count} docs", count=len(docs))
    return generate(query, docs)
```

#### 1. `neatlogs.log()` — structured template messages

The primary way to emit a named, structured step. The **message template** becomes the span name (low-cardinality, searchable) and each keyword argument is stored as a `log.{key}` attribute.

```python
neatlogs.log(msg_template, /, level="info", **data)
```

| Parameter | Description |
| - | - |
| `msg_template` | Message template with `{key}` placeholders. Stored as the span name. |
| `level` | Log level: `"info"`, `"debug"`, `"warning"`, `"error"`, `"critical"`. Default: `"info"`. |
| `**data` | Key-value pairs rendered into the template and stored as `log.{key}` attributes. |

Templates use Python's `str.format_map()` syntax — single braces `{count}`, not `{{count}}`. `neatlogs.log()` must be called **inside an active span** (`@neatlogs.span` or `with neatlogs.trace()`); calls outside a traced block are dropped.

```python
neatlogs.log("retrieved {count} docs, top score {score:.2f}",
             count=len(docs), score=docs[0]["score"])
```

When `init(debug=True)`, every `neatlogs.log()` call is also echoed to `stderr` immediately, so you can watch steps in the terminal without opening the dashboard:

```
[neatlogs] 12:34:56  LOG  retrieved 42 docs, top score 0.94  count=42  score=0.94
```

#### 2. stdlib `logging.*()` — auto-captured

Any `logging.debug()` / `info()` / `warning()` / `error()` call inside a traced block is captured automatically — no code changes. All levels are captured by default; raise the floor with `log_level="WARNING"` in `init()` to capture only `WARNING` and above.

#### 3. `capture_stdout=True` — print capture

Pass `capture_stdout=True` to `@neatlogs.span` or `with neatlogs.trace()` to capture every `print()` line inside that block as a LOG span. Output is still mirrored to the real stdout — capture does not suppress terminal output.

```python
@neatlogs.span(kind="AGENT", capture_stdout=True)
def run_agent(query: str) -> str:
    print(f"Processing query: {query}")   # captured as a LOG span
    return agent.invoke(query)
```

#### What you'll see in the dashboard

Each log call produces a `LOG` span as a child of the active span, with these fields:

| Field | Source |
| - | - |
| **Span name** | `neatlogs.log()`: the message template. stdlib/print: the rendered message. |
| `input.value` | The fully rendered log message. |
| `log.level` | `info`, `warning`, `error`, etc. |
| `log.{key}` | Each kwarg from `neatlogs.log()`, e.g. `log.count`, `log.score`. |

### Framework & provider helpers

Beyond `instrumentations=[...]`, a few helpers attach tracing to a specific object:

- **`neatlogs.wrap(client)`** — the main path; wraps an LLM client or agent (OpenAI, Anthropic, Azure OpenAI, Gemini, Bedrock, Vertex, OpenRouter, Supermemory, CrewAI, Pydantic AI, DSPy, Agno, Google ADK, Strands, Hermes, Claude Agent SDK).
- **`neatlogs.langchain_handler()`** — a LangChain callback handler to pass in `config={"callbacks": [...]}`.
- **`neatlogs.openai_agents_processor()`** — a trace processor for the OpenAI Agents SDK.
- **`neatlogs.strands_hooks(agent)`** — registers hooks on a Strands agent.
- **`neatlogs.bind_templates(...)` / `register_crewai_task(...)`** — attach prompt templates to CrewAI work.

Each provider and framework has a runnable example in [Integrations](https://docs.neatlogs.com/integrations).

### Cross-process propagation

To keep **one logical trace** across a service boundary, carry the active span as W3C `traceparent`/`tracestate` headers: the caller injects, the callee extracts. Both helpers use Neatlogs' **private** propagator — they never read or replace the global OTel propagator, so this stays isolated from a co-tenant tracer.

[Long code sample left out. It is on the page.]

Use these instead of a bare `opentelemetry.propagate.inject(...)`, which reads the global propagator and writes nothing under isolation. For the full cross-language walkthrough — including a Go or TypeScript peer — see [Distributed Tracing](https://docs.neatlogs.com/sdk/distributed-tracing).

### Supported libraries

Pass these to `instrumentations=[]` (install the matching extra first).

**LLM providers:** `openai`, `azure_openai`, `anthropic`, `google_genai`, `vertex_ai`, `azure_ai_inference`, `bedrock`, `litellm`, `cohere`, `groq`, `mistralai`, `together`, `ollama`, `replicate`, `openrouter`, `portkey`

**Agent frameworks:** `crewai`, `openai_agents`, `pydantic_ai`, `dspy`, `agno`, `google_adk`, `strands`, `autogen`, `haystack`, `llamaindex`, `smolagents`, `hermes`, `claude_agent_sdk`

**Vector databases:** `chromadb`, `pinecone`, `qdrant`, `weaviate`, `milvus`, `elasticsearch`

**Other:** `mcp`, `instructor`, `guardrails`

> **Warning:** **LangChain / LangGraph are not in this list on purpose.** `instrumentations=["langchain"]` has no self-rooting and is not offered — use `neatlogs.langchain_handler()` instead (see [LangChain](https://docs.neatlogs.com/integrations/langchain)). Every other agent framework above self-roots via `instrumentations=[...]` alone.

> **Note:** For CrewAI, `instrumentations=["crewai"]` installs class-level hooks on `Crew.kickoff`, `Task`, `Agent`, `BaseTool.run` and `LLM.call`, so a bare crew gets a full tree with no provider key and no `wrap()`. Use `neatlogs.wrap(...)` on top when you want to bind workflow metadata, or when you run a **Flow** or a **standalone Agent** — those are routed per instance and aren't covered by the key alone.

The install commands, minimum package versions, and important compatibility limits are maintained in the [tested support table](https://docs.neatlogs.com/sdk/supported-libraries). Documentation checks verify that every advertised integration names its actual activation mechanism; a registry key alone is not treated as proof that a provider works.

### init() reference

| Parameter | Type | Default | Description |
| - | - | - | - |
| `api_key` | `str` | `NEATLOGS_API_KEY` env | Project API key. If unset, spans are created but not exported. |
| `endpoint` | `str` | `NEATLOGS_ENDPOINT` env, then `https://ingest.neatlogs.com` | Backend base URL; set to `https://eu.ingest.neatlogs.com` for EU projects. An explicit value wins over the environment variable. Trace export is normalized to `{base_url}/v1/traces`. |
| `workflow_name` | `str` | script filename | Label all traces from this process appear under. |
| `instrumentations` | `list[str]` | — | Libraries to auto-instrument. |
| `tags` | `list[str]` | — | Tags attached to every trace. |
| `user_id` | `str` | — | Operator/service identity (a developer, a service account, a CI job). Propagates to all spans as `user.id`. Distinct from the end-user — see [End-User Identity](https://docs.neatlogs.com/sdk/end-user-identity). |
| `capture_logs` | `bool` | `False` | Capture `neatlogs.log()`, stdlib logging, and `print()` as LOG spans. |
| `log_level` | `str` | `"INFO"` | Minimum stdlib log level to capture. |
| `sample_rate` | `float` | `1.0` | Fraction of traces to export. |
| `flush_interval` | `float` | `5.0` | Seconds between background batch flushes. Lower it for short-lived workers that can't wait; raise it to batch more aggressively. |
| `batch_size` | `int` | `100` | Max spans per export request. |
| `mask` | `callable` | - | Client-side telemetry transform. Sync and awaitable callbacks run at the exporter boundary and must return the item to export. Returning `None` drops the item, as do a callback error, timeout, cancellation, or an invalid return. |
| `pii_enabled` | `bool` | project setting | Override server-side PII redaction. Persisted — the dashboard reflects what you pass. |
| `pii_entities` | `list[str]` | project setting | Which server-side entity categories to redact, e.g. `["PERSON", "EMAIL_ADDRESS"]`. Persisted. Must be a non-empty list of non-blank strings or `init()` raises `ValueError`; omit it to keep the saved selection. |
| `pii_span_types` | `list[str]` | project setting | Limit redaction to specific span kinds. Persisted. |
| `debug` | `bool` | `False` | Verbose diagnostics. Messages from the SDK's `neatlogs` logger go to stdout (level from `NEATLOGS_LOG_LEVEL`, default `INFO`); `debug=True` also sets root logging to `DEBUG` and echoes `neatlogs.log()` calls to stderr. |
| `disable_export` | `bool` | `False` | Build spans but send nothing (useful in tests). `NEATLOGS_DISABLE_EXPORT=true` has the same effect. |
| `isolate` | `bool` | - | Deprecated compatibility option. Neatlogs is always isolated; this option cannot opt into the global provider. |
| `tracer_provider` | `TracerProvider` | - | A private provider you created (but did **not** install as the OTel global). Neatlogs configures and flushes it but does not register it globally or shut it down. |
| `register_shutdown_handlers` | `bool` | `True` | Register bounded signal handling. Set `False` only when the host owns signal handling and calls `shutdown()` itself. |
| `uploads_enabled` | `bool` | `False` | Enable authenticated typed-media and oversized-OTLP uploads; can also be enabled with `NEATLOGS_UPLOADS_ENABLED`. |

`flush_all()` drains the default pipeline and every live secondary Neatlogs client without touching foreign/global providers. For lifecycle guidance see [Flush and Shutdown](https://docs.neatlogs.com/sdk/lifecycle). For PII redaction details see [PII Redaction](https://docs.neatlogs.com/sdk/pii-redaction); to group multi-turn conversations see [Sessions](https://docs.neatlogs.com/sdk/sessions); to attach your app's users to traces see [End-User Identity](https://docs.neatlogs.com/sdk/end-user-identity).

Building in Node.js? See the [TypeScript SDK](https://docs.neatlogs.com/sdk/typescript).

---

## Secondary Clients

https://docs.neatlogs.com/sdk/secondary-clients

Send some traces to a different Neatlogs project entirely, from the same process — without a second init().

> **Note:** Available in all three SDKs: Python `neatlogs.Client` (from `neatlogs>=1.4.19`), TypeScript `Client`, and Go `neatlogs.NewClient`. The examples below use Python; see [TypeScript and Go](https://docs.neatlogs.com/sdk/secondary-clients#typescript-and-go) for their equivalents.

`neatlogs.init()` configures one process-wide export pipeline: one API key, one project, and one `neatlogs.workflow_name` resource label. Calling it again with a *different* project key or workflow name raises a configuration error until you shut the default pipeline down. See [Flush and Shutdown](https://docs.neatlogs.com/sdk/lifecycle#repeated-initialization).

`Client` builds an independent pipeline with its own `TracerProvider`, OTLP exporter, and OpenTelemetry `Resource` (including its own API key and `neatlogs.workflow_name`). Use `Client` whenever one process needs either of these:

- **Traces sent to a different project:** different API key and fully isolated pipeline (for example, one Neatlogs project per tenant).
- **Multiple separately filterable workflows in the same project:** same API key and a different `workflow_name` per client (see [Multiple Workflows in One Codebase](https://docs.neatlogs.com/sdk/multiple-workflows)).

`init()` stays a singleton: one active default pipeline per process. `Client` has no singleton guard, so a multi-tenant or multi-workflow process builds and caches **one `Client` per tenant or workflow**. Additional `Client` instances never disturb the `init()` pipeline or each other.

### When to reach for this — and when not to

- **Different project (different API key) from one process?** Use `Client` with each project's API key (the multi-tenant pattern on this page).
- **Same project, separate filterable workflows in one process?** Create one `Client` per workflow with the same API key. Each `Client` carries its own resource-level `neatlogs.workflow_name`. See [Multiple Workflows in One Codebase](https://docs.neatlogs.com/sdk/multiple-workflows).
- **Same project, only want distinct trace titles under one workflow?** Keep a single `init()` and open a named `WORKFLOW` root (`trace()` / `Trace()`). Those traces share `init()`'s workflow label and do not need a separate `Client`.

### How it works

`neatlogs.Client(...)` builds a fully independent pipeline — its own `TracerProvider`, its own OTLP exporter, its own `LoggerProvider` if you want logs. It does **not** replace or touch whatever `init()` already configured; the two coexist.

```python
import neatlogs

# The process-wide default — unchanged, still just called once.
neatlogs.init(api_key=os.environ["NEATLOGS_API_KEY"], workflow_name="my-service")

# A second, fully isolated project — NOT another init().
tenant_client = neatlogs.Client(
    api_key=tenant_api_key,          # a DIFFERENT project's key
    workflow_name="tenant-123",
)
```

Activate it with `client.activate()` — a context manager that scopes to the current call, not the whole process:

```python
with tenant_client.activate():
    # Everything in here — neatlogs.wrap(), neatlogs.trace(), @neatlogs.span(),
    # neatlogs.log() — routes to tenant_client's pipeline, not the default one.
    client = neatlogs.wrap(OpenAI())
    with neatlogs.trace("handle_request", kind="WORKFLOW"):
        response = client.chat.completions.create(...)

# Outside the block, everything is back to the default init() pipeline.
```

`client.wrap(target)` is a shortcut for the common case — activate, then wrap, in one call:

```python
wrapped = tenant_client.wrap(OpenAI())   # same as: with tenant_client.activate(): neatlogs.wrap(OpenAI())
```

### Isolation is real, not just labeling

`activate()` sets a `contextvars.ContextVar`, so it's scoped correctly per async task and per thread — concurrent requests for *different* tenants, running at the same time in the same process, do not leak into each other's traces. Two clients activated inside two concurrently-running `asyncio` coroutines each only ever see their own spans in their own exporter, never the other's.

This isolation covers everything, not just `wrap()`:

- `neatlogs.wrap(...)` and manual `neatlogs.trace(...)` / `@neatlogs.span(...)` spans
- `neatlogs.log(...)` structured logs (only if the `Client` was constructed with `capture_logs=True`)
- the auto-created `WORKFLOW` root's name, which comes from the active client's own `workflow_name`, not the process default

**Nested/recursive entry points:** if the same logical run can be entered more than once in-process (e.g. a handler invoked directly for the same request it already handles), track the active `WORKFLOW` span — a `ContextVar` works — and reuse it instead of activating the client again, so you get one root instead of a `WORKFLOW`-inside-`WORKFLOW` staircase. Only the outermost call should flush.

### Constructor options

```python
neatlogs.Client(
    api_key=...,              # required unless disable_export=True
    workflow_name=...,        # required
    endpoint="https://ingest.neatlogs.com",  # use https://eu.ingest.neatlogs.com for an EU project
    tags=["prod"],
    capture_logs=False,       # set True to route neatlogs.log() calls too
    batch_size=100,
    flush_interval=5.0,       # seconds
    sample_rate=1.0,          # fraction of traces to export
    mask=None,                # client-side transform, same contract as init(mask=...)
    disable_export=False,     # for tests - build the pipeline without sending anywhere
    tracer_provider=None,     # pass your OWN TracerProvider to own its lifecycle instead
    uploads_enabled=None,     # enable typed-media and oversized-OTLP uploads; falls back to NEATLOGS_UPLOADS_ENABLED
)
```

Python and TypeScript `Client` instances do not read `NEATLOGS_ENDPOINT`; pass `endpoint` explicitly when the project is not in the US region. A Go client falls back to `NEATLOGS_ENDPOINT` like `Init` does.

### Lifecycle

Each `Client` manages its own flush/shutdown, independent of the default pipeline and of every other `Client`:

```python
tenant_client.flush()      # flush only this client's buffered spans/logs
tenant_client.shutdown()   # flush + close this client only — others keep running
```

A `Client` also registers its own `atexit` shutdown hook, so it flushes on normal process exit even if you never call `shutdown()` explicitly - same safety net `init()` already gives you for the default pipeline. In a long-running process, still call `flush()` explicitly at the end of each run - `atexit` only fires at process exit, so relying on it alone delays visibility until the whole process shuts down.

### TypeScript and Go

TypeScript's `Client` takes the same core options in camelCase (`apiKey`, `workflowName`, `endpoint`, `tags`, `captureLogs`, `batchSize`, `flushInterval`, `sampleRate`, `mask`, `disableExport`). Activate it around each execution with a callback, and await `shutdown()` when the destination is no longer needed:

[Long code sample left out. It is on the page.]

Go's `neatlogs.NewClient(ctx, cfg)` builds an independent pipeline from a `Config`. Bind it to a context with `neatlogs.WithClient(ctx, client)` (or `client.Context(ctx)`); every wrapper and span helper that receives that context routes to the client. Clients never install signal handlers.

```go
tenant, err := neatlogs.NewClient(ctx, neatlogs.Config{
    APIKey:       tenantAPIKey,
    WorkflowName: "tenant-123",
})
if err != nil {
    return err
}
defer tenant.Shutdown(context.Background())

ctx = neatlogs.WithClient(ctx, tenant)
ctx, _, end := neatlogs.Trace(ctx, "handle_request")
defer end()
```

Each TypeScript and Go client has its own `flush()`/`Flush(ctx)` and `shutdown()`/`Shutdown(ctx)`. TypeScript's `flushAll()` drains every registered client; Go has no process-wide flush. See [Flush and Shutdown](https://docs.neatlogs.com/sdk/lifecycle).

### See also

- [Multiple Workflows in One Codebase](https://docs.neatlogs.com/sdk/multiple-workflows) — using one `Client` per workflow (with the same API key) or separate processes to get distinct filterable workflows.
- [Workflow Name](https://docs.neatlogs.com/sdk/workflow-name) - the process-wide default label that `init()` sets.

---

## Sessions

https://docs.neatlogs.com/sdk/sessions

Group multiple traces from one conversation under a single session.

A **session** groups multiple traces from the same conversation together in the dashboard. Each turn of a chat is its own trace; a session links those turns so you can view the whole conversation as a timeline.

```text
End-user  →  Session  →  Trace  →  Span
              (a conversation)   (one turn)
```

Grouping turns into a session is what makes conversation-level questions answerable: how long a conversation runs, how many turns it takes to resolve, what it costs end-to-end, whether it succeeded or was abandoned — and, when a customer reports an issue, replaying their exact conversation instead of hunting through disconnected traces. Pair a session with an [end-user](https://docs.neatlogs.com/sdk/end-user-identity) and those metrics roll up per customer and segment.

#### When to use sessions

Sessions are for **multi-turn applications**: chatbots, voice assistants, agents where a user sends several messages and each message triggers a new run. For a single-run script or batch job, you don't need a session, the trace is its own session.

#### You pass the session id

Each turn is a separate trace. Neatlogs has no way to infer that two traces belong to the same conversation, only your app knows that. So **you pass a `session_id`** (use your own conversation / thread id) and pass the **same value on every turn**. Traces sharing a `session_id` are grouped under one session.

> **Note:** If you don't pass a `session_id`, the backend sets `session_id = trace_id` — the trace becomes its own single-turn session. Nothing breaks; the turns just won't group. **Passing the same `session_id` across turns is what makes a multi-turn conversation.**

Where you pass it depends on how you instrument, set it on the **trace root** if you have one, or via `identify()` if you only use the neatlogs wrapper.

#### Session lineage and discovery fields

When one session is created from another - for example, a parent agent delegates work to a child agent - TypeScript and Go can record the immediate parent session ID. They can also record which product feature and which application entry point started the session. These are fixed SDK fields, not an arbitrary object. The Python SDK does not expose them yet.

```typescript tab="TypeScript"
await neatlogs.identify({
  sessionId: 'child_123',
  parentSessionId: 'parent_456',
  sessionFeatureName: 'support_chat',
  sessionEntryPoint: 'slack',
}, async () => {
  await agent.run(message);
});
```

```go tab="Go"
ctx = neatlogs.Identify(ctx, neatlogs.IdentifyOptions{
    SessionID:          "child_123",
    ParentSessionID:    "parent_456",
    SessionFeatureName: "support_chat",
    SessionEntryPoint:  "slack",
})
```

These are root-owned fields, recorded on the root span as `neatlogs.session.parent_id`, `neatlogs.session.feature.name`, and `neatlogs.session.entry_point`, and preserved on the trace completion marker. A blank parent, or a parent equal to the current session, is ignored. TypeScript's `trace()` and `span()` accept the same three options on a root you open yourself.

#### On the trace root (decorator / `trace`)

If you open the root yourself as a `WORKFLOW` decorator or a root-level `trace()`, pass `session_id` there. This is the common case.

```python tab="Python"
# Decorator root
@neatlogs.span(kind="WORKFLOW", session_id=f"conv_{conversation_id}")
def handle_turn(message):
    return agent.run(message)

# or a trace() context manager
with neatlogs.trace("chat_turn", session_id=f"conv_{conversation_id}"):
    agent.run(message)
```

```typescript tab="TypeScript"
// Decorator root
const handleTurn = span(
  { kind: 'WORKFLOW', sessionId: `conv_${conversationId}` },
  async (message) => agent.invoke(message),
);

// or a trace() wrapper
await trace({ name: 'chat_turn', sessionId: `conv_${conversationId}` }, async () => {
  await agent.invoke(message);
});
```

```go tab="Go"
// Identify binds the session onto the context; Trace opens a root that reads it.
ctx = neatlogs.Identify(ctx, neatlogs.IdentifyOptions{
    SessionID: fmt.Sprintf("conv_%s", conversationID),
})
ctx, span, end := neatlogs.Trace(ctx, "chat_turn")
defer end()
// ... run the turn under ctx ...
```

Call this once **per turn** with the same `session_id` and the per-turn traces group into one session.

#### Wrapper-only code: `identify()`

If you only wrap an LLM client and don't open a root yourself, there is no decorator on which to put `session_id`. Use `identify()` to bind the session for the duration of a turn. The parentless `LLM` root in Python/TypeScript—or the generated workflow root in Go—picks it up.

```python tab="Python"
client = neatlogs.wrap(OpenAI())

# At the top of each turn's handler:
with neatlogs.identify(session_id=f"conv_{conversation_id}"):
    client.chat.completions.create(...)   # the LLM root inherits the session
```

```typescript tab="TypeScript"
const client = wrapOpenAI(new OpenAI());

await neatlogs.identify({ sessionId: `conv_${conversationId}` }, async () => {
  await client.chat.completions.create(...);   // the LLM root inherits the session
});
```

> **Note:** `identify()` is backed by context propagation so it flows across `await`/async boundaries within a turn. Set it at the start of each request/turn — it does not carry across separate requests or processes, so re-supply it every turn. (Go uses `ctx`; see below.)

> **Note:** Use the **latest SDK version** — `identify()` reaches every trace root, including the ones opened by framework integrations (LangChain, OpenAI Agents, CrewAI, Strands, …). Older versions attached identity only to roots you opened yourself, so on those you'd wrap the call in `trace(session_id=…, end_user_id=…)` instead.

#### Go: one mechanism for every path

In Go, `neatlogs.Identify(ctx, ...)` is the **only** thing you call — it binds identity onto `ctx`, and any root span created under that context picks it up. That includes `neatlogs.Trace`, the `WrapGenAI` auto-root, and the explicit span helpers (`StartLLMSpan`, `StartRetrieverSpan`, `StartToolSpanFromHeaders`). Just pass the `Identify`-derived `ctx` into whatever runs the turn:

```go tab="Manual Trace"
ctx = neatlogs.Identify(ctx, neatlogs.IdentifyOptions{SessionID: "conv_42", EndUserID: "u_7"})
ctx, span, end := neatlogs.Trace(ctx, "chat_turn")
defer end()
runTurn(ctx)
```

```go tab="WrapGenAI"
gc := nlgenai.WrapGenAI(client) // from contrib/genai
ctx = neatlogs.Identify(ctx, neatlogs.IdentifyOptions{SessionID: "conv_42", EndUserID: "u_7"})
gc.GenerateContent(ctx, "gemini-2.5-flash", contents, nil) // auto-root inherits identity
```

```go tab="StartLLMSpan"
// Direct provider call — the auto-root inherits the identity from ctx.
ctx = neatlogs.Identify(ctx, neatlogs.IdentifyOptions{SessionID: "conv_42", EndUserID: "u_7"})
_, llm := neatlogs.StartLLMSpan(ctx, neatlogs.LLMCallOptions{Provider: "openai", Model: "gpt-5.5", Messages: msgs})
defer llm.End()
```

> **Note:** `identify()` is backed by context propagation so it flows across `await`/async boundaries within a turn. Set it at the start of each request/turn — it does not carry across separate requests or processes, so re-supply it every turn.

#### Multi-turn example

Three turns of one conversation, grouped under `conv_42`:

```python tab="Python"
for message in conversation:
    with neatlogs.trace("chat_turn", session_id="conv_42"):
        agent.run(message)
# → 3 traces, one session (conv_42), shown as a timeline in the dashboard
```

```typescript tab="TypeScript"
for (const message of conversation) {
  await trace({ name: 'chat_turn', sessionId: 'conv_42' }, async () => {
    await agent.invoke(message);
  });
}
```

```go tab="Go"
for _, message := range conversation {
    turnCtx := neatlogs.Identify(ctx, neatlogs.IdentifyOptions{SessionID: "conv_42"})
    turnCtx, _, end := neatlogs.Trace(turnCtx, "chat_turn")
    runTurn(turnCtx, message)
    end()
}
```

#### End-user goes alongside

A conversation usually belongs to one **end-user**. Set `end_user_id` in the same place you set `session_id`, see [End-User Identity](https://docs.neatlogs.com/sdk/end-user-identity).

#### Browser SDK

The [browser SDK](https://docs.neatlogs.com/sdk/browser) (`neatlogs/browser`) takes a first-class `sessionId` — set it once on the client (per conversation) or per call. Every trace sharing the value groups into one session.

```typescript
const nl = new Neatlogs({
  apiKey: 'nlw_...',
  project: 'my-app',
  sessionId: conversationId,   // same id for every turn
  endUserId: 'u_812',          // the person in this conversation
});

// each turn is its own trace; all share `sessionId`
await nl.trackAI({ name: 'chat', model: 'gpt-4o', input: turn1, output: reply1 });
await nl.trackAI({ name: 'chat', model: 'gpt-4o', input: turn2, output: reply2 });

// or per call (overrides the client default):
await nl.trackAI({ name: 'chat', model: 'gpt-4o', input, output, sessionId: 'conv_42' });
```

#### HTTP API

Sending traces over plain [HTTP `/v1/trace`](https://docs.neatlogs.com/sdk/http-injection) (no SDK)? Put the session id on the **root** object's `attributes` as the canonical key:

```json
{
  "name": "chat_turn",
  "project": "my-app",
  "attributes": {
    "neatlogs.session.id": "conv_42",
    "neatlogs.end_user.id": "u_812"
  },
  "children": [ { "name": "answer", "kind": "LLM", "model": "gpt-4o" } ]
}
```

Post one such trace per turn with the same `neatlogs.session.id` to build a multi-turn session.

#### Reference

| | Python | TypeScript | Go |
| - | - | - | - |
| On the root | `trace(session_id=)` · `@span(session_id=)` | `trace({sessionId})` · `span({sessionId})` | `Identify(ctx, IdentifyOptions{SessionID})` then `Trace(ctx, name)` |
| Wrapper-only | `with identify(session_id=)` | `identify({sessionId}, fn)` | `Identify(ctx, IdentifyOptions{SessionID})` (same) |
| Canonical attribute | `neatlogs.session.id` (root span) | same | same |
| Parent lineage | not available | `parentSessionId` | `ParentSessionID` |
| Feature and entry point | not available | `sessionFeatureName` · `sessionEntryPoint` | `SessionFeatureName` · `SessionEntryPoint` |

Related: [End-User Identity](https://docs.neatlogs.com/sdk/end-user-identity) · [Chatbot Sessions guide](https://docs.neatlogs.com/guides/chatbot-sessions)

---

## Span Kinds

https://docs.neatlogs.com/sdk/span-kinds

The semantic labels that tell Neatlogs what role each span plays in your application.

Every span carries a **kind** that tells Neatlogs what the span represents. The dashboard uses kinds to render the right visualizations, compute the right metrics, and group spans meaningfully in the trace tree.

A parentless `WORKFLOW`, `CHAIN`, `AGENT`, `MCP_TOOL`, or `LLM` can anchor a trace. Other kinds must have a root. Current Python and TypeScript manual APIs add one `WORKFLOW` parent automatically for a standalone non-root span; nested spans keep their existing parent and are never double-wrapped.

> **Warning:** **`@span` vs `trace()`.** The `@neatlogs.span()` decorator accepts these kinds: `WORKFLOW`, `AGENT`, `CHAIN`, `TOOL`, `RETRIEVER`, `EMBEDDING`, `GUARDRAIL`, `MCP_TOOL`, and `EVALUATOR`. The kinds `RERANKER`, `VECTOR_STORE`, and `LLM` are **not** accepted by `@span()` - create them with the `with neatlogs.trace(name, kind="...")` context manager instead (shown below). `LLM` spans are normally produced by [auto-instrumentation](https://docs.neatlogs.com/sdk/python#auto-instrumentation), so you rarely create them by hand. Python's `@span()` also accepts `MEMORY`; TypeScript's `span()` does not.

#### All Span Kinds

| Kind | Use for | Created by |
| - | - | - |
| `WORKFLOW` | Top-level entry point for one complete agent run or request | `@span` / `trace()` |
| `AGENT` | An autonomous unit that reasons and decides what to do next | `@span` / `trace()` |
| `CHAIN` | A deterministic sequence of steps with a fixed execution order | `@span` / `trace()` |
| `TOOL` | A single callable action invoked by an agent | `@span` / `trace()` |
| `RETRIEVER` | A document or chunk retrieval step | `@span` / `trace()` |
| `EMBEDDING` | A vector embedding generation step | `@span` / `trace()` |
| `GUARDRAIL` | A safety, policy, or content-moderation check | `@span` / `trace()` |
| `MCP_TOOL` | A tool called via the Model Context Protocol | `@span` / `trace()` |
| `LLM` | A call to a language model | auto-instrumentation / `wrap()`; `trace()` for manual |
| `RERANKER` | A step that re-scores retrieved documents | `trace()` |
| `VECTOR_STORE` | A direct vector database operation | `trace()` / auto-instrumentation |
| `TASK` | A discrete unit of work — a CrewAI task, or an async batch-job submission | frameworks (auto); `wrap()`ed `batches.create` |
| `EVALUATOR` | An evaluation or scoring step | `@span` / `trace()`; frameworks (auto) |
| `HTTP` | An actionable HTTP failure received from legacy or external telemetry | compatibility only; NeatLogs SDKs do not create HTTP spans |
| `LOG` | A structured log line captured inside a span | `neatlogs.log()` |

The "Created by" column shows how each kind is produced. The nine kinds marked `@span` / `trace()` are the ones you create directly on your own code with `@neatlogs.span(kind="...")` (Python) or `span({ kind })` (TypeScript). `EVALUATOR` is exported as `EVALUATOR` from Python SDK 1.4.25; earlier Python releases reported it as `UNKNOWN`. `LLM`, `RERANKER`, and `VECTOR_STORE` are created with `with neatlogs.trace(name, kind="...")` (or come from auto-instrumentation); `TASK` and `LOG` are produced automatically. `HTTP` is reserved for actionable failures received through legacy or external telemetry and cannot be enabled through a NeatLogs SDK.

---

#### Which layer emits which kind

A span's kind is the **semantic role of the operation being recorded** — not a free choice. Each source can only honestly label what it actually observes, so the kinds you'll see depend on *where* a span comes from. This is the key to knowing when you need to add a `@span` yourself versus relying on a wrapper.

| Layer | What it observes | Kinds it emits |
| - | - | - |
| **Provider client** — `wrap(OpenAI())`, `wrapAnthropic`, `wrapBedrock`, Vertex, Azure, OpenRouter, … | one provider call at a time | `LLM` (chat / messages / completions), `EMBEDDING` (embeddings), `RERANKER` (rerank), `TASK` (async **batch-job** submission, e.g. `batches.create` — not an inference call) |
| **Framework** — `wrap()` / `instrumentations` for CrewAI, LangChain, OpenAI Agents, Agno, … | the whole orchestration | the provider kinds **plus** `WORKFLOW`, `AGENT`, `CHAIN`, `TOOL`, `GUARDRAIL`, `TASK` — because a framework genuinely *runs* an agent, a task, a tool |
| **Your code** - `@neatlogs.span(...)` / `with neatlogs.trace(...)` | your intent | any of the nine `@span` kinds (or `LLM` / `RERANKER` / `VECTOR_STORE` via `trace()`) |
| **Other libraries** — supported vector DBs and the `guardrails` package | retrieval / storage / checks | `RETRIEVER`, `VECTOR_STORE`, `GUARDRAIL` |

So a direct-provider wrapper isn't *limited* — it emits **exactly** the kinds that exist at its layer. A raw OpenAI client only ever makes a model call, an embedding, a rerank, or a batch submission; it has no "agent step" or "tool execution" to label, because those happen in **your** code or in a **framework**. That's why:

- **`TOOL` spans come from your code, not the LLM wrapper.** A provider call returns a tool-*call request* in its response; **your** function then executes the tool. Wrap that function with `@neatlogs.span(kind="TOOL")` (Python) or `traceTool(...)` from the provider subpath (TypeScript, e.g. `import { traceTool } from 'neatlogs/openai'`) to capture it.
- **Structural kinds (`WORKFLOW` / `AGENT` / `CHAIN`) come from your code or a framework.** The provider client sees one call at a time and knows nothing about your app's shape. A lone provider `LLM` call is itself root-eligible; non-root provider operations receive a single workflow boundary so they render, but anything richer is yours to declare.
- **Frameworks emit the widest set** because they orchestrate — CrewAI knows when it's running an agent versus a task; a raw client doesn't.

> **Note:** Rule of thumb: if the kind describes **a provider operation** (`LLM`, `EMBEDDING`, `RERANKER`), a wrapper captures it for free. If it describes **your application's structure or your own tools** (`WORKFLOW`, `AGENT`, `CHAIN`, `TOOL`), you add it with `@span` / `trace()`. If it describes **another library** (`RETRIEVER`, `VECTOR_STORE`, `GUARDRAIL`), that library's instrumentation captures it.

---

#### WORKFLOW

The outermost boundary of one complete agent run or request. Think of it as "one unit of work": everything inside appears as a nested subtrace in the dashboard.

```python
@neatlogs.span(kind="WORKFLOW")
def handle_request(user_input: str):
    ...
```

Or as a context manager wrapping a graph execution:

```python
with neatlogs.trace("customer_support_run", kind="WORKFLOW"):
    result = graph.invoke({"input": user_input})
```

---

#### AGENT

An autonomous unit that reasons over inputs and decides what action to take: LangGraph nodes, CrewAI agents, custom reasoning loops.

```python
@neatlogs.span(kind="AGENT", name="research_agent", role="Researcher")
def research_agent(state: dict) -> dict:
    ...
```

---

#### CHAIN

A pipeline function with a fixed sequence of steps. Unlike an agent, a chain doesn't decide. It executes steps in order.

```python
@neatlogs.span(kind="CHAIN", name="rag_pipeline")
def rag_pipeline(query: str) -> str:
    docs = retrieve(query)
    reranked = rerank(query, docs)
    return generate(query, reranked)
```

> **Note:** **WORKFLOW vs CHAIN**: Use `WORKFLOW` for agent entry points and top-level invocations. Use `CHAIN` for sub-pipelines that always run the same steps in the same order with no autonomous decision-making.

---

#### TOOL

A single callable action invoked by an agent: API call, database lookup, calculation. Use the `tool_name` parameter to label the tool in the dashboard.

```python
@neatlogs.span(kind="TOOL", name="check_order_status", tool_name="check_order_status")
def check_order_status(order_id: str) -> dict:
    ...
```

---

#### RETRIEVER

A document or chunk fetch step. **If you use a supported vector database** (Chroma, Pinecone, Qdrant, Weaviate, Milvus, OpenSearch, Elasticsearch, Redis, Marqo), the retrieval span is captured automatically. No code changes needed. Add a manual `RETRIEVER` span only for custom retrieval logic that isn't covered by a supported library (e.g., a proprietary search API or a custom keyword search).

**Attributes to set:**

| Attribute | Type | Description |
| - | - | - |
| `neatlogs.retriever.query` | `str` | The search query |
| `neatlogs.retriever.top_k` | `int` | Number of results requested |
| `neatlogs.retriever.documents` | `str` (JSON) | Retrieved documents as a JSON array |

`neatlogs.retriever.*` is the canonical namespace across every SDK and ingest
transport. The older `neatlogs.retrieval.*` spelling is accepted only as a
backward-compatible input alias.

```python
import json
import neatlogs

with neatlogs.trace("retrieve_docs", kind="RETRIEVER") as span:
    span.set_attribute("neatlogs.retriever.query", query)
    span.set_attribute("neatlogs.retriever.top_k", top_k)
    docs = my_custom_search(query, top_k=top_k)
    span.set_attribute("neatlogs.retriever.documents", json.dumps(docs))
```

---

#### RERANKER

A step that re-scores and re-orders retrieved documents. If your framework (LangChain, LlamaIndex, Haystack) includes a built-in reranker component, it may be captured automatically through framework instrumentation. For custom or standalone rerankers, add a manual span.

**Attributes to set:**

| Attribute | Type | Description |
| - | - | - |
| `neatlogs.reranker.query` | `str` | The original search query |
| `neatlogs.reranker.top_k` | `int` | Number of results to keep after reranking |
| `neatlogs.reranker.model_name` | `str` | Reranker model name (optional) |
| `neatlogs.reranker.input_documents` | `str` (JSON) | Documents before reranking |
| `neatlogs.reranker.output_documents` | `str` (JSON) | Documents after reranking |

```python
import json
import neatlogs

with neatlogs.trace("rerank", kind="RERANKER") as span:
    span.set_attribute("neatlogs.reranker.query", query)
    span.set_attribute("neatlogs.reranker.top_k", top_n)
    span.set_attribute("neatlogs.reranker.model_name", "cohere-rerank-v3")
    span.set_attribute("neatlogs.reranker.input_documents", json.dumps(docs))
    reranked = reranker.rerank(query, docs, top_n=top_n)
    span.set_attribute("neatlogs.reranker.output_documents", json.dumps(reranked))
```

---

#### EMBEDDING

A vector embedding generation step. **If you use a supported embedding provider** (OpenAI, Cohere, etc.) through auto-instrumentation, embeddings are captured automatically. Add a manual `EMBEDDING` span only for custom embedding implementations.

```python
@neatlogs.span(kind="EMBEDDING")
def embed_documents(texts: list[str]) -> list[list[float]]:
    ...
```

---

#### GUARDRAIL

A safety, policy, or content-moderation check. If you use the `guardrails` library, set `instrumentations=["guardrails"]` for automatic capture. For custom guardrail logic, decorate with `@span(kind="GUARDRAIL")` or use `trace()` and set these attributes:

| Attribute | Type | Description |
| - | - | - |
| `neatlogs.guardrail.input` | `str` | Content being checked |
| `neatlogs.guardrail.passed` | `bool` | Whether the check passed |
| `neatlogs.guardrail.output` | `str` | Validation result or failure reason |

```python
import neatlogs

with neatlogs.trace("validate_content", kind="GUARDRAIL") as span:
    span.set_attribute("neatlogs.guardrail.input", response_text)
    passed, message = run_safety_check(response_text)
    span.set_attribute("neatlogs.guardrail.passed", passed)
    span.set_attribute("neatlogs.guardrail.output", message)
```

---

#### VECTOR_STORE

A direct vector database operation: inserting, indexing, or querying vectors. **If you use a supported vector database** (Chroma, Pinecone, Qdrant, Weaviate, Milvus, OpenSearch, Elasticsearch, Redis, Marqo), `VECTOR_STORE` spans are created automatically when you add or index documents. All relevant attributes (collection name, embedding model, vector dimension, similarity metric) are captured and sent to the backend automatically.

For custom vector store implementations, use `with neatlogs.trace(name, kind="VECTOR_STORE")` and set these attributes manually (`VECTOR_STORE` is not accepted by `@span()`). These are the same fields the supported libraries populate automatically:

| Attribute | Type | Description |
| - | - | - |
| `neatlogs.vectordb.index_name` | `str` | Name of the vector index or collection |
| `neatlogs.vectordb.embedding_model` | `str` | Embedding model used to create the vectors |
| `neatlogs.vectordb.vector_dimension` | `int` | Dimension of the stored vectors |
| `neatlogs.vectordb.similarity_algorithm` | `str` | Distance metric (e.g., cosine, dot_product) |

```python
import neatlogs

with neatlogs.trace("index_documents", kind="VECTOR_STORE") as span:
    span.set_attribute("neatlogs.vectordb.index_name", "support_kb")
    span.set_attribute("neatlogs.vectordb.embedding_model", "text-embedding-3-small")
    span.set_attribute("neatlogs.vectordb.vector_dimension", 1536)
    my_custom_store.upsert(docs)
```

---

#### MCP_TOOL

A tool exposed or called via the Model Context Protocol. Use `@span(kind="MCP_TOOL", tool_name="...")` to decorate MCP server tool handlers:

```python
@neatlogs.span(kind="MCP_TOOL", name="get_time", tool_name="get_time")
def get_time() -> str:
    ...

@neatlogs.span(kind="MCP_TOOL", name="store_data", tool_name="store_data")
def store_data(key: str, value: str) -> str:
    ...
```

If you use the `mcp` instrumentation (`instrumentations=["mcp"]`), MCP calls from client-side are captured automatically.

---

#### Prompt Tracking

To capture the prompt template and variable values for an LLM call, wrap the **smallest unit** containing the LLM invocation with `neatlogs.trace(kind="LLM", system_prompt_template=..., user_prompt_template=...)`:

[Long code sample left out. It is on the page.]

Neatlogs captures the template structure and the compiled variable values (`question=...`) and links them to the resulting LLM span. Place the `trace(kind="LLM", ...)` block as close to the actual LLM call as possible, not at the top-level function.

> **Note:** `SystemPromptTemplate` is the canonical name; `PromptTemplate` and the
> `prompt_template=` keyword are kept as backward-compatible aliases. New code
> should use `SystemPromptTemplate` + `system_prompt_template=`.

See [Prompt Templates](https://docs.neatlogs.com/sdk/prompt-templates) for multi-template patterns and the managed `PromptClient`.

---

## Python Auto-Instrumentation

https://docs.neatlogs.com/sdk/supported-libraries

Documented Python instrumentation keys, install commands, and version requirements.

This page describes Python auto-instrumentation in the latest published stable `neatlogs` release on Python 3.10–3.14. On Python 3.14, `neatlogs` does not install the OpenInference adapters for CrewAI and Instructor. TypeScript does not accept instrumentation keys; use its [explicit integration table](https://docs.neatlogs.com/sdk/typescript#supported-libraries). Go currently provides explicit helpers and the [Gemini wrapper](https://docs.neatlogs.com/sdk/go#capturing-gemini-calls--wrapgenai).

Pass a documented Python key to `instrumentations` in `neatlogs.init()`. Install the matching extra first (or the library itself — the extra pins a compatibility baseline).

```python
neatlogs.init(
    instrumentations=["openai", "chromadb"],
    api_key="...",
)
```

> **Note:** Many of these libraries also work with `neatlogs.wrap(client)` instead of an `instrumentations` key — `wrap()` has no import-order rule. See the [Python SDK](https://docs.neatlogs.com/sdk/python) and per-library [Integrations](https://docs.neatlogs.com/integrations) for runnable examples.

### LLM providers

| Key | Install | Notes |
| - | - | - |
| `openai` | `pip install "neatlogs[openai]"` | `openai>=1.0.0`. Also covers `AzureOpenAI`. |
| `azure_openai` | `pip install "neatlogs[azure-openai]"` | `openai>=1.0.0` |
| `azure_ai_inference` | `pip install "neatlogs[azure-ai-inference]"` | Azure AI Inference SDK. Required when CrewAI dispatches to Azure. |
| `anthropic` | `pip install "neatlogs[anthropic]"` | `anthropic>=0.75.0` |
| `google_genai` | `pip install "neatlogs[google-genai]"` | `google-genai>=1.55.0`. Construct the client **after** `init()`. |
| `google_generativeai` | — | Legacy `google.generativeai` SDK. |
| `vertex_ai` | `pip install "neatlogs[vertex-ai]"` | Vertex AI via the `google-genai` SDK in Vertex mode. |
| `vertexai` | `pip install "neatlogs[vertexai]"` | `google-cloud-aiplatform>=1.38.0` |
| `bedrock` | `pip install "neatlogs[bedrock]"` | `boto3>=1.42.11` |
| `litellm` | `pip install "neatlogs[litellm]"` | `litellm>=1.80.11` |
| `cohere` | — | Cohere SDK. |
| `groq` | `pip install "neatlogs[groq]"` | `groq>=0.37.1` |
| `mistralai` | `pip install "neatlogs[mistralai]"` | `mistralai>=1.0.0` |
| `together` | — | Together AI. |
| `ollama` | — | Local Ollama models. |
| `replicate` | — | Replicate. |
| `openrouter` | — | OpenRouter (also via `neatlogs.wrap`). |
| `huggingface_hub` | — | Hugging Face Hub inference. |
| `alephalpha` | — | Aleph Alpha. |
| `watsonx` | — | IBM watsonx. |
| `sagemaker` | — | AWS SageMaker. |
| `portkey` | `pip install "neatlogs[portkey]"` | `portkey-ai>=1.0.0` |

### Agent frameworks

> **Warning:** **LangChain / LangGraph are not in this table on purpose.** `instrumentations=["langchain"]` has no self-rooting and is not offered — use `neatlogs.langchain_handler()` instead. Install with `pip install "neatlogs[langchain]"` (the package extra name is unrelated to the removed instrumentations key). See [LangChain](https://docs.neatlogs.com/integrations/langchain).

| Key | Install | Notes |
| - | - | - |
| `crewai` | `pip install "neatlogs[crewai]"` (or `pip install neatlogs crewai`) | Class-level hooks cover crew/agents/tasks/tools/LLM on crewai 0.130.x–1.15.x, so a bare crew traces fully. Add `neatlogs.wrap(...)` for workflow metadata, or for a Flow / standalone Agent. |
| `openai_agents` | `pip install "neatlogs[openai-agents]"` | `openai-agents>=0.6.5` |
| `pydantic_ai` | `pip install "neatlogs[pydantic-ai]"` | `pydantic-ai>=0.7.5` |
| `dspy` | `pip install "neatlogs[dspy]"` | `dspy>=2.6.13` (OpenInference; silent no-op below this — use `wrap()` instead). |
| `agno` | `pip install "neatlogs[agno]"` | `agno>=2.3.13` |
| `google_adk` | `pip install "neatlogs[google-adk]"` | `google-adk>=1.14.1` |
| `strands` | `pip install "neatlogs[strands]"` | `strands-agents>=1.19.0` (also `neatlogs.strands_hooks(agent)`). |
| `autogen` | `pip install "neatlogs[autogen-agentchat]"` | `autogen-agentchat>=0.4.0` |
| `haystack` | `pip install "neatlogs[haystack]"` | `haystack-ai>=2.0.0` |
| `llamaindex` | `pip install "neatlogs[llama-index]"` | `llama-index>=0.14.10` |
| `smolagents` | `pip install "neatlogs[smolagents]"` | `smolagents>=1.0.0` |
| `hermes` | `pip install "neatlogs[hermes]"` | `hermes-agent>=0.15.1`; Python 3.11+ (the extra installs nothing on 3.10). |
| `claude_agent_sdk` | `pip install neatlogs claude-agent-sdk` | Also available as `neatlogs.wrap(claude_agent_sdk)`. See the [Claude Agent SDK integration](https://docs.neatlogs.com/integrations/claude-agent-sdk). |
| `beeai` | — | BeeAI framework. |
| `pipecat` | — | Pipecat voice agents. |
| `promptflow` | — | Microsoft Promptflow. |

> **Note:** **CrewAI:** `instrumentations=["crewai"]` is a valid zero-touch path for a bare Crew and does not need a provider key. Prefer `neatlogs.wrap(crew)` when you want workflow metadata; `wrap()` is required for a Flow or standalone Agent. Do not combine CrewAI with a provider instrumentation key—the CrewAI hook already patches `LLM.call`. See the [CrewAI integration](https://docs.neatlogs.com/integrations/crewai).

### Vector databases

| Key | Install | Notes |
| - | - | - |
| `chromadb` | `pip install "neatlogs[langchain]"` (bundled) or `chromadb` | Auto-instrumented when installed. |
| `pinecone` | — | Auto-instrumented when installed. |
| `qdrant` | — | Auto-instrumented when installed. |
| `weaviate` | — | Auto-instrumented when installed. |
| `milvus` | `pip install "neatlogs[milvus]"` | `pymilvus>=2.4.0,<2.5.0` |
| `elasticsearch` | — | Auto-instrumented when installed. |
| `redis` | — | Auto-instrumented when installed (vector search). |
| `marqo` | — | Auto-instrumented when installed. |

> **Note:** If you use LangChain retrievers wrapping these (common for RAG), the `langchain_handler()` callback already captures the retrieval spans — a dedicated vector-DB key is only needed when you call the DB client directly.

### Other

| Key | Install | Notes |
| - | - | - |
| `mcp` | `pip install "neatlogs[mcp]"` | `mcp>=1.0.0`. Model Context Protocol tools. |
| `instructor` | `pip install "neatlogs[instructor]"` | `instructor>=1.0.0` |
| `guardrails` | `pip install "neatlogs[guardrails]"` | `guardrails-ai>=0.4.0` |

> **Warning:** A library version below its instrumentor's minimum may **silently emit no spans** (notably `dspy` < 2.6.13). If a provider isn't traced, check the version, confirm the key is in `instrumentations=[]`, and ensure `init()` runs before the import. See [Python SDK → Auto-instrumentation](https://docs.neatlogs.com/sdk/python#auto-instrumentation).

---

## Tags

https://docs.neatlogs.com/sdk/tags

Attach labels to every trace for filtering and grouping in the dashboard.

Tags are free-form string labels attached to every trace produced by an `init()` call (`Init` in Go). Use them to filter and group traces in the Neatlogs dashboard without changing your `workflow_name`.

#### Setting Tags

Pass a list of strings to `neatlogs.init()`:

```python tab="Python"
neatlogs.init(
    api_key=os.environ["NEATLOGS_API_KEY"],
    workflow_name="customer-support",
    tags=["production", "v2.1", "team-search"],
)
```

```typescript tab="TypeScript"
await init({
  apiKey: process.env.NEATLOGS_API_KEY,
  workflowName: 'customer-support',
  tags: ['production', 'v2.1', 'team-search'],
});
```

```go tab="Go"
shutdown, err := neatlogs.Init(ctx, neatlogs.Config{
    APIKey:       os.Getenv("NEATLOGS_API_KEY"),
    WorkflowName: "customer-support",
    Tags:         []string{"production", "v2.1", "team-search"},
})
```

All traces from this process will carry these tags. The SDK sends them as one comma-separated `neatlogs.tags` resource attribute, so do not put commas inside a tag.

#### Common Use Cases

| Tag purpose | Examples |
| - | - |
| Environment | `"production"`, `"staging"`, `"dev"` |
| Release version | `"v2.1"`, `"release-42"` |
| Team or owner | `"team-search"`, `"platform"` |
| Experiment | `"experiment-a"`, `"prompt-v3"` |
| Feature flag | `"new-retriever"`, `"gpt-4o-mini"` |

#### Tags vs Workflow Name

- **`workflow_name`** identifies the application or feature area. It stays the same across deployments.
- **`tags`** change between deployments, experiments, or environments. Use them for anything that varies run-to-run.

```python
# Don't encode environment in workflow_name
neatlogs.init(workflow_name="customer-support-prod")  # wrong

# Use tags for environment, workflow_name for the app
neatlogs.init(workflow_name="customer-support", tags=["production"])  # right
```

---

## TypeScript SDK

https://docs.neatlogs.com/sdk/typescript

Install, initialize, and instrument TypeScript/Node.js LLM and agent apps with Neatlogs.

The TypeScript SDK installs from npm as `neatlogs`. Use the latest published stable release. Wrap the AI clients you already use, add spans to your own functions, and track prompt templates — with an idiomatic, fully-async TypeScript API. This page covers everything from install to the full `init()` reference; use the contents on the right to jump around.

> **Note:** New to tracing? A **trace** is the record of one run of your app; a **span** is one step inside it (an LLM call, a tool call). You **instrument** once, then read traces in the dashboard. See [Traces, spans and sessions](https://docs.neatlogs.com/docs/core-concepts/traces-spans-sessions).

### Install

```bash tab="npm"
npm install neatlogs@latest
```

```bash tab="pnpm"
pnpm add neatlogs@latest
```

```bash tab="yarn"
yarn add neatlogs@latest
```

The package supports Node.js `>=18`; CI compatibility baselines include Node.js 18, 20, and 22. Install the provider/framework package your application uses, then attach the explicit Neatlogs wrapper, handler, processor, hook, or plugin listed under [Supported libraries](https://docs.neatlogs.com/sdk/typescript#supported-libraries).

### Check the installed SDK with Doctor

From the application root, choose the command for the detected package manager
and run the network-free check before changing instrumentation:

```bash tab="npm"
npm exec --offline --no -- neatlogs doctor --local --json
```

```bash tab="pnpm"
pnpm exec neatlogs doctor --local --json
```

```bash tab="Yarn"
yarn run neatlogs doctor --local --json
```

```bash tab="Bun"
bun --no-install run neatlogs doctor --local --json
```

After instrumenting and running your normal checks, set the project key through
your environment or secret manager and run the authenticated probe separately:

```bash tab="npm"
npm exec --offline --no -- neatlogs doctor --probe --json
```

```bash tab="pnpm"
pnpm exec neatlogs doctor --probe --json
```

```bash tab="Yarn"
yarn run neatlogs doctor --probe --json
```

```bash tab="Bun"
bun --no-install run neatlogs doctor --probe --json
```

For an EU project, also set `NEATLOGS_ENDPOINT=https://eu.ingest.neatlogs.com` in that environment; the probe otherwise targets the US ingest host.

These commands select the installed package's platform-specific executable,
including its Windows shim, without downloading another package. Require
Doctor v2 format, TypeScript runtime, and schema `2`. Compare the reported SDK
version with the installed project package. If the package lacks Doctor v2,
check npm for the latest published stable release and ask before upgrading.
Accept newer compatible releases and never downgrade one. A local pass validates
controlled in-process capture only. A probe pass additionally proves exact
finalized readback of its own four-span trace, but neither replaces testing your
real workflow. See [SDK Doctor](https://docs.neatlogs.com/sdk/doctor) for the full pass criteria, reason
codes, and safe troubleshooting steps.

### Your first trace

`init()` is **async** — always `await` it. Then wrap your client with the matching `wrap*` helper.

> **Note:** **EU projects:** pass `endpoint: 'https://eu.ingest.neatlogs.com'` to `await init(...)`. Use the base URL, without `/v1/traces`.

```typescript
await init({
  apiKey: process.env.NEATLOGS_API_KEY,
  endpoint: 'https://eu.ingest.neatlogs.com',
  workflowName: 'my-first-app',
});
```

[Long code sample left out. It is on the page.]

Run it with `tsx`, `ts-node`, or after compiling — a trace appears under `my-first-app` within a few seconds. The parentless `LLM` span is a valid trace root, so `wrapOpenAI` does not add a blank `WORKFLOW` wrapper. Standalone non-root operations such as `TOOL` receive one automatic workflow parent.

> **Note:** A `wrap*` helper patches the specific client you pass, so import order never matters. Other integrations use an explicit handler, processor, hook, or plugin. See [Supported Libraries](https://docs.neatlogs.com/sdk/typescript#supported-libraries) for the exact mechanism and [Integrations](https://docs.neatlogs.com/integrations) for runnable examples.

### The async-main rule

`init()`, `flush()`, and `shutdown()` are all async. Most setups don't allow top-level `await`, so wrap your program in an `async function main()`.

There is no init-order rule to remember: the `wrap*` helpers patch the specific client instance you hand them, so a static top-of-file `import` is fine.

```typescript
import OpenAI from 'openai';                 // hoisted — doesn't matter
import { init, wrapOpenAI } from 'neatlogs';

await init({ apiKey: process.env.NEATLOGS_API_KEY });
const client = wrapOpenAI(new OpenAI());     // traced
```

> **Warning:** Forgetting `await shutdown()` (or `await flush()`) before a short-lived script exits is the most common reason traces don't appear. Long-running servers export continuously — call `flush()` + `shutdown()` once on server shutdown. Serverless handlers should flush each invocation without shutting down a warm runtime. See [Flush and Shutdown](https://docs.neatlogs.com/sdk/lifecycle).

Use the lifecycle that matches the process:

- **Scripts and CLI tools:** await `flush()` and `shutdown()` in `finally`.
- **Long-running services, workers, and stream consumers:** initialize once,
  let background batching run, stop accepting work during graceful shutdown,
  then await `flush()` and `shutdown()` once. Do not flush per request, job, or
  stream item.
- **Serverless handlers:** end every span and await `flush()` before returning.
  Await `shutdown()` only when the runtime itself is being torn down so a warm
  runtime remains reusable.
- **Tests:** await `flush()` before assertions that depend on exported spans and
  await `shutdown()` in suite teardown so state does not leak into another test.

For streamed responses, end the model and workflow spans when the stream is
fully consumed, fails, or is cancelled; a flush cannot finish an open span.

### Instrument your own code with span()

`span()` is a higher-order function: pass it your function and it returns an instrumented version with the same signature. Each call creates a span capturing inputs, output, timing, and errors.

```typescript
import { span } from 'neatlogs';

const handleRequest = span({ kind: 'WORKFLOW' }, async (userInput: string) => {
  return await supportAgent(userInput);
});

const supportAgent = span({ kind: 'AGENT', name: 'support_agent' }, async (message: string) => {
  // ...
});

const getOrderStatus = span({ kind: 'TOOL', toolName: 'get_order_status' }, async (orderId: string) => {
  return ordersDb.get(orderId);
});
```

Because each wrapper nests under whatever span is active when it runs, the trace tree mirrors your real call hierarchy.

> **Note:** **Grouping calls into one trace.** A single `wrap*`-ed call renders on its own - with the `wrap*` helpers (`wrapOpenAI`, `wrapAnthropic`, `wrapBedrock`, `wrapVertexAI`, `wrapAzureOpenAI`, `wrapGoogleGenAI`, `wrapOpenRouterAgent`), a parentless `LLM` span is a valid root, and non-root operations such as embeddings get one automatic `WORKFLOW` parent. But each call with no surrounding context becomes its *own* trace, so when a run makes several calls (or mixes them with your own functions), wrap the entry point with `span({ kind: 'WORKFLOW' }, …)` - it becomes the single root and everything nests under it.

> **Note:** Running several independent features in one process? Create a separate `Client` per workflow (even with the same API key) so they appear as distinct filterable workflows in the dashboard. A named `WORKFLOW` root under one `init()` sets the trace title only. See [Multiple Workflows in One Codebase](https://docs.neatlogs.com/sdk/multiple-workflows).

#### @Span decorator (class methods)

For class methods, use the TC39 Stage 3 decorator (TypeScript 5.0+, `experimentalDecorators: false`):

```typescript
import { Span } from 'neatlogs';

class ResearchAgent {
  @Span({ kind: 'AGENT', role: 'researcher' })
  async run(query: string) {
    return await this.search(query);
  }

  @Span({ kind: 'TOOL', toolName: 'web-search' })
  async search(query: string) {
    return { results: ['...'] };
  }
}
```

#### SpanOptions

| Option | Description |
| - | - |
| `kind` | **Required.** The span kind (see [Span kinds](https://docs.neatlogs.com/sdk/typescript#span-kinds)). |
| `name` | Span label. Defaults to the function name. |
| `captureInput` / `captureOutput` | Capture args / return value (default `true`). |
| `role`, `goal` | Agent role and objective (`kind: 'AGENT'`). |
| `toolName`, `parameters` | Tool identifier and parameter schema (`kind: 'TOOL'`). |
| `model`, `dimension` | Embedding model and dimension (`kind: 'EMBEDDING'`). |
| `mask` | Per-span redaction function. |
| `description` | Human-readable description of the span. |
| `toolJsonSchema` | JSON schema for the tool interface (`kind: 'MCP_TOOL'`). |
| `sessionId` | Session for this trace. Set it on the `WORKFLOW` root. See [Sessions](https://docs.neatlogs.com/sdk/sessions). |
| `endUserId`, `endUserMetadata` | The end-user this trace belongs to, and extra fields stored as JSON. Set them on the `WORKFLOW` root. See [End-User Identity](https://docs.neatlogs.com/sdk/end-user-identity). |

To omit content for one span, set `captureInput: false` and/or `captureOutput: false`. To redact or transform captured telemetry for the whole client, use `mask`; there is no global trace-content switch. See [PII Redaction](https://docs.neatlogs.com/sdk/pii-redaction).

### Span kinds

`span()` accepts these nine kinds:

| Kind | Use for |
| - | - |
| `WORKFLOW` | Top-level entry point — one per trace root |
| `AGENT` | A reasoning step that calls an LLM and decides what to do next |
| `CHAIN` | A fixed sequence of steps with no branching LLM decisions |
| `TOOL` | A function the agent calls to interact with the world |
| `RETRIEVER` | A vector search or document lookup |
| `EMBEDDING` | A function that produces embeddings |
| `GUARDRAIL` | A safety or validation check |
| `MCP_TOOL` | A tool exposed over the Model Context Protocol |
| `EVALUATOR` | A scoring or evaluation step |

Passing any other kind throws. `LLM`, `RERANKER`, and `VECTOR_STORE` are created with `trace()` instead: its `kind` option accepts them directly (for example `kind: 'LLM'`), with no cast. For the complete catalogue, see [Span Kinds](https://docs.neatlogs.com/sdk/span-kinds).

### Inline spans with trace()

Where `span()` wraps a reusable function, `trace()` runs a callback inline — for prompt-template tracking, custom span kinds, or grouping an ad-hoc block. The callback receives the active span so you can set attributes. In `neatlogs` 1.1.30+, inline `trace()` spans automatically capture caller source location (`code.filepath`, `code.lineno`, `code.function`) unless you provide explicit attributes.

```typescript
import { trace } from 'neatlogs';

const docs = await trace({ name: 'retrieve', kind: 'RETRIEVER' }, async (activeSpan) => {
  const results = await retriever.search(query, 5);
  activeSpan.setAttribute('neatlogs.retriever.query', query);
  return results;
});
```

#### Setting the trace output

By default a trace's displayed output is derived from the root span's captured output. Call `setTraceOutput(value)` inside an active trace to declare it instead — useful when the meaningful result lives in a tool call or you don't want a raw status object shown (e.g. an agent that suspends awaiting user input). It stamps `neatlogs.trace.output` on the trace root; it's a no-op outside a trace and never throws.

```typescript
import { trace, setTraceOutput } from 'neatlogs';

await trace({ name: 'turn', sessionId }, async () => {
  const plan = await proposePlan();
  setTraceOutput(plan.title); // show the plan, not the raw status object
});
```

### Prompt templates

`PromptTemplate` (system/instruction) and `UserPromptTemplate` (user turn) accept a string or message array with `{{variable}}` placeholders. Pass them to `trace()` so the template and compiled variables are captured on the span.

```typescript
import { trace, PromptTemplate, UserPromptTemplate } from 'neatlogs';

const systemTpl = new PromptTemplate('You are a {{role}} assistant.');
const userTpl = new UserPromptTemplate('{{question}}');

const answer = await trace(
  { name: 'qa', kind: 'LLM', promptTemplate: systemTpl, userPromptTemplate: userTpl },
  async () => {
    const system = systemTpl.compile({ role: 'helpful' });
    const user = userTpl.compile({ question: 'What is TypeScript?' });
    return callLLM(system, user);
  },
);
```

For prompts managed in the dashboard, the module-level functions (`getPrompt`, `createPrompt`, `updatePrompt`, `saveAsVersion`, …) and the `PromptClient` class are available after `init()`. See [Prompt Templates](https://docs.neatlogs.com/sdk/prompt-templates).

### log()

With `captureLogs: true` in `init()`, `log()` records a timestamped step inside the active span. Templates use single-brace `{key}` placeholders; the `level` key sets severity.

```typescript
import { log } from 'neatlogs';

log('Retrieved {count} documents in {ms}ms', { count: 5, ms: 120 });
```

### Supported libraries

Every supported library uses an explicit mechanism. Wrappers attach to the client or framework object you pass; handlers are passed in the framework callback configuration; processors are registered with the framework; and OpenCode loads the plugin through its plugin API. These paths drive Neatlogs' private context, so a co-tenant tracer cannot capture or parent their Neatlogs spans.

| Library | Explicit mechanism | Import from | Verified compatibility baseline |
| - | - | - | - |
| `openai` | `wrapOpenAI(client)` | `neatlogs` or `neatlogs/openai` | `openai` 6.34.x |
| `@anthropic-ai/sdk` | `wrapAnthropic(client)` | `neatlogs` or `neatlogs/anthropic` | 0.68.x |
| Azure OpenAI | `wrapAzureOpenAI(client)` | `neatlogs` or `neatlogs/azure-openai` | `openai` 6.34.x |
| `@aws-sdk/client-bedrock-runtime` | `wrapBedrock(client)` | `neatlogs` or `neatlogs/bedrock` | AWS SDK v3 |
| `@google/genai` (Gemini / AI Studio) | `wrapGoogleGenAI(client)` or `wrapGoogleGenAIChat(chat)` | `neatlogs` or `neatlogs/google-genai` | 1.34.x |
| Vertex AI through `@google/genai` | `wrapVertexAI(client)` or `wrapVertexAIChat(chat)` | `neatlogs` or `neatlogs/vertex-ai` | `@google/genai` 1.34.x |
| `@openrouter/agent` | `wrapOpenRouterAgent(client)` or `wrapCallModel(fn)` | `neatlogs` or `neatlogs/openrouter-agent` | 0.7.x |
| Vercel AI SDK | `wrapAISDK(ai)` | `neatlogs` or `neatlogs/ai` | `ai` 6.x and 7.x |
| Mastra | `wrapMastra(entity)` or `wrapMastraRerank(fn)` | `neatlogs/mastra` | `@mastra/core` 1.32.x |
| Claude Agent SDK | `wrapClaudeAgentSDK(sdk)` | `neatlogs` or `neatlogs/claude-agent-sdk` | SDKs exposing the documented `query()` API |
| LangChain / LangGraph | `langchainHandler()` in `config.callbacks` | `neatlogs` or `neatlogs/langchain` | `@langchain/core` 0.3.x |
| OpenAI Agents SDK | `openaiAgentsProcessor()` passed to `addTraceProcessor()` | `neatlogs` or `neatlogs/openai-agents` | SDKs exposing `addTraceProcessor()` |
| Pi Agent | `piAgentHooks(agent)`, `tracePiAgentEvents(...)`, or `tracePiStream(...)` | `neatlogs` or `neatlogs/pi-agent` | `pi-agent-core` 0.73.x and 0.83.x |
| OpenCode | `NeatlogsOpencodePlugin` | `neatlogs/opencode` | Current OpenCode plugin API |
| Browser | `new Neatlogs(...)` | `neatlogs/browser` | Modern browsers with `fetch` |

Each provider and framework has a runnable example in [Integrations](https://docs.neatlogs.com/integrations).

The package still exports `strandsHooks()` as a compatibility stub, but it throws: the upstream TypeScript Strands tracer uses process-global OpenTelemetry context and cannot meet Neatlogs' isolation contract. Strands is therefore supported by the Python SDK only today.

The SDK does not instrument `fetch`, `undici`, or Node HTTP clients and does not emit HTTP spans. For a raw model request, add a semantic `LLM`, `EMBEDDING`, or `RERANKER` span around the call rather than tracing the transport.

#### Explicit integrations only

> **Warning:** TypeScript has no auto-instrumentation option. Passing the removed option raises `NeatlogsConfigurationError` with code `UNSUPPORTED_INSTRUMENTATIONS`; it never silently accepts a key. Use the exact mechanism in the table above. Python has a separate, documented auto-instrumentation surface.

### OpenTelemetry isolation

Neatlogs runs on a **private `TracerProvider` and a private active-context store** — it never registers globally and never adopts or shuts down a foreign global provider. So a co-tenant tracer's active span (Datadog, Braintrust, another OpenTelemetry SDK) can't become a Neatlogs span's parent, and a Neatlogs span can't parent theirs. `trace()`, the auto-roots, `log()`, and `isRootSpan()` all resolve the active span from this private store, so the two systems stay cleanly separated in the same process.

If you own the provider (e.g. you already build a `BasicTracerProvider`), pass it as `tracerProvider`: the SDK adds its processors and flushes it, but never registers it globally or shuts it down — its lifecycle stays yours. When Neatlogs owns the provider it also registers `beforeExit`/`SIGTERM`/`SIGINT` handlers that flush + shut down on exit (so standalone scripts drain their spans); set `registerShutdownHandlers: false` to opt out, or `true` to force them on when you supply your own provider.

#### Propagating trace context across a boundary

Because the global OpenTelemetry propagator is deliberately left untouched, cross-process trace continuity is **opt-in at the exact boundary**. Call `injectTraceContext(carrier)` on the caller to write W3C `traceparent`/`tracestate` headers; call `extractTraceContext(carrier, fn)` on the callee to run a callback under that remote parent in Neatlogs' private context.

```typescript
import { extractTraceContext, injectTraceContext, trace } from 'neatlogs';

const headers: Record<string, string> = {};
if (injectTraceContext(headers)) {
  await fetch(downstreamUrl, { headers });
}

// Receiving service:
await extractTraceContext(request.headers, () =>
  trace({ name: 'remote_work' }, async () => {
    // Joins the caller's trace without changing global OTel context.
  }),
);
```

The carrier is a `TraceContextCarrier` — either a plain record or a Headers-like object. `extractTraceContext` returns the callback's value (sync or Promise) and treats invalid/missing headers as a fail-open passthrough. W3C headers carry trace linkage only, so re-bind session/end-user identity from your request payload with `identify()`. See [Distributed Tracing](https://docs.neatlogs.com/sdk/distributed-tracing).

### init() reference

| Option | Type | Default | Description |
| - | - | - | - |
| `apiKey` | `string` | `NEATLOGS_API_KEY` env | Project API key. Export disabled if unset. |
| `workflowName` | `string` | from `process.argv[1]` | Label all traces appear under. |
| `tags` | `string[]` | — | Tags on all spans. |
| `userId` | `string` | — | Operator/service identity (a developer, a service account, a CI job). Propagates as `user.id`. Distinct from the end-user — see [End-User Identity](https://docs.neatlogs.com/sdk/end-user-identity). |
| `metadata` | `Record<string, any>` | — | Custom metadata on all spans. |
| `captureLogs` | `boolean` | `false` | Enable `log()` capture. |
| `sampleRate` | `number` | `1.0` | Fraction of traces to export. |
| `mask` | `MaskFunction` | — | Client-side telemetry transform. It runs at the exporter boundary and drops the span on callback error, timeout, cancellation, or a nullish result. |
| `pii` / `piiSpanTypes` | — | team setting | Persist or select server-side PII processing. The legacy `pii` values enable/disable server processing; they do not hash or redact content locally. |
| `endpoint` | `string` | `NEATLOGS_ENDPOINT` env, then `https://ingest.neatlogs.com` | Ingest and managed-prompt API base URL; set to `https://eu.ingest.neatlogs.com` for EU projects. An explicit value wins over the environment variable. |
| `batchSize` | `number` | `100` | Max spans per export batch. |
| `flushInterval` | `number` | `5` | Seconds between batch flushes. |
| `tracerProvider` | `BasicTracerProvider` | — | Caller-owned private provider. Neatlogs adds processors and flushes it but never registers it globally or shuts it down. |
| `registerShutdownHandlers` | `boolean` | `true` when Neatlogs owns the provider, else `false` | Register `beforeExit`/`SIGTERM`/`SIGINT` flush + shutdown handlers. |
| `debug` | `boolean` | `false` | Verbose logging. |
| `disableExport` | `boolean` | `false` | Build spans but send nothing (useful in tests). `NEATLOGS_DISABLE_EXPORT=true` has the same effect. |

**Lifecycle:** `await flush()` exports buffered logs before spans; `await shutdown()` drains and shuts down the default SDK generation. `flushAll()` drains all registered Neatlogs clients without touching foreign/global providers. Awaiting `init()` again with identical options is a no-op; different options reject with `NeatlogsConfigurationError` (code `CONFLICTING_INIT`) until you await `shutdown()`. See [Flush and Shutdown](https://docs.neatlogs.com/sdk/lifecycle). **Environment:** `NEATLOGS_API_KEY` supplies the project key and `NEATLOGS_ENDPOINT` the base URL; explicit `apiKey` and `endpoint` options win.

For PII redaction concepts see [PII Redaction](https://docs.neatlogs.com/sdk/pii-redaction); to attach your app's users to traces see [End-User Identity](https://docs.neatlogs.com/sdk/end-user-identity). Building in Python? See the [Python SDK](https://docs.neatlogs.com/sdk/python).

---

## Workflow Name

https://docs.neatlogs.com/sdk/workflow-name

How to use workflow_name to organize traces in the Neatlogs dashboard.

`workflow_name` is the top-level label for your application in the Neatlogs dashboard. All traces produced through a process's default `init()` pipeline share the same workflow name, and the dashboard lets you filter, compare, and group traces by it.

#### Setting a Workflow Name

Pass it to `neatlogs.init()`:

```python
neatlogs.init(
    api_key=os.environ["NEATLOGS_API_KEY"],
    workflow_name="customer-support",
)
```

The TypeScript option is `workflowName`, and the Go field is `Config.WorkflowName`.

If you omit it, the SDK derives one from the current script filename (e.g., `main.py` → `main`). If it cannot, it uses `neatlogs-app`. Python and TypeScript lowercase the name and replace unsafe characters with `-`.

#### Naming Guidance

Use a name that reflects the application or feature area, not the environment or version (those belong in [`tags`](https://docs.neatlogs.com/sdk/tags)):

| Good | Avoid |
| - | - |
| `"customer-support"` | `"customer-support-prod-v2"` |
| `"research-agent"` | `"research-agent-2024"` |
| `"rag-api"` | `"my-app"` |
| `"email-writer"` | `"test"` |

#### One Workflow Per Feature Area

Give each distinct agent application or feature its own workflow. The `workflow_name` on `init()` sets a **single, process-wide** resource label. Calling `init()` again with a different name raises a configuration error until the SDK is shut down. Setting `neatlogs.workflow_name` on a root span changes that root span and the trace-level workflow label, while OTLP intake routing and child spans keep `init()`'s resource label. For consistent multi-workflow attribution across every span, use separate processes or separate `Client` instances.

One codebase may run several independent features (such as a support chat, a summarizer, and a report generator). Run them in separate processes with their own `init()`, or create a separate `Client` per workflow in one process (even with the same project API key). Opening a named `WORKFLOW` root under a single `init()` sets the trace title (root span name) only. Those traces still roll up under `init()`'s `workflow_name`.

See [Multiple Workflows in One Codebase](https://docs.neatlogs.com/sdk/multiple-workflows) for Python, TypeScript, and Go examples. If you also need to route traces to a different **project** (different API key), see [Secondary Clients](https://docs.neatlogs.com/sdk/secondary-clients).

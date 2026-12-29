## Integrations

https://docs.neatlogs.com/integrations

Trace OpenAI, Anthropic, Gemini, Azure, Bedrock, Vertex AI, OpenRouter, and more in Python and TypeScript.

Neatlogs traces the AI providers and SDKs you already use. In most cases you **wrap the client** you construct and every call it makes is captured — no other code changes.

```python tab="Python"
import neatlogs

neatlogs.init(api_key="YOUR_PROJECT_KEY", workflow_name="my-app")

from openai import OpenAI

client = neatlogs.wrap(OpenAI())   # every call is now traced
```

```typescript tab="TypeScript"
import { init, wrapOpenAI } from 'neatlogs';
import OpenAI from 'openai';

await init({ apiKey: process.env.NEATLOGS_API_KEY, workflowName: 'my-app' });

const client = wrapOpenAI(new OpenAI());   // every call is now traced
```

Where an integration exists for more than one language, the page shows language tabs. The [Python compatibility table](https://docs.neatlogs.com/sdk/supported-libraries), [TypeScript explicit-helper table](https://docs.neatlogs.com/sdk/typescript#supported-libraries), and [Go SDK reference](https://docs.neatlogs.com/sdk/go) define the tested versions and mechanism for each SDK; do not copy an integration mechanism from one language to another.

##### Cloud & direct providers

- [OpenAI](https://docs.neatlogs.com/integrations/openai): The OpenAI SDK — chat, responses, embeddings.
- [Anthropic](https://docs.neatlogs.com/integrations/anthropic): Claude via the Anthropic SDK.
- [Google Gemini](https://docs.neatlogs.com/integrations/google-gemini): The google-genai, @google/genai, and Go genai SDKs.
- [Azure OpenAI](https://docs.neatlogs.com/integrations/azure-openai): Azure-hosted OpenAI deployments.
- [AWS Bedrock](https://docs.neatlogs.com/integrations/bedrock): Bedrock Converse and InvokeModel.
- [Vertex AI](https://docs.neatlogs.com/integrations/vertex-ai): Gemini on Vertex AI.
- [OpenRouter](https://docs.neatlogs.com/integrations/openrouter): 200+ models through one API.

##### Agent frameworks

- [LangChain](https://docs.neatlogs.com/integrations/langchain): LangChain & LangGraph (Python + TS).
- [CrewAI](https://docs.neatlogs.com/integrations/crewai): Multi-agent crews (Python).
- [Mastra](https://docs.neatlogs.com/integrations/mastra): Mastra agents & workflows (TS).
- [Vercel AI SDK](https://docs.neatlogs.com/integrations/vercel-ai): generateText / streamText (TS).
- [Pydantic AI](https://docs.neatlogs.com/integrations/pydantic-ai): Pydantic AI agents (Python).
- [DSPy](https://docs.neatlogs.com/integrations/dspy): DSPy modules (Python).
- [Agno](https://docs.neatlogs.com/integrations/agno): Agno agents, teams, workflows (Python).
- [Strands](https://docs.neatlogs.com/integrations/strands): Strands agents (Python).
- [Google ADK](https://docs.neatlogs.com/integrations/google-adk): Agent Development Kit runner (Python + Go).
- [Pi Agent](https://docs.neatlogs.com/integrations/pi-agent): Pi agents (TS).
- [OpenAI Agents SDK](https://docs.neatlogs.com/integrations/openai-agents): OpenAI Agents (Python + TS).

##### Agent SDKs

- [Claude Agent SDK](https://docs.neatlogs.com/integrations/claude-agent-sdk): claude-agent-sdk / @anthropic-ai/claude-agent-sdk (Python + TS).
- [Hermes](https://docs.neatlogs.com/integrations/hermes): NousResearch Hermes agent (Python).

##### Developer tools

- [Claude Code](https://docs.neatlogs.com/integrations/claude-code): Capture every Claude Code session as a trace.
- [Codex](https://docs.neatlogs.com/integrations/codex): Capture Codex turns, tools, and subagents through lifecycle hooks.
- [opencode](https://docs.neatlogs.com/integrations/opencode): Trace opencode CLI sessions.
- [Agent Skills](https://docs.neatlogs.com/integrations/skills): Teach your coding agent to instrument code.
- [MCP Server](https://docs.neatlogs.com/integrations/mcp): Query traces, detections, and incidents from your agent.

---

#### Grouping calls into one trace

A wrapped call just works on its own. A provider `LLM` call with no parent is itself a valid trace root, and a non-root operation such as an embedding gets one automatic `WORKFLOW` root (named after your `workflow_name`), so a single call renders in the dashboard with no extra code.

Because of that, **each wrapped call with no surrounding context becomes its own trace.** When a run makes several calls — or mixes provider calls with your own functions — group them under one root so they appear together in one trace:

```python tab="Python"
# Decorate your entry point — it becomes the single root for everything inside…
@neatlogs.span(kind="WORKFLOW")
def handle_request(q):
    client.chat.completions.create(...)   # nests under handle_request
    client.chat.completions.create(...)   # …same trace

# …or wrap a block when there's no single entry function:
with neatlogs.trace("my-run", kind="WORKFLOW"):
    client.chat.completions.create(...)
    client.chat.completions.create(...)
```

```typescript tab="TypeScript"
// Wrap the entry point with span() — it becomes the single root…
const handleRequest = span({ kind: 'WORKFLOW' }, async (q) => {
  await client.chat.completions.create(/* ... */);
  await client.chat.completions.create(/* ... */);
});

// …or wrap a block with trace():
await trace({ name: 'my-run', kind: 'WORKFLOW' }, async () => {
  await client.chat.completions.create(/* ... */);
});
```

When you provide your own root, the automatic one steps aside — your calls nest under it. Agent SDKs and frameworks that already emit their own root (like the Claude Agent SDK, Hermes, or the OpenAI Agents SDK) work the same way: no extra wrapper needed. See [Span Kinds](https://docs.neatlogs.com/sdk/span-kinds) for the full list of root kinds.

##### When to add your own WORKFLOW root

A lone wrapped call doesn't need one. Add an explicit `WORKFLOW` (or `AGENT` / `CHAIN`) root when:

- **A run makes several provider calls that belong together** — e.g. a multi-turn exchange, or a retry loop. One root keeps them in a single trace instead of one trace per call.
- **You mix provider calls with your own functions or tools.** A current Python or TypeScript SDK gives a standalone `TOOL` one automatic `WORKFLOW` parent, so it is not dropped. Add an explicit root when the tool and several provider calls belong to the same run; otherwise each standalone call becomes its own trace. A tool-calling turn (`LLM → tool → LLM`) is the classic case.
- **You want a meaningfully named trace** rather than the default `workflow_name`.

> **Note:** **No double root.** Auto-root fires *only* when there's no active recording parent and the operation is not already root-eligible. The moment you open a `WORKFLOW`, the wrapper detects it and skips auto-root — so a manual root plus a wrapped call always produces **exactly one** root, never two.

> **Note:** To instrument **your own** functions (custom agents, pipelines, tools) rather than a known provider or framework, use the `@span` decorator — see the [Python SDK](https://docs.neatlogs.com/sdk/python#instrument-your-own-code-with-span) or [TypeScript SDK](https://docs.neatlogs.com/sdk/typescript#instrument-your-own-code-with-span).

---

## Agno

https://docs.neatlogs.com/integrations/agno

Trace Agno agents, teams, and workflows with Neatlogs (Python).

Wrap an Agno `Agent`, `Team`, or `Workflow` with `neatlogs.wrap()` and its runs — model calls and tool calls — are captured.

#### Prerequisites

```bash
pip install -U "neatlogs[agno]" agno
```

#### Usage

```python
import os
import neatlogs

neatlogs.init(api_key=os.environ["NEATLOGS_API_KEY"], workflow_name="agno-demo")

from agno.agent import Agent
from agno.models.openai import OpenAIChat

agent = neatlogs.wrap(Agent(model=OpenAIChat(id="gpt-4o")))

print(agent.run("In one sentence, what is Agno?").content)

neatlogs.flush()
neatlogs.shutdown()
```

`wrap()` accepts an `Agent`, a `Team`, or a `Workflow`. It covers `run` and `arun`, including streaming. An `Agent` or `Team` run becomes an `AGENT` trace root; a `Workflow` run becomes a `WORKFLOW` root. Either way it's created automatically, with nested `LLM` and `TOOL` spans — no manual wrapper needed; add one only to group several runs into a single trace.

#### Sessions & end-user

Say you call the same Agno agent a handful of times over one back-and-forth and want those runs stitched under a single session, credited to the person you're serving — wrap each turn in `identify()` and you're done. Since Agno opens its own root, `identify()` simply stamps the session and end-user onto whatever agent, team, or workflow runs inside the block:

```python
# Same session_id every turn → one session; end_user_id attributes it to your user.
with neatlogs.identify(session_id=f"conv_{conversation_id}", end_user_id=user_id):
    response = agent.run(message)
```

Not every run is a conversation. A **standalone workflow** — a one-off job, not a back-and-forth — is a single trace with no turns to group. You still attribute it to the customer it ran for, sourcing the id and any metadata from your own user or request object:

> **Warning:** **A standalone workflow must not carry a `session_id`.** Omit it entirely — Neatlogs sets `session_id = trace_id`, so the run is its own single-turn session, fully attributed to the end-user. Reusing one `session_id` across unrelated runs wrongly folds them into a single multi-turn conversation.

```python
def summarize(document, user):
    # Standalone workflow — attribute to the end-user; do NOT pass session_id.
    with neatlogs.identify(
        end_user_id=str(user.id),
        end_user_metadata={"plan": user.plan},
    ):
        return agent.run(f"Summarize:\n{document}").content
```

[Sessions](https://docs.neatlogs.com/sdk/sessions) and [End-User Identity](https://docs.neatlogs.com/sdk/end-user-identity) walk through the whole model.

---

## Anthropic

https://docs.neatlogs.com/integrations/anthropic

Trace Claude via the Anthropic SDK in Python and TypeScript.

Wrap the Anthropic client and every `messages.create` / `messages.stream` call is captured as an `LLM` span, including thinking blocks, tool use, and cache tokens. The Python wrapper also traces `messages.parse`, `messages.count_tokens`, `beta.messages`, and legacy `completions`.

#### Prerequisites

```bash tab="Python"
pip install -U "neatlogs[anthropic]" anthropic
```

```bash tab="TypeScript"
npm install neatlogs@latest @anthropic-ai/sdk
```

The `anthropic` extra installs `anthropic>=0.75.0`. The TypeScript SDK needs Node.js 18 or later.

#### Usage

[Long code sample left out. It is on the page.]

[Long code sample left out. It is on the page.]

The parentless `LLM` span is a valid trace root, so this renders with no extra wrapper. Async clients (`AsyncAnthropic`) and streaming are handled the same way. `AnthropicBedrock` is also supported.

> Making several calls in one run? [Group them into one trace](https://docs.neatlogs.com/integrations#grouping-calls-into-one-trace) with a `WORKFLOW` root.

#### Sessions & end-user

Say you're building a chatbot on Claude and every reply is its own trace, but they're really one back-and-forth with one person — Neatlogs can stitch those turns into a single session and tie them to that user. Just wrap each Claude call in `identify()`; since `wrap()` already opens the trace root, the call picks up the session and end-user on its own, nothing to thread through:

```python tab="Python"
# Same session_id every turn → one session; end_user_id attributes it to your user.
with neatlogs.identify(session_id=f"conv_{conversation_id}", end_user_id=user_id):
    resp = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=256,
        messages=[{"role": "user", "content": message}],
    )
```

```typescript tab="TypeScript"
// Same sessionId every turn → one session; endUserId attributes it to your user.
await identify(
  { sessionId: `conv_${conversationId}`, endUserId: userId },
  async () => {
    await client.messages.create({
      model: 'claude-sonnet-4-6',
      max_tokens: 256,
      messages: [{ role: 'user', content: message }],
    });
  },
);
```

The one thing to remember: reuse the same `session_id` for every turn of the conversation, and they'll all land under one session.

Not every run is a conversation. A **standalone workflow** — a one-off job, not a back-and-forth — is a single trace with no turns to group. You still attribute it to the customer it ran for, sourcing the id and any metadata from your own user or request object:

> **Warning:** **A standalone workflow must not carry a `session_id`.** Omit it entirely — Neatlogs sets `session_id = trace_id`, so the run is its own single-turn session, fully attributed to the end-user. Reusing one `session_id` across unrelated runs wrongly folds them into a single multi-turn conversation.

```python tab="Python"
def summarize(document, user):
    # Standalone workflow — attribute to the end-user; do NOT pass session_id.
    with neatlogs.identify(
        end_user_id=str(user.id),
        end_user_metadata={"plan": user.plan},
    ):
        resp = client.messages.create(
            model="claude-sonnet-4-6",
            max_tokens=256,
            messages=[{"role": "user", "content": f"Summarize:\n{document}"}],
        )
        return resp.content[0].text
```

```typescript tab="TypeScript"
async function summarize(document, user) {
  // Standalone workflow — attribute to the end-user; do NOT pass sessionId.
  return identify(
    { endUserId: String(user.id), endUserMetadata: { plan: user.plan } },
    async () => {
      const resp = await client.messages.create({
        model: 'claude-sonnet-4-6',
        max_tokens: 256,
        messages: [{ role: 'user', content: `Summarize:\n${document}` }],
      });
      return resp.content[0].text;
    },
  );
}
```

Want the whole picture? Head over to [Sessions](https://docs.neatlogs.com/sdk/sessions) and [End-User Identity](https://docs.neatlogs.com/sdk/end-user-identity).

---

## Azure OpenAI

https://docs.neatlogs.com/integrations/azure-openai

Trace Azure-hosted OpenAI deployments in Python and TypeScript.

Azure OpenAI is accessed through the OpenAI SDK's `AzureOpenAI` client. Wrapping it traces chat completions and the Responses API with `provider="azure"`. In Python, embeddings, images, audio, and moderations are traced as well; the TypeScript wrapper covers chat completions and the Responses API.

#### Prerequisites

```bash tab="Python"
pip install -U "neatlogs[azure-openai]" openai
```

```bash tab="TypeScript"
npm install neatlogs@latest openai
```

#### Usage

[Long code sample left out. It is on the page.]

[Long code sample left out. It is on the page.]

The parentless `LLM` span is a valid trace root, so this renders with no extra wrapper. Non-root operations such as embeddings receive one automatic `WORKFLOW` parent when needed. Streaming is captured too - the wrapper sets `stream_options.include_usage` so token counts are recorded even for streamed responses.

> Making several calls in one run? [Group them into one trace](https://docs.neatlogs.com/integrations#grouping-calls-into-one-trace) with a `WORKFLOW` root.

#### Sessions & end-user

Say your Azure OpenAI deployment is powering a back-and-forth chat and you want every reply in that conversation to land under one session, tied to the person you're talking to. Just wrap the turn in `identify()` — since `neatlogs.wrap()` already opens the trace root, that one call is enough for the Azure call to pick up the session and end-user:

```python tab="Python"
# Same session_id every turn → one session; end_user_id attributes it to your user.
with neatlogs.identify(session_id=f"conv_{conversation_id}", end_user_id=user_id):
    resp = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[{"role": "user", "content": message}],
    )
```

```typescript tab="TypeScript"
// Same sessionId every turn → one session; endUserId attributes it to your user.
await identify(
  { sessionId: `conv_${conversationId}`, endUserId: userId },
  async () => {
    await client.chat.completions.create({
      model: deployment,
      messages: [{ role: 'user', content: message }],
    });
  },
);
```

Just keep handing back the same `session_id` on each turn and they'll all thread together.

Not every run is a conversation. A **standalone workflow** — a one-off job, not a back-and-forth — is a single trace with no turns to group. You still attribute it to the customer it ran for, sourcing the id and any metadata from your own user or request object:

> **Warning:** **A standalone workflow must not carry a `session_id`.** Omit it entirely — Neatlogs sets `session_id = trace_id`, so the run is its own single-turn session, fully attributed to the end-user. Reusing one `session_id` across unrelated runs wrongly folds them into a single multi-turn conversation.

```python tab="Python"
def summarize(document, user):
    # Standalone workflow — attribute to the end-user; do NOT pass session_id.
    with neatlogs.identify(
        end_user_id=str(user.id),
        end_user_metadata={"plan": user.plan},
    ):
        resp = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[{"role": "user", "content": f"Summarize:\n{document}"}],
        )
        return resp.choices[0].message.content
```

```typescript tab="TypeScript"
async function summarize(document, user) {
  // Standalone workflow — attribute to the end-user; do NOT pass sessionId.
  return identify(
    { endUserId: String(user.id), endUserMetadata: { plan: user.plan } },
    async () => {
      const resp = await client.chat.completions.create({
        model: deployment,
        messages: [{ role: 'user', content: `Summarize:\n${document}` }],
      });
      return resp.choices[0].message.content;
    },
  );
}
```

For the whole picture, dig into [Sessions](https://docs.neatlogs.com/sdk/sessions) and [End-User Identity](https://docs.neatlogs.com/sdk/end-user-identity).

---

## AWS Bedrock

https://docs.neatlogs.com/integrations/bedrock

Trace AWS Bedrock (Converse + InvokeModel) in Python and TypeScript.

Wrap a Bedrock runtime client. Both the Converse API and the legacy InvokeModel API are traced, including their streaming forms (`converse_stream` and `invoke_model_with_response_stream` in Python; `ConverseStreamCommand` and `InvokeModelWithResponseStreamCommand` in TypeScript). Embedding models called through InvokeModel (model ids that contain `embed`) are traced as `EMBEDDING` spans. `provider` is always `bedrock`; `system` is the underlying model vendor (`anthropic`, `amazon`, `meta`, …), inferred from the model id.

#### Prerequisites

```bash tab="Python"
pip install -U "neatlogs[bedrock]" boto3
```

```bash tab="TypeScript"
npm install neatlogs@latest @aws-sdk/client-bedrock-runtime
```

#### Usage

[Long code sample left out. It is on the page.]

[Long code sample left out. It is on the page.]

The parentless `LLM` span is a valid trace root, so this renders with no extra wrapper. Non-root operations such as embeddings receive one automatic `WORKFLOW` parent when needed.

> Making several calls in one run? [Group them into one trace](https://docs.neatlogs.com/integrations#grouping-calls-into-one-trace) with a `WORKFLOW` root.

> **Note:** For cross-region models use the inference-profile id (e.g. `us.anthropic.claude-...`) rather than the bare model id.

#### Sessions & end-user

Say you're running a chat assistant on Bedrock's `converse()` and you'd like every back-and-forth turn to land under one session, tied to the person you're talking to — that's a wrap with `identify()`. Since `neatlogs.wrap()` already opens the trace root, dropping your `converse()` call inside an `identify()` block is enough for it to pick up the session and end-user:

```python tab="Python"
# Same session_id every turn → one session; end_user_id attributes it to your user.
with neatlogs.identify(session_id=f"conv_{conversation_id}", end_user_id=user_id):
    resp = client.converse(
        modelId="us.anthropic.claude-haiku-4-5-20251001-v1:0",
        messages=[{"role": "user", "content": [{"text": message}]}],
    )
```

```typescript tab="TypeScript"
// Same sessionId every turn → one session; endUserId attributes it to your user.
await identify(
  { sessionId: `conv_${conversationId}`, endUserId: userId },
  async () => {
    await client.send(
      new ConverseCommand({
        modelId: 'us.anthropic.claude-haiku-4-5-20251001-v1:0',
        messages: [{ role: 'user', content: [{ text: message }] }],
      }),
    );
  },
);
```

The trick is to feed the same `session_id` back on each turn so they stitch together into one conversation.

Not every run is a conversation. A **standalone workflow** — a one-off job, not a back-and-forth — is a single trace with no turns to group. You still attribute it to the customer it ran for, sourcing the id and any metadata from your own user or request object:

> **Warning:** **A standalone workflow must not carry a `session_id`.** Omit it entirely — Neatlogs sets `session_id = trace_id`, so the run is its own single-turn session, fully attributed to the end-user. Reusing one `session_id` across unrelated runs wrongly folds them into a single multi-turn conversation.

```python tab="Python"
def summarize(document, user):
    # Standalone workflow — attribute to the end-user; do NOT pass session_id.
    with neatlogs.identify(
        end_user_id=str(user.id),
        end_user_metadata={"plan": user.plan},
    ):
        resp = client.converse(
            modelId="us.anthropic.claude-haiku-4-5-20251001-v1:0",
            messages=[{"role": "user", "content": [{"text": f"Summarize:\n{document}"}]}],
        )
        return resp["output"]["message"]["content"][0]["text"]
```

```typescript tab="TypeScript"
async function summarize(document, user) {
  // Standalone workflow — attribute to the end-user; do NOT pass sessionId.
  return identify(
    { endUserId: String(user.id), endUserMetadata: { plan: user.plan } },
    async () => {
      const resp = await client.send(
        new ConverseCommand({
          modelId: 'us.anthropic.claude-haiku-4-5-20251001-v1:0',
          messages: [{ role: 'user', content: [{ text: `Summarize:\n${document}` }] }],
        }),
      );
      return resp.output.message.content[0].text;
    },
  );
}
```

[Sessions](https://docs.neatlogs.com/sdk/sessions) and [End-User Identity](https://docs.neatlogs.com/sdk/end-user-identity) walk through the whole picture.

---

## Claude Agent SDK

https://docs.neatlogs.com/integrations/claude-agent-sdk

Trace the Claude Agent SDK with Neatlogs in Python and TypeScript.

Wrap the Claude Agent SDK module with `neatlogs.wrap(...)` in Python, or import `wrapClaudeAgentSDK` from `neatlogs/claude-agent-sdk` in TypeScript. A `query(...)` becomes an `AGENT` root (`claude_agent.query`) with one `LLM` span per assistant turn and `TOOL` spans for each tool use. Subagents spawned via the Task tool nest under their own `claude_agent.subagent.<type>` span.

#### Prerequisites

```bash tab="Python"
pip install -U neatlogs claude-agent-sdk
```

```bash tab="npm"
npm install neatlogs@latest @anthropic-ai/claude-agent-sdk
```

```bash tab="pnpm"
pnpm add neatlogs@latest @anthropic-ai/claude-agent-sdk
```

#### Usage

[Long code sample left out. It is on the page.]

[Long code sample left out. It is on the page.]

In Python, `wrap()` patches the SDK at the module level, so every `query()` in the process is traced. It also traces `ClaudeSDKClient.receive_messages()` and `receive_response()`. Call `sdk.query(...)` on the returned module, or call `claude_agent_sdk.query(...)` after you wrap. A `query` function you imported before `wrap()` stays untraced. In TypeScript, only the `query` from the object that `wrapClaudeAgentSDK()` returns is traced.

> **Note:** The `AGENT` span is itself a valid trace root, so no `WORKFLOW` wrapper is needed. Per-turn coalescing keeps one `LLM` span per model turn with its full input/output and token usage.

#### Sessions & end-user

Say a user chats with your app across several turns and you want each `query()` run tracked under one session, credited to the person chatting — each instrumented `query` opens its own trace root, so wrap the turn in `identify()` and that root plus every span beneath it picks up the session and end-user:

```typescript
// Same sessionId every turn → one session; endUserId attributes it to your user.
await identify(
  { sessionId: `conv_${conversationId}`, endUserId: userId },
  async () => {
    for await (const message of query({
      prompt,
      options: { model: 'claude-sonnet-4-5' },
    })) {
      if (message.type === 'result') console.log(message.result);
    }
  },
);
```

Not every run is a conversation. A **standalone workflow** — a one-off task, not a back-and-forth — is a single trace with no turns to group. You still attribute it to the customer it ran for, sourcing the id and any metadata from your own user or request object:

> **Warning:** **A standalone workflow must not carry a `sessionId`.** Omit it entirely — Neatlogs sets `sessionId = traceId`, so the run is its own single-turn session, fully attributed to the end-user. Reusing one `sessionId` across unrelated runs wrongly folds them into a single multi-turn conversation.

```typescript
async function runTask(prompt, user) {
  // Standalone workflow — attribute to the end-user; do NOT pass sessionId.
  return identify(
    { endUserId: String(user.id), endUserMetadata: { plan: user.plan } },
    async () => {
      for await (const message of query({
        prompt,
        options: { model: 'claude-sonnet-4-5' },
      })) {
        if (message.type === 'result') return message.result;
      }
    },
  );
}
```

[Sessions](https://docs.neatlogs.com/sdk/sessions) and [End-User Identity](https://docs.neatlogs.com/sdk/end-user-identity) walk through the whole model.

---

## Claude Code Plugin

https://docs.neatlogs.com/integrations/claude-code

Capture every Claude Code session as a trace in Neatlogs.

`@neatlogs/claude-code` captures your Claude Code sessions as traces. Every prompt, tool call, thinking block, and model response is recorded and sent to Neatlogs through Claude Code's hook system — so you can review what your agent did, how long each step took, and what it cost, the same way you review your application's traces.

---

#### Install

```bash
npm install -g @neatlogs/claude-code
```

#### Set up

```bash
neatlogs-claude-code setup --global --api-key YOUR_PROJECT_KEY
```

This does two things:

1. Saves your API key to `~/.config/neatlogs/config.json`
2. Registers hooks in `~/.claude/settings.json` for all Claude Code lifecycle events

Restart Claude Code afterward. From then on, every session is traced automatically — no per-project configuration needed.

> **Note:** `YOUR_PROJECT_KEY` is the same Neatlogs project API key you use for the SDK. Sessions land in that project alongside your application traces.

---

#### What gets captured

Each Claude Code session becomes one trace with a clear span tree:

| Span | Kind | What it represents |
| - | - | - |
| **Session** | `WORKFLOW` | The root span for the whole session |
| **Turn** | `CHAIN` | One per user prompt, named with the truncated prompt text |
| **Tool call** | `TOOL` | Each Read, Edit, Bash, etc. — with inputs, outputs, and duration |
| **LLM** | `LLM` | Model responses, with token counts and thinking content |
| **Subagent** | `AGENT` | Work done by any spawned subagent |

Because it's a normal Neatlogs trace, everything the dashboard offers — the span tree, the timeline, cost and latency breakdowns, comments, and the per-trace AI assistant — works on your coding sessions too.

---

#### Commands

```bash
neatlogs-claude-code setup [--global|--project] [--api-key KEY]  # Register hooks
neatlogs-claude-code uninstall [--global|--project]              # Remove hooks
neatlogs-claude-code hook                                         # Hook entry point (Claude Code runs this)
neatlogs-claude-code --version                                    # Print version
```

Use `--global` to trace all sessions on your machine, or `--project` to enable it only for the current project (writes to the project's `.claude/settings.json`).

---

#### Configuration

The plugin reads its API key from, in order of precedence:

1. The `NEATLOGS_API_KEY` environment variable
2. `~/.config/neatlogs/config.json` (written by `setup`)

It also respects `NEATLOGS_ENDPOINT` (default `https://ingest.neatlogs.com`) and `NEATLOGS_DEBUG=true`. Each trace carries a user ID, which is your OS username by default. Set `NEATLOGS_USER_ID` (or `user_id` in the config file) to change it. For an EU project, set `NEATLOGS_ENDPOINT=https://eu.ingest.neatlogs.com` in the environment Claude Code runs in, or add `"endpoint": "https://eu.ingest.neatlogs.com"` to `~/.config/neatlogs/config.json`.

---

#### Troubleshooting

**Hooks not firing.** Restart Claude Code after running `setup` — hooks are loaded at startup.

**`EACCES` permission error on install.** Either use a Node version manager like `nvm` (which handles permissions for you), or point npm at a user-writable global directory:

```bash
npm config set prefix ~/.npm-global
echo 'export PATH="$HOME/.npm-global/bin:$PATH"' >> ~/.zshrc
source ~/.zshrc
```

---

#### Uninstall

```bash
neatlogs-claude-code uninstall --global
npm uninstall -g @neatlogs/claude-code
```

---

## Codex Hooks

https://docs.neatlogs.com/integrations/codex

Capture Codex coding sessions as traces in Neatlogs.

`@neatlogs/codex` captures Codex sessions through lifecycle hooks. Each main-thread
user prompt becomes a Neatlogs trace containing its model phases, tool calls, and
subagent work, so you can inspect the coding agent separately from the application
code it edits.

> **Note:** This package traces **Codex itself**. To teach Codex how to add Neatlogs to your
> application, install the separate [Agent Skills](https://docs.neatlogs.com/integrations/skills).

---

#### Install and set up

Requires Node.js 18 or newer.

```bash
npm install -g @neatlogs/codex@latest
neatlogs-codex setup --global --api-key YOUR_PROJECT_KEY
neatlogs-codex status --global
neatlogs-codex doctor --global
```

Global setup stores the project API key in `~/.config/neatlogs/config.json` with
user-only permissions and registers the supported lifecycle hooks in
`~/.codex/hooks.json`. Restart Codex, open `/hooks`, and review and trust the
Neatlogs hook definitions.

For only the current repository, run this from its root instead:

```bash
neatlogs-codex setup --project --api-key YOUR_PROJECT_KEY
neatlogs-codex doctor --project
```

The project setup writes `.codex/hooks.json`; the API key remains in the shared
Neatlogs config file.

---

#### What gets captured

| Span | Kind | What it represents |
| - | - | - |
| **Turn** | `WORKFLOW` | One root trace for each main-thread user prompt |
| **Model phase** | `LLM` | Model input/output, timing, token usage, and available reasoning summaries |
| **Tool call** | `TOOL` | Command or tool input, output, status, and duration |
| **Subagent** | `AGENT` | Subagent model and tool work nested under its parent turn |

Session, permission, compaction, stop, and failure lifecycle events enrich the
same trace. The package redacts common secret-bearing fields and does not export
encrypted reasoning content, transcript paths, repository URLs, or account data.

---

#### Commands

```bash
neatlogs-codex setup [--global|--project] [--api-key KEY]
neatlogs-codex status [--global|--project]
neatlogs-codex doctor [--global|--project]
neatlogs-codex uninstall [--global|--project]
neatlogs-codex --version
```

`neatlogs-codex hook` is the runtime entry point used by Codex hooks; you do not
run it manually.

---

#### Configuration

The hooks read each setting from the environment first, then from
`~/.config/neatlogs/config.json` (written by `setup`):

| Variable | Config file key | Purpose |
| - | - | - |
| `NEATLOGS_API_KEY` | `api_key` | Your Neatlogs project key |
| `NEATLOGS_ENDPOINT` | `endpoint` | Ingest base URL (default: `https://ingest.neatlogs.com`) |
| `NEATLOGS_USER_ID` | `user_id` | User ID on each trace (default: your OS username) |
| `NEATLOGS_DEBUG` | `debug` | Set to `true` for debug diagnostics |

For an EU project, set the endpoint to `https://eu.ingest.neatlogs.com`. Adding
`"endpoint": "https://eu.ingest.neatlogs.com"` to the config file applies it to
every Codex session without changing your shell environment.

---

#### Troubleshooting

- Restart Codex after installing or updating the package.
- Run `neatlogs-codex doctor --global` and fix any missing key or hook reported.
- Open `/hooks` in Codex and confirm the Neatlogs hooks are trusted.
- Confirm you used the API key for the Neatlogs project where you expect the
  session traces to appear.

See the [package repository](https://github.com/neatlogs/neatlogs-codex) for the
full verification workflow and implementation details.

---

#### Uninstall

```bash
neatlogs-codex uninstall --global
npm uninstall -g @neatlogs/codex
```

Use `--project` instead of `--global` when the hooks were registered only in the
current repository. Uninstalling hooks does not delete the shared
`~/.config/neatlogs/config.json` file.

---

## CrewAI

https://docs.neatlogs.com/integrations/crewai

Trace a CrewAI crew with Neatlogs (Python).

Wrap your crew with `neatlogs.wrap(crew)` and the whole run is traced — agents, tasks, tool calls, and their LLM calls all appear in the span tree. One call, no per-call decorators.

#### Prerequisites

```bash
pip install -U neatlogs crewai
```

The `crewai` extra (`pip install -U "neatlogs[crewai]"`) installs `crewai` 1.9.3 or newer.

#### Usage

[Long code sample left out. It is on the page.]

> **Note:** `instrumentations=["crewai"]` is also valid for a bare Crew and installs the same class-level hooks. Prefer `wrap(crew)` because it can bind workflow metadata and is required for Flows and standalone Agents. In either path, do **not** add a provider key based on the model string: the CrewAI hook patches `LLM.call` directly, and a provider instrumentor can double-fire the LLM span.

#### What `wrap()` covers

`wrap()` patches every run entrypoint and installs class-level hooks, so the full span tree is captured:

```
WORKFLOW  crewai.crew.kickoff
  ↳ TASK    crewai.task                 (each task)
      ↳ AGENT   crewai.agent.<role>     (the agent that runs the task)
          ↳ TOOL    crewai.tool.<name>  (BaseTool.run or CrewStructuredTool.invoke)
          ↳ LLM     LLM.call            (the underlying model request)
```

- **Entrypoints:** `kickoff` / `kickoff_async` / `akickoff` / `kickoff_for_each` / `kickoff_for_each_async` / `akickoff_for_each`, plus `train` / `test` / `replay`. Methods that your CrewAI version does not have are skipped. `kickoff_async` runs `kickoff` on a worker thread, so it does not open a second root. Flows: `flow.kickoff` and `flow.kickoff_async` (root span `crewai.flow.kickoff`).
- **Tools:** both `@tool` function tools and `BaseTool` subclasses are auto-traced (across crewai 0.130.x through 1.15.x). Leave them alone — you do **not** add `@neatlogs.span` or a manual `trace()` to a tool. The one exception: a retrieval tool can wrap its body in `with neatlogs.trace("search_docs", kind="RETRIEVER"):` to add a `RETRIEVER` span under the tool span.
- CrewAI's own built-in telemetry (the no-I/O `Crew Created` / `Task Created` lifecycle spans) is auto-suppressed so it doesn't pollute your traces.

#### Standalone agents (no Crew)

`wrap()` also handles a single agent run — `agent.kickoff(messages=...)` with no Crew. Wrap the agent before kicking it off:

```python
agent = neatlogs.wrap(Agent(role="...", goal="...", backstory="...", tools=[...]))
result = agent.kickoff(messages="What is 2 + 2?")
```

This emits an `AGENT` span (`crewai.agent.<role>`) capturing the `messages` input, with tool/LLM calls nested under it. `kickoff_async` and `akickoff` are covered too.

#### Prompt templates

To attach prompt templates to CrewAI work (the framework owns the LLM call, so you can't wrap it with `trace()`), two helpers complement `wrap()`:

- `neatlogs.bind_templates(llm, system_tpl)` — attach a system prompt template to a LangChain-compatible chat model before passing it to an agent
- `neatlogs.register_crewai_task(task, user_tpl)` — associate a user prompt template with a task after creating it (the template is shown on that task's span)

See the [CrewAI Multi-Agent Crew guide](https://docs.neatlogs.com/guides/multi-framework) for an end-to-end example.

#### Sessions & end-user

Say you kick off a crew several times over one conversation and want all of those runs tracked as a single session, attributed to the user they belong to — Neatlogs handles that. Since `neatlogs.wrap(crew)` already opens the WORKFLOW root, wrap the `kickoff()` in `identify()` and it picks up the session and end-user from the surrounding block:

```python
# Same session_id every turn → one session; end_user_id attributes it to your user.
with neatlogs.identify(session_id=f"conv_{conversation_id}", end_user_id=user_id):
    result = crew.kickoff()
```

Not every run is a conversation. A **standalone workflow** — a one-off crew run, not a back-and-forth — is a single trace with no turns to group. You still attribute it to the customer it ran for, sourcing the id and any metadata from your own user or request object:

> **Warning:** **A standalone workflow must not carry a `session_id`.** Omit it entirely — Neatlogs sets `session_id = trace_id`, so the run is its own single-turn session, fully attributed to the end-user. Reusing one `session_id` across unrelated runs wrongly folds them into a single multi-turn conversation.

```python
def run_crew(inputs, user):
    # Standalone workflow — attribute to the end-user; do NOT pass session_id.
    with neatlogs.identify(
        end_user_id=str(user.id),
        end_user_metadata={"plan": user.plan},
    ):
        return crew.kickoff(inputs=inputs)
```

See [Sessions](https://docs.neatlogs.com/sdk/sessions) and [End-User Identity](https://docs.neatlogs.com/sdk/end-user-identity) for the full model.

---

## DSPy

https://docs.neatlogs.com/integrations/dspy

Trace a DSPy module with Neatlogs (Python).

Wrap a DSPy module with `neatlogs.wrap()` and its module runs (`CHAIN`), LM calls (`LLM`), and retrieval (`RETRIEVER`) are captured. Wrapping a `dspy.Module` self-roots — the module run becomes the trace root — so a single run renders in the dashboard with no extra code.

#### Prerequisites

```bash
pip install -U "neatlogs[dspy]" dspy
```

#### Usage

[Long code sample left out. It is on the page.]

`wrap()` works on **any** DSPy version. If you call a bare predictor (e.g. `dspy.Predict(...)`) outside a `dspy.Module`, the LM span self-roots on its own; wrap a `dspy.Module` (as above) to group a multi-step program under one root.

> **Note:** **`instrumentations=["dspy"]` requires DSPy ≥ 2.6.13.** Neatlogs also supports DSPy through `neatlogs.init(instrumentations=["dspy"])`, which uses the OpenInference DSPy instrumentor — but that instrumentor may silently emit no spans on older DSPy releases. If you can't upgrade, use the `neatlogs.wrap(module)` path above, which has no version requirement.

A runnable end-to-end example lives at `examples/sdk_examples/dspy_basic.py` in the SDK repo.

#### Sessions & end-user

Say you invoke your DSPy program a few times over a single back-and-forth and want those runs to hang together as one conversation, tied to the person driving it. Wrap the calls in `identify()` and the root that your DSPy module opens quietly picks up the session and end-user you named:

```python
# Same session_id every turn → one session; end_user_id attributes it to your user.
with neatlogs.identify(session_id=f"conv_{conversation_id}", end_user_id=user_id):
    answer = program(question=message)
```

Not every run is a conversation. A **standalone workflow** — a one-off job, not a back-and-forth — is a single trace with no turns to group. You still attribute it to the customer it ran for, sourcing the id and any metadata from your own user or request object:

> **Warning:** **A standalone workflow must not carry a `session_id`.** Omit it entirely — Neatlogs sets `session_id = trace_id`, so the run is its own single-turn session, fully attributed to the end-user. Reusing one `session_id` across unrelated runs wrongly folds them into a single multi-turn conversation.

```python
def answer_question(question, user):
    # Standalone workflow — attribute to the end-user; do NOT pass session_id.
    with neatlogs.identify(
        end_user_id=str(user.id),
        end_user_metadata={"plan": user.plan},
    ):
        return program(question=question).answer
```

For the whole picture, see [Sessions](https://docs.neatlogs.com/sdk/sessions) and [End-User Identity](https://docs.neatlogs.com/sdk/end-user-identity).

---

## Google ADK

https://docs.neatlogs.com/integrations/google-adk

Trace a Google ADK agent with Neatlogs in Python or Go.

Capture a Google ADK agent's runs, model calls, and tool calls. Python wraps
the `Runner`; Go uses an explicit private-provider config and run wrapper.

### Python

#### Prerequisites

```bash
pip install -U "neatlogs[google-adk]" google-adk
```

#### Usage

```python
import os
import neatlogs

neatlogs.init(api_key=os.environ["NEATLOGS_API_KEY"], workflow_name="google-adk-demo")

from google.adk.runners import Runner

# `my_agent` and `session_service` are your existing ADK objects.
runner = neatlogs.wrap(Runner(agent=my_agent, app_name="my-app", session_service=session_service))

# Drive the runner as usual — its runs are now traced.
```

`wrap()` traces `runner.run()` and `runner.run_async()`. Each call becomes a `WORKFLOW` trace root (`google_adk.runner.run` or `google_adk.runner.run_async`), with nested `AGENT`, `LLM`, and `TOOL` spans.

#### Sessions & end-user

Say your Google ADK agent fires off a handful of runs in a single back-and-forth and you'd like them filed under one session, tied to whoever's chatting — that's a quick win. Wrap the run in `identify()` and ADK's spans inherit that identity through the identity processor:

```python
# Same session_id every turn → one session; end_user_id attributes it to your user.
with neatlogs.identify(session_id=f"conv_{conversation_id}", end_user_id=user_id):
    # drive the runner as usual — its spans inherit the neatlogs session + end-user
    runner.run(...)
```

Not every run is a conversation. A **standalone workflow** — a one-off job, not a back-and-forth — is a single trace with no turns to group. You still attribute it to the customer it ran for, sourcing the id and any metadata from your own user or request object:

> **Warning:** **A standalone workflow must not carry a `session_id`.** Omit it entirely — Neatlogs sets `session_id = trace_id`, so the run is its own single-turn session, fully attributed to the end-user. Reusing one `session_id` across unrelated runs wrongly folds them into a single multi-turn conversation.

```python
def run_agent(request, user):
    # Standalone workflow — attribute to the end-user; do NOT pass session_id.
    with neatlogs.identify(
        end_user_id=str(user.id),
        end_user_metadata={"plan": user.plan},
    ):
        # drive the runner as usual — its spans carry the end-user
        return runner.run(request)
```

For the whole picture, see [Sessions](https://docs.neatlogs.com/sdk/sessions) and [End-User Identity](https://docs.neatlogs.com/sdk/end-user-identity).

### Go

Go keeps Neatlogs on a private OpenTelemetry provider, so ADK's global-provider
spans are not passively exported. The supported `contrib/adk` integration
instead injects Neatlogs-owned model/tool callbacks and carries the private
trace context through an explicit run wrapper.

#### Prerequisites

```bash
go get github.com/neatlogs/neatlogs-go
go get github.com/neatlogs/neatlogs-go/contrib/adk
```

Keep both modules on the same released version.

#### Usage

[Long code sample left out. It is on the page.]

`InstrumentConfig` records model and tool spans while preserving existing
callbacks. `Run` creates the workflow root, sets session/end-user identity,
records root input/output, and supplies the private trace context. Use both;
do not add another LLM span around the instrumented model.

For remote ADK agents, use `A2AHTTPClient` and `A2AHandler` for W3C context
propagation. Add `A2ABeforeRequest` and `A2AAfterRequest` when the caller also
needs semantic request/response capture. These helpers do not create HTTP spans.

---

## Google Gemini

https://docs.neatlogs.com/integrations/google-gemini

Trace the google-genai / @google/genai / genai SDK in Python, TypeScript, and Go.

Wrap the Google GenAI client and `generate_content` / `generate_content_stream` (and chat sessions) are captured as `LLM` spans. Embeddings and `count_tokens` are traced too. In Go, `GenerateContent`, `GenerateContentStream`, `EmbedContent`, and `CountTokens` are traced.

#### Prerequisites

```bash tab="Python"
pip install -U "neatlogs[google-genai]" google-genai
```

```bash tab="TypeScript"
npm install neatlogs@latest @google/genai
```

```bash tab="Go"
go get github.com/neatlogs/neatlogs-go github.com/neatlogs/neatlogs-go/contrib/genai google.golang.org/genai
```

#### Usage

[Long code sample left out. It is on the page.]

[Long code sample left out. It is on the page.]

[Long code sample left out. It is on the page.]

> **Note:** A single call renders on its own in all three tabs, with no extra wrapper. In Python (`neatlogs.wrap()`) and TypeScript (`wrapGoogleGenAI()`), the parentless `LLM` span is the trace root, and embeddings get one automatic `WORKFLOW` parent. In Go, `WrapGenAI()` opens a `WORKFLOW` root automatically. To put several calls under one trace, [group them with a root](https://docs.neatlogs.com/integrations#grouping-calls-into-one-trace).

> **Warning:** **TypeScript uses `wrapGoogleGenAI()` only.** TypeScript integrations are explicit; there is no provider-key auto-instrumentation surface. See [TypeScript SDK → Supported Libraries](https://docs.neatlogs.com/sdk/typescript#supported-libraries).

> **Note:** In Python, the `genai.Client()` must be constructed **after** `neatlogs.init()` — it caches its transport at construction time. The TypeScript and Go wrappers patch the instance you hand them, so import and construction order don't matter.

#### Sessions & end-user

Picture a chat product built on Gemini: each back-and-forth is its own `generate_content` call, but you want them stitched into one conversation and tied to the person typing. Wrap a turn in `identify()` (Go binds it on `ctx` with `Identify()`) and the trace root each Gemini call opens picks up the session and end-user — same one-liner across all three languages:

```python tab="Python"
# Same session_id every turn → one session; end_user_id attributes it to your user.
with neatlogs.identify(session_id=f"conv_{conversation_id}", end_user_id=user_id):
    resp = client.models.generate_content(model="gemini-2.5-flash", contents=message)
```

```typescript tab="TypeScript"
// Same sessionId every turn → one session; endUserId attributes it to your user.
await identify(
  { sessionId: `conv_${conversationId}`, endUserId: userId },
  async () => {
    await client.models.generateContent({ model: 'gemini-2.5-flash', contents: message });
  },
);
```

```go tab="Go"
// Bind identity on ctx; the WrapGenAI auto-root inherits it.
ctx = neatlogs.Identify(ctx, neatlogs.IdentifyOptions{
    SessionID: fmt.Sprintf("conv_%s", conversationID),
    EndUserID: userID,
})
gc.GenerateContent(ctx, "gemini-2.5-flash", genai.Text(message), nil)
```

Not every run is a conversation. A **standalone workflow** — a one-off job, not a back-and-forth — is a single trace with no turns to group. You still attribute it to the customer it ran for, sourcing the id and any metadata from your own user or request object:

> **Warning:** **A standalone workflow must not carry a `session_id`.** Omit it entirely — Neatlogs sets `session_id = trace_id`, so the run is its own single-turn session, fully attributed to the end-user. Reusing one `session_id` across unrelated runs wrongly folds them into a single multi-turn conversation.

```python tab="Python"
def summarize(document, user):
    # Standalone workflow — attribute to the end-user; do NOT pass session_id.
    with neatlogs.identify(
        end_user_id=str(user.id),
        end_user_metadata={"plan": user.plan},
    ):
        resp = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=f"Summarize:\n{document}",
        )
        return resp.text
```

```typescript tab="TypeScript"
async function summarize(document, user) {
  // Standalone workflow — attribute to the end-user; do NOT pass sessionId.
  return identify(
    { endUserId: String(user.id), endUserMetadata: { plan: user.plan } },
    async () => {
      const resp = await client.models.generateContent({
        model: 'gemini-2.5-flash',
        contents: `Summarize:\n${document}`,
      });
      return resp.text;
    },
  );
}
```

```go tab="Go"
func summarize(ctx context.Context, document string, user User) (string, error) {
    // Standalone workflow — attribute to the end-user; do NOT set SessionID.
    ctx = neatlogs.Identify(ctx, neatlogs.IdentifyOptions{
        EndUserID:       user.ID,
        EndUserMetadata: map[string]any{"plan": user.Plan},
    })
    resp, err := gc.GenerateContent(ctx, "gemini-2.5-flash", genai.Text("Summarize:\n"+document), nil)
    if err != nil {
        return "", err
    }
    return resp.Text(), nil
}
```

The full story lives in [Sessions](https://docs.neatlogs.com/sdk/sessions) and [End-User Identity](https://docs.neatlogs.com/sdk/end-user-identity).

---

## Hermes

https://docs.neatlogs.com/integrations/hermes

Trace the NousResearch Hermes agent with Neatlogs (Python).

[Hermes](https://github.com/NousResearch/hermes-agent) (NousResearch) can be traced two ways, depending on how you run it:

- **Plugin mode** — you run the standalone `hermes` CLI / gateway. Neatlogs plugs into Hermes' native observer hooks; **no code changes at all**. This is the recommended path.
- **Library mode** — you import `run_agent` in your own Python code. Use `init(instrumentations=[...])` + `wrap()`.

### Plugin mode — the standalone `hermes` CLI

The SDK ships a `hermes_agent.plugins` entry point, so Hermes discovers it as soon as both packages live in the same environment. Enable it once:

```bash
pip install neatlogs
hermes plugins enable neatlogs
```

Then set the API key (env, or `~/.hermes/.env`) and just use Hermes normally. For an EU project, also set `NEATLOGS_ENDPOINT=https://eu.ingest.neatlogs.com`:

```bash
export NEATLOGS_API_KEY=your_key
hermes
```

You never call `neatlogs.init()` in this mode - the observer hooks *are* the tracer. If the API key is missing they log one warning and then no-op (fail-open), and traces are grouped under the workflow name `hermes`.

The span tree is **one turn = one trace**, with all of a session's turns grouped into one multi-turn session:

```
WORKFLOW  hermes.turn                 ← one trace per user message / run_conversation
  LLM     hermes.api_request          ← one per provider attempt (usage + I/O)
  TOOL    hermes.tool.<name>          ← one per tool dispatch
  AGENT   hermes.subagent.<role>      ← a delegated child, under the spawning turn
    AGENT hermes.turn                 ← the child agent's own turns, nested in this trace
```

Every turn's root carries the session id, so the dashboard stitches the turns together. Kanban tasks (which often run in a worker subprocess) each become their own trace inside the same session. Trace/span ids are derived deterministically from Hermes' per-turn id, so children exported live still parent correctly under a root that is emitted at turn close.

### Library mode — importing `run_agent` yourself

Hermes' public surface is the `AIAgent` class in the top-level `run_agent` module. Wrapping it patches `AIAgent.run_conversation` (an `AGENT` span) and `ToolRegistry.dispatch` (a `TOOL` span per tool call). Hermes' LLM calls go through the `openai` SDK (pointed at OpenRouter), so enable the `openai` instrumentation alongside `hermes` to capture LLM spans.

[Long code sample left out. It is on the page.]

This produces an `AGENT` root (`hermes.run_conversation`) with nested `LLM` (`chat.completions.create`) and `TOOL` (`hermes.tool.<name>`) spans — no `WORKFLOW` wrapper needed, since the agent span is itself a valid root.

> **Note:** Install Hermes with the SDK extra: `pip install "neatlogs[hermes]"` pulls `hermes-agent>=0.15.1` from PyPI. Hermes requires Python 3.11 or newer.
> If you use a non-OpenAI provider adapter (anthropic / bedrock / gemini / codex), enable that provider's instrumentation alongside `hermes`.

#### Sessions & end-user

Say one of your users has a whole thread of back-and-forths with your Hermes agent and you'd like to see them stitched together under a single session — Neatlogs handles that. Just wrap the `identify()` block around the run and the Hermes agent's root picks up the session and end-user you set:

```python
# Same session_id every turn → one session; end_user_id attributes it to your user.
with neatlogs.identify(session_id=f"conv_{conversation_id}", end_user_id=user_id):
    result = agent.run_conversation(message)
```

Not every run is a conversation. A **standalone workflow** — a one-off task, not a back-and-forth — is a single trace with no turns to group. You still attribute it to the customer it ran for, sourcing the id and any metadata from your own user or request object:

> **Warning:** **A standalone workflow must not carry a `session_id`.** Omit it entirely — Neatlogs sets `session_id = trace_id`, so the run is its own single-turn session, fully attributed to the end-user. Reusing one `session_id` across unrelated runs wrongly folds them into a single multi-turn conversation.

```python
def run_task(task, user):
    # Standalone workflow — attribute to the end-user; do NOT pass session_id.
    with neatlogs.identify(
        end_user_id=str(user.id),
        end_user_metadata={"plan": user.plan},
    ):
        return agent.run_conversation(task)
```

The full picture lives in [Sessions](https://docs.neatlogs.com/sdk/sessions) and [End-User Identity](https://docs.neatlogs.com/sdk/end-user-identity).

---

## LangChain

https://docs.neatlogs.com/integrations/langchain

Trace LangChain and LangGraph in Python and TypeScript.

Attach the Neatlogs callback handler to your LangChain/LangGraph calls and LLM calls, chains, tools, and retrievers all become spans — including LangGraph node boundaries and tool loops. A run self-roots, so a single call renders a complete trace with no extra wrapper.

#### Prerequisites

```bash tab="Python"
pip install -U neatlogs langchain-openai
```

```bash tab="TypeScript"
npm install neatlogs@latest @langchain/openai
```

#### Usage

[Long code sample left out. It is on the page.]

[Long code sample left out. It is on the page.]

The instrumented run always has a valid root: a top-level chain uses its `CHAIN` span, while a bare `llm.invoke()` uses its parentless `LLM` span. Standalone non-root callbacks receive one automatic `WORKFLOW` parent. To group several calls (or your own `@span` functions) under one trace, wrap the entry point with a root; see [Grouping calls into one trace](https://docs.neatlogs.com/integrations#grouping-calls-into-one-trace).

To name the workflow for runs that start without a parent, pass `workflow_name` (Python: `neatlogs.langchain_handler(workflow_name="my-flow")`) or `workflowName` (TypeScript: `langchainHandler({ workflowName: 'my-flow' })`).

#### LangGraph

For **LangGraph**, use the same callback handler — `neatlogs.langchain_handler()` in Python, `langchainHandler()` in TypeScript. LangGraph runs on LangChain's callback system, so no LangGraph-specific setup is needed.

> **LangGraph note (both languages):** attach the handler at the **graph invocation** — `app.invoke(inputs, config={"callbacks": [handler]})` in Python, `app.invoke(inputs, { callbacks: [handler] })` in TypeScript (and likewise `stream` / `ainvoke` / `astream` / `astream_events` / `batch`) — **not** on the per-node `llm.invoke()`. LangGraph fires each node's `on_chain_start` only on the graph-level callback manager, so a handler passed to a single node's model call never sees the node boundaries: you get no node spans and the LLM span orphans to the workflow root. Attach once at the graph invocation and every node gets its own span with the LLM nested under it. (This is the opposite of plain LangChain / LCEL, where you attach per model/chain call as shown above.)
>
> Use **one** handler instance for the whole run — build it once (`handler = neatlogs.langchain_handler()`) and reuse it. Creating a fresh handler per call splits the trace: those LLM spans never see the node and orphan to the root.

> **Warning:** **Async LangGraph on Python 3.10 needs one extra step.** With `app.ainvoke()` / `astream()`, a node's own `llm.ainvoke()` only inherits the graph handler if LangChain can propagate its callback context across the `await` — which relies on `asyncio.create_task(context=...)`, added in **Python 3.11**. On **Python 3.10** that propagation is lost, so nested LLM/tool/retriever calls fire no callbacks and you get node spans with **no LLM spans under them**. Two fixes:
>
> - **Python 3.11+** — nothing to do; attaching once at `ainvoke` is enough.
> - **Python 3.10** — accept the injected `config` in each node and thread it into the call:
>
> ```python
> async def my_node(state, config=None):          # LangGraph injects config
>     resp = await llm.ainvoke(msgs, config=config)  # pass it down
>     return {"messages": [resp]}
>
> # same single handler at the graph:
> await app.ainvoke(inputs, config={"callbacks": [handler]})
> ```
>
> Sync (`invoke` / `stream`) is unaffected — callbacks propagate on the same thread regardless of Python version.

#### Token usage

The handler reads LangChain's standard `usage_metadata` in addition to provider `llm_output.token_usage`, so token counts land on the `LLM` span across providers — including Gemini (`prompt_token_count` / `candidates_token_count`), cache tokens, and reasoning tokens (`reasoning_tokens` / `thoughts_token_count`), all normalized to `neatlogs.llm.token_count.*`. No configuration needed.

#### Sessions & end-user

Say you're running a chatbot or any back-and-forth flow and want every turn to land under one session. The instrumented run opens a `WORKFLOW` root automatically, so wrap each turn in `identify()` and that root — plus every LangChain span beneath it — picks up the session and end-user:

```python tab="Python"
# Same session_id every turn → one session; end_user_id attributes it to your user.
with neatlogs.identify(session_id=f"conv_{conversation_id}", end_user_id=user_id):
    llm.invoke(message, config={"callbacks": [handler]})
```

```typescript tab="TypeScript"
// Same sessionId every turn → one session; endUserId attributes it to your user.
await identify(
  { sessionId: `conv_${conversationId}`, endUserId: userId },
  async () => {
    await llm.invoke(message, { callbacks: [handler] });
  },
);
```

The trick is simply reusing the same `session_id` across turns so they stitch together into one conversation.

Not every run is a conversation. A **standalone workflow** — a one-off job, not a back-and-forth — is a single trace with no turns to group. You still attribute it to the customer it ran for, sourcing the id and any metadata from your own user or request object:

> **Warning:** **A standalone workflow must not carry a `session_id`.** Omit it entirely — Neatlogs sets `session_id = trace_id`, so the run is its own single-turn session, fully attributed to the end-user. Reusing one `session_id` across unrelated runs wrongly folds them into a single multi-turn conversation.

```python tab="Python"
def run_chain(document, user):
    # Standalone workflow — attribute to the end-user; do NOT pass session_id.
    with neatlogs.identify(
        end_user_id=str(user.id),
        end_user_metadata={"plan": user.plan},
    ):
        return chain.invoke({"document": document}, config={"callbacks": [handler]})
```

```typescript tab="TypeScript"
async function runChain(document, user) {
  // Standalone workflow — attribute to the end-user; do NOT pass sessionId.
  return identify(
    { endUserId: String(user.id), endUserMetadata: { plan: user.plan } },
    async () => chain.invoke({ document }, { callbacks: [handler] }),
  );
}
```

For the full picture, head to [Sessions](https://docs.neatlogs.com/sdk/sessions) and [End-User Identity](https://docs.neatlogs.com/sdk/end-user-identity).

---

## Mastra

https://docs.neatlogs.com/integrations/mastra

Trace Mastra agents, workflows, and tools with Neatlogs (TypeScript).

Wrap the Mastra entities you build with `wrapMastra` — it patches Agent, Workflow, Vector, and Memory methods to emit method-level spans (`AGENT`, `WORKFLOW`, `TOOL`, `LLM`, `RETRIEVER`, `VECTOR_STORE`). Initialize Neatlogs once at startup, before constructing your entities. The released wrapper is tested with `@mastra/core` 1.32.x.

#### Prerequisites

```bash tab="npm"
npm install neatlogs@latest @mastra/core @ai-sdk/openai
```

```bash tab="pnpm"
pnpm add neatlogs@latest @mastra/core @ai-sdk/openai
```

#### Usage

[Long code sample left out. It is on the page.]

`wrapMastra` also accepts your root `Mastra` instance. In that case, the agents and workflows it returns from `getAgent()` and `getWorkflow()` are traced. For a standalone `rerank()` function from `@mastra/rag`, wrap it with `wrapMastraRerank(rerank)` from `neatlogs/mastra`. It emits a `RERANKER` span. Memory operations and document chunking are traced as `CHAIN` spans.

> **Warning:** **`getMastraObservability()` is deprecated and now throws.** Its native-observability bridge activates spans on the global OpenTelemetry context, which can't be isolated from co-tenant tracing SDKs (Datadog, etc.). Use `wrapMastra()` from `neatlogs/mastra` — it needs no extra dependency.

> **Note:** **Token usage & managed prompts.** Wrapped Mastra LLM spans emit reasoning and cache token counts (`neatlogs.llm.token_count.reasoning`, `.cache_read`, `.cache_write`) alongside prompt/completion/total. They also emit indexed `neatlogs.llm.input_messages.{i}.role`/`.content`, so the agent's system instructions (message 0, role `system`) register as a managed prompt template at ingest.

#### Sessions & end-user

Say your Mastra agent calls `generate()` a handful of times across one back-and-forth and you'd like all of it filed under a single session, tied to whichever of your users is chatting — since `wrapMastra` already opens the trace root, wrap the turn in `identify()` and each `generate()` picks up the session and end-user:

```typescript
// Same sessionId every turn → one session; endUserId attributes it to your user.
await identify(
  { sessionId: `conv_${conversationId}`, endUserId: userId },
  async () => {
    await agent.generate(message);
  },
);
```

Not every run is a conversation. A **standalone workflow** — a one-off job, not a back-and-forth — is a single trace with no turns to group. You still attribute it to the customer it ran for, sourcing the id and any metadata from your own user or request object:

> **Warning:** **A standalone workflow must not carry a `sessionId`.** Omit it entirely — Neatlogs sets `sessionId = traceId`, so the run is its own single-turn session, fully attributed to the end-user. Reusing one `sessionId` across unrelated runs wrongly folds them into a single multi-turn conversation.

```typescript
async function summarize(document, user) {
  // Standalone workflow — attribute to the end-user; do NOT pass sessionId.
  return identify(
    { endUserId: String(user.id), endUserMetadata: { plan: user.plan } },
    async () => {
      const res = await agent.generate(`Summarize:\n${document}`);
      return res.text;
    },
  );
}
```

[Sessions](https://docs.neatlogs.com/sdk/sessions) and [End-User Identity](https://docs.neatlogs.com/sdk/end-user-identity) walk through the whole model.

---

## MCP Server

https://docs.neatlogs.com/integrations/mcp

Choose a user OAuth MCP connection or the existing legacy project-key tools.

### Choose a connection

- **User MCP (`/mcp/user`)** connects as the signed-in person through OAuth. It discovers permitted operations from the shared Public API catalog. See the [user setup guide](https://docs.neatlogs.com/guides/mcp-integration#user-oauth-connection) and [catalog reference](https://docs.neatlogs.com/integrations/user-mcp).
- **Legacy project-key MCP (`/mcp`)** uses a project API key and dedicated named tools. Existing connections remain separate; the wizard instructions below apply to this legacy interface.

User MCP requires a compatible client and a deployment where it is enabled. Use the connection details shown in **Home → Connect MCP**. Users do not supply a personal user ID or create an OAuth application.

### Legacy project-key connection

Neatlogs exposes a Model Context Protocol (MCP) server so your coding agent can read observability data directly: search traces, pull the full context of a failing run, check and create detections, and work on the fixes behind incidents, without copying context out of the dashboard.

---

#### Connect

The easiest way is the [wizard](https://docs.neatlogs.com/docs/get-started/wizard), which offers to wire the MCP server into Claude Code or Cursor at the end of its run, or on its own:

```bash
npx @neatlogs/wizard@latest mcp
```

It prompts for your project API key (copy it from **Settings → Project → API keys**). For an EU project, add `--region eu`.

To connect manually, add a `neatlogs` entry to your client's MCP config. The server speaks Streamable HTTP and authenticates with your project API key as a bearer token.

The config file reads the key from an environment variable, so the key never goes into the file. Open a terminal at the root of your project. Set the variable there, then start your client from the same terminal:

##### Claude Code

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

##### Cursor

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

The MCP server lives at `/mcp` on the **same host as your SDK endpoint**: `https://ingest.neatlogs.com/mcp` in the US region, `https://eu.ingest.neatlogs.com/mcp` in the EU region. A dedicated deployment uses its own ingest host's `/mcp`.

> **Note:** The wizard merges this entry into your existing config without clobbering other MCP servers you've already set up.

---

#### What your agent can do

Once connected, the agent can read and act on the project the key belongs to. The default catalog includes these tools; call `tools/list` in the authenticated session to check availability:

| Tool | What it does |
| - | - |
| `search_traces` | Search traces by free-text query (BM25 keyword by default, or semantic vector search), with filters for workflow, model, framework, detection, duration, tokens, errors, and cost |
| `get_trace_context` | Pull a trace's metrics, span list with inputs/outputs and code locations, the detections that fired, and its evaluations |
| `get_trace_evaluations` | Page through a trace's evaluation answers and judge runs |
| `log_trace` | Push a trace from your coding agent into Neatlogs |
| `get_project_analytics` | Read dashboard aggregates (KPIs, cost, errors, latency, tools, detections, workflows) for a time window |
| `list_detections` | List the detections configured on the project |
| `get_detection_trend` | Get hourly / daily / weekly occurrence counts for a single detection |
| `get_detection_status` / `get_detection_capabilities` | Read a detection's activation and backfill state, or the supported detection engines |
| `list_detection_groups` / `create_detection_group` / `preview_detection` / `create_detection` | Dry-run a regex or conditional rule, then create a detection, which starts a 14-day backfill |
| `triage_list` / `triage_get` | List the project's fixes, or get one fix's root cause, evidence, and recommended action |
| `triage_get_investigation` / `triage_list_steps` | Read the investigation that produced a fix |
| `triage_list_versions` / `triage_get_version` / `triage_restore_version` | Browse and restore saved versions of a fix |
| `triage_accept` / `triage_dismiss` / `triage_update_status` / `triage_update` | Accept, dismiss, move, or edit a fix |
| `ping` / `whoami` | Health check and identify the project this MCP session is bound to |

A *fix* is the investigation record (root cause, evidence, recommended action) behind an incident on the **Incidents** page. The `triage_*` tool names, their `triage_id` parameters, and the word "fix" in their descriptions are legacy names for this workflow. Write tools ask for the acting team member's email.

This turns a debugging loop into a conversation: ask your agent *"what's failing in production?"*, have it search traces and inspect the worst one, then let it read the matching fix and work on it in the editor. See the [MCP Tools Reference](https://docs.neatlogs.com/integrations/mcp-tools) for every parameter.

---

#### Related

- [Find and read a run](https://docs.neatlogs.com/docs/investigate/find-and-read-a-run) - the same trace data, viewed in the dashboard
- [Create a detection](https://docs.neatlogs.com/docs/monitoring/create-a-detection) - the rules `list_detections` reports on and `create_detection` adds
- [Review and hand off a fix](https://docs.neatlogs.com/docs/incidents/hand-off-a-fix) - the incident workflow these legacy-named `triage_*` tools read and update

---

## Legacy Project-Key MCP Tools

https://docs.neatlogs.com/integrations/mcp-tools

Parameters, responses, and errors for the default 26-tool Neatlogs MCP catalog, from trace search to detection authoring and incident fixes.

**For user OAuth MCP, use the [user catalog reference](https://docs.neatlogs.com/integrations/user-mcp).** This page covers the separate legacy `/mcp` interface.

Complete reference for the tools the hosted Neatlogs MCP server exposes to a session authenticated with a project API key. To connect a client, see [MCP Server](https://docs.neatlogs.com/integrations/mcp) or the [MCP Integration guide](https://docs.neatlogs.com/guides/mcp-integration).

> **Note:** Every tool returns one `text` content item containing JSON. The **Response** examples below show that parsed JSON. A tool failure is returned as a normal tool result with `isError: true` and a JSON body of `{ "error": "<message>", "errorCode": "<code>" }`. See [Errors](https://docs.neatlogs.com/integrations/mcp-tools#errors).

> **Note:** **Legacy names.** In the dashboard, the investigation record with a root cause, evidence, and recommended action is a *fix* attached to an incident on the **Incidents** page. The MCP tools that read and update it keep the legacy `triage_` prefix: IDs are passed as `triage_id`, `triage_list` returns `triage_cards`, and tool descriptions and error messages say "fix".

---

### Tool categories

This reference covers the default 26-tool project-key catalog. Deployments enable tools individually, and authentication scope can change the list. Initialize an authenticated session and call `tools/list` to see exactly what it can call; use `ping` to check connectivity. The hosted `/mcp/health` endpoint requires authentication.

| Category | Tools | Purpose |
| - | - | - |
| **Connection** | `ping`, `whoami` | Verify connectivity and the project the session is bound to |
| **Traces** | `search_traces`, `get_trace_context`, `get_trace_evaluations`, `log_trace` | Find runs, read a run's spans and evaluations, push a run into Neatlogs |
| **Analytics** | `get_project_analytics` | Dashboard aggregates over an explicit time window |
| **Detections** | `list_detections`, `get_detection_trend`, `get_detection_status`, `get_detection_capabilities` | See what the project monitors, how often it fires, and detection state |
| **Detection authoring** | `list_detection_groups`, `create_detection_group`, `preview_detection`, `create_detection` | Dry-run and create detections from your editor |
| **Incident fixes** | `triage_list`, `triage_get`, `triage_get_investigation`, `triage_list_steps`, `triage_list_versions`, `triage_get_version`, `triage_accept`, `triage_dismiss`, `triage_update_status`, `triage_update`, `triage_restore_version` | Read and manage fixes; names keep the legacy `triage_` prefix |

---

### Connection tools

Call these first to confirm the connection before using data tools.

#### ping

Health check. Takes no parameters and doesn't count toward the rate limit.

**Response:**

```json
{
  "pong": true,
  "timestamp": "2026-10-13T14:32:10.000Z"
}
```

---

#### whoami

Identifies the project this session is bound to. Takes no parameters.

**Response:**

```json
{
  "project_id": "8f14e45f-ceea-467a-9575-4c1d2b3a6f10",
  "project_name": "checkout-assistant",
  "org_id": "c9f0f895-fb98-4b91-a6d2-2f5e1a7c9e33",
  "project_repo": "",
  "is_archived": false,
  "tier": "free"
}
```

---

### Trace tools

#### search_traces

Searches the project's traces by free-text query. Defaults to BM25 keyword search over span text; `mode: "semantic"` uses vector search.

**Input:**

| Parameter | Type | Required | Description |
| - | - | - | - |
| `query` | string | Yes | Free-text search query |
| `mode` | `keyword` \| `semantic` | No | Default `keyword` |
| `limit` | integer 1-100 | No | Default 20 |
| `offset` | integer ≥ 0 | No | Pagination offset, default 0 |
| `workflow_name` | string | No | Filter by workflow name |
| `date_from`, `date_to` | string | No | ISO 8601 start and end |
| `model` | string | No | Filter by LLM model |
| `framework` | string | No | Filter by framework |
| `detection_name` | string | No | Filter by detection, for example `hallucination` |
| `min_tokens` | integer | No | Minimum total tokens |
| `min_duration` | integer | No | Minimum trace duration in ms |
| `min_errored_spans` | integer | No | Minimum number of errored spans |
| `min_cost_usd` | number | No | Minimum cost in USD |
| `preview_chars` | integer 1-2000 | No | Characters kept in input and output previews, default 500 |

The schema also advertises `fields` for summary projection. It currently returns `not_enabled`; omit it.

**Response:**

[Long code sample left out. It is on the page.]

Results can also carry summary fields such as `status`, `cost_usd`, `total_tokens`, `environment`, `session_id`, `input_preview`, and `output_preview`. `totalRelation` is `gte` when `total` is a lower bound.

---

#### get_trace_context

Returns a trace's metrics, flat span list, detections, and a first page of evaluations. Pass exactly one selector.

**Input:**

| Parameter | Type | Required | Description |
| - | - | - | - |
| `trace_id` | string | One selector | 32-character hex or UUID trace ID |
| `created_after` | string | One selector | ISO timestamp; returns the latest project trace after it |
| `verification_marker` | string | One selector | Returns a trace carrying this process-scoped runtime marker |
| `candidate_offset` | integer 0-100 | No | Which distinct marker match to return; only with `verification_marker` |
| `limit` | integer 1-200 | No | Spans per page, default 50 |
| `offset` | integer | No | Span offset for the next page |
| `include_evaluations` | boolean | No | Include a bounded evaluation page, default `true` |

The schema also advertises `span_types`, `span_names`, `fields`, `max_chars_per_field`, and `context_revision` for selective context. They currently return `not_enabled`; omit them.

**Response:**

[Long code sample left out. It is on the page.]

Spans are a flat list; rebuild the tree from `parent_span_id`. When `next_offset` is not `null`, call again with `offset` set to it. A trace that is still being processed reports `status: "processing"` or `finalization_status: "pending"`.

---

#### get_trace_evaluations

Reads the evaluation questions linked to a trace or span, their human and AI answers, and every related judge run, including pending, failed, and repeated runs. Missing data is not a passing evaluation.

**Input:**

| Parameter | Type | Required | Description |
| - | - | - | - |
| `trace_id` | string | Yes | Trace ID |
| `evaluation_id` | UUID | No | One evaluation; use it when paging its responses or runs |
| `span_id` | string | No | Limit to evaluations on one span |
| `offset` | integer | No | Evaluation offset, default 0 |
| `limit` | integer 1-10 | No | Evaluations per page, default 3 |
| `response_page` | integer ≥ 1 | No | Response page, default 1 |
| `response_limit` | integer 1-50 | No | Responses per page, default 10 |
| `run_offset` | integer | No | Judge-run offset, default 0 |
| `run_limit` | integer 1-50 | No | Judge runs per page, default 10 |

**Response:** `{ "status": "available", "complete": <boolean>, ... }` with the evaluations, each carrying `responses`, `runs`, and separate `response_counts` and `run_counts`. `complete` is `true` only when the first page holds everything.

---

#### log_trace

Pushes an execution trace from your agent into Neatlogs. It creates a root workflow span from `workflow_name`, a child agent span, and one span per entry in `spans`. The trace appears in the dashboard like one sent by an SDK.

**Input:**

| Parameter | Type | Required | Description |
| - | - | - | - |
| `workflow_name` | string | Yes | Workflow name shown in the dashboard |
| `agent_name` | string | No | Name of the child agent span |
| `framework` | string | No | For example `langchain` |
| `input`, `output` | string | No | Top-level agent input and output |
| `latency_ms` | number | No | Total execution time |
| `token_usage` | object | No | `prompt_tokens`, `completion_tokens`, `total_tokens`; adds an LLM span so counts appear in the dashboard |
| `cost_usd` | number | No | Kept as metadata; dashboard cost is computed from tokens and model pricing |
| `metadata` | object | No | Custom context such as `git_sha` or `environment` |
| `timestamp` | string | No | Trace start (ISO 8601), default now |
| `spans` | array | No | Child spans, ordered parent before child |

Each `spans` entry takes `name` and `start_time` (ISO 8601, required), plus optional `span_id`, `parent_span_id` (omit to attach to the agent span), `kind` (`LLM`, `TOOL`, `AGENT`, `CHAIN`, `RETRIEVER`, `EMBEDDING`, `WORKFLOW`, `TASK`, `MCP_TOOL`), `status_code` (`UNSET`, `OK`, `ERROR`), `status_message`, `end_time`, `attributes`, and `events`. A tool call's `parent_span_id` should be the LLM span that requested it.

**Response:**

```json
{
  "trace_id": "9a1c3e5f7b2d4f6a8c0e1b3d5f7a9c2e",
  "span_count": 5,
  "status": "queued",
  "workflow_name": "code-review-agent"
}
```

Payloads over about 700 KB return `invalid_argument`; split them across calls.

---

### Analytics tools

#### get_project_analytics

Reads dashboard aggregates over an explicit `[from, to)` window of at most 30 days.

**Input:**

| Parameter | Type | Required | Description |
| - | - | - | - |
| `from`, `to` | string | Yes | ISO 8601 date-times with offset |
| `workflow_name` | string | No | Limit to one workflow |
| `view` | string | No | `kpis` (default), `cost`, `errors`, `time`, `tools`, `detections`, `waste`, or `workflows` |

`kpis` returns exact persisted trace and error counts with their denominator, latency percentiles, cost and tokens, and the preceding equal-length baseline.

**Response:**

```json
{
  "project_id": "8f14e45f-ceea-467a-9575-4c1d2b3a6f10",
  "workflow_name": null,
  "view": "kpis",
  "entity_level": "trace",
  "interval": "[from,to)",
  "observed_at": "2026-10-13T14:40:00.000Z",
  "ingestion_complete": null,
  "ingestion_watermark": null,
  "readiness": "persisted_records_only",
  "data": {}
}
```

Results count only persisted records; an error from this tool is not zero traffic.

---

### Detection tools

#### list_detections

Lists the project's detections, for example Hallucination, Jailbreak Attempt, Task Failure, and User Frustration.

**Input:**

| Parameter | Type | Required | Description |
| - | - | - | - |
| `group_id` | string | No | Limit to one detection group |

**Response:**

[Long code sample left out. It is on the page.]

---

#### get_detection_trend

Returns occurrence counts over time for one detection.

**Input:**

| Parameter | Type | Required | Description |
| - | - | - | - |
| `detection_name` | string | Yes | Slug or display name; case-insensitive, and suffixes such as "Detector" are ignored |
| `period` | `24h` \| `7d` \| `30d` | No | Default `7d` |
| `granularity` | `hour` \| `day` \| `week` | No | Default `hour` for `24h`, `day` otherwise |

**Response:**

```json
{
  "detection_id": "1f0e3dad-9990-4f8a-b1c2-7d6e5f4a3b21",
  "detection_name": "task_failure",
  "period": "7d",
  "granularity": "day",
  "start_date": "2026-10-06T14:40:00.000Z",
  "end_date": "2026-10-13T14:40:00.000Z",
  "total_occurrences": 89,
  "data_points": [
    { "date": "2026-10-12", "count": 14 },
    { "date": "2026-10-13", "count": 21 }
  ]
}
```

---

#### get_detection_status

Reads one detection's saved configuration, activation, and backfill state.

**Input:** `detection_id` (UUID, required).

**Response:** the detection's `id`, `type`, `isActive`, `config`, `runOn`, `threshold`, `backfillStatus`, `backfillProgress`, `updatedAt`, and `configFingerprint`, plus `processing_complete` (`true` only when the backfill completed) and `quality_verified` (always `null`). A finished backfill does not prove the detection is accurate.

---

#### get_detection_capabilities

Describes the detection engines, their configuration schemas, authoring guidance, and the project's existing monitoring. It grants no write permission.

**Input:**

| Parameter | Type | Required | Description |
| - | - | - | - |
| `engine` | string | No | `classifier`, `regex`, `conditional`, `pii`, `custom_trained`, `code`, `trace_rules`, or `decision` |
| `target` | `span` \| `trace` \| `session` | No | Default `trace` |

---

### Detection authoring tools

Create a detection in four steps: find a group, dry-run the rule, then create it. Creating starts a 14-day backfill so the detection scores recent traces right away. See [Create a detection](https://docs.neatlogs.com/docs/monitoring/create-a-detection) for choosing what to detect.

#### list_detection_groups

Lists the project's detection groups. Every detection belongs to a group. Takes no parameters.

**Response:** `{ "total": 2, "groups": [{ "id": "<uuid>", "name": "Quality" }] }`

---

#### create_detection_group

Creates a group when none fits.

**Input:** `name` (string, 1-255 characters, required).

**Response:** `{ "id": "<uuid>", "name": "Payments", "message": "Group 'Payments' created" }`

---

#### preview_detection

Dry-runs a `regex` or `conditional` detection against recent spans without saving it. Run it before `create_detection` for those types, and create only if it flags something.

**Input:**

| Parameter | Type | Required | Description |
| - | - | - | - |
| `type` | `regex` \| `conditional` | Yes | `classifier` and `pii` can't be previewed |
| `config` | object | Yes | regex: `input_pattern` and/or `output_pattern`, optional `operator` (default `OR`) and `case_sensitive` (default `false`). conditional: `{ "root": { "type": "group", "logic": "AND", "children": [ ... ] } }` |
| `run_on` | object | No | `frequency`: `trace` (default), `span_type` (with `span_types`), or `span_name` (with `span_names`) |
| `timeframe_days` | integer 1-365 | No | How far back to scan |
| `limit` | integer 1-500 | No | Sample spans to return, default 50 |

**Response:**

```json
{
  "total_count": 6,
  "samples": [
    {
      "span_id": "00f067aa0ba902b7",
      "span_name": "compose_answer",
      "span_type": "LLM",
      "matched_input": "",
      "matched_output": "Your payment failed. Please try again."
    }
  ]
}
```

---

#### create_detection

Creates the detection and starts a 14-day backfill.

**Input:**

| Parameter | Type | Required | Description |
| - | - | - | - |
| `display_name` | string | Yes | Name shown in the dashboard |
| `group_id` | UUID | Yes | From `list_detection_groups` or `create_detection_group` |
| `type` | `classifier` \| `regex` \| `conditional` \| `pii` | Yes | Detection type |
| `config` | object | Yes | classifier: `{ "classifier_slug": "jailbreaking" }` (or `nsfw`, `hate`, `refusals`). regex and conditional: as in `preview_detection`. pii: optional `entities`, for example `["EMAIL_ADDRESS", "PHONE_NUMBER"]` (omit for all) |
| `description` | string | No | What the detection flags |
| `threshold` | number 0-1 | No | Default 0.5 |
| `run_on` | object | No | As in `preview_detection` |

**Response:**

```json
{
  "id": "6512bd43-d9ca-4e1a-9b5c-2f3e4d5a6b7c",
  "slug": "payment_failed_answer",
  "display_name": "Payment failed answer",
  "group_name": "Payments",
  "type": "regex",
  "backfill_status": "pending",
  "message": "Detection created. A 14-day backfill is running to score recent traces; it will appear scoring in the dashboard shortly."
}
```

Use `get_detection_status` to follow the backfill.

---

### Incident fix tools

These tools read and update fixes: the investigation records, with root cause, evidence, and recommended action, that appear as incidents on the **Incidents** page. They don't list every incident on that page; incidents that Neatlogs groups from production activity without a fix are read in the dashboard.

A typical flow is `triage_list` → `triage_get` → `triage_accept` → `triage_update_status` (`in_progress`, then `resolved` after you ship the change).

> **Warning:** Every write tool requires `user_email`, the email of an active member of the project's organization, and records that person as the actor. Ask the user before calling a write tool.

#### triage_list

Lists fixes for the project, up to 50.

**Input:**

| Parameter | Type | Required | Description |
| - | - | - | - |
| `status` | string | No | `draft` (awaiting review), `open` (default), `in_progress`, `resolved`, or `archived` |
| `severity` | string | No | `critical`, `high`, `medium`, or `low` |
| `category` | string | No | Layer to change: `prompt`, `tool`, `model`, `config`, or `cost` |
| `triage_label` | string | No | Failure pattern: `prompt_regression`, `hallucination`, `tool_contract_misuse`, `retrieval_miss`, `latency_anomaly`, `cost_anomaly`, `orchestration_inefficiency`, `guardrail_bypass`, `user_frustration_signal`, or `silent_degradation` |

**Response:**

[Long code sample left out. It is on the page.]

---

#### triage_get

Returns one fix in full.

**Input:** `triage_id` (UUID, required).

**Response:** `triage_id`, `title`, `status`, `severity`, `category`, `triage_label`, `workflow_name`, `source`, `thread_id`, `root_cause`, `evidence_reasoning`, `recommended_action` (`title`, `steps`, `verification`, `risk_assessment`, `rollback_plan`), `recommended_action_md`, `confidence`, `confidence_factors`, `linked_trace_ids`, `cloud_agent_runs` (each with `status`, `provider`, and `pr_url`), `accepted_by`, `accepted_at`, `resolved_by`, `resolved_at`, `resolution_note`, `created_at`, and `updated_at`.

---

#### triage_get_investigation

Reloads the investigation that produced a fix: its steps, the resulting fix, and the linked traces.

**Input:** `thread_id` (UUID, required). Use the `thread_id` from `triage_list` or `triage_get`, not the `triage_id`.

**Response:** `{ "thread_id": "<uuid>", "status": "...", "steps": [ ... ], "triage_card": { ... }, "linked_traces": [ ... ] }`

---

#### triage_list_steps

Lists the investigation steps (each tool call or model hop) behind a fix.

**Input:** `triage_id` (UUID, required).

**Response:** `{ "triage_id": "<uuid>", "steps": [ ... ] }`

---

#### triage_list_versions

Lists saved versions of a fix's editable sections: root cause, evidence, and recommended action. Every edit, from the dashboard, an agent, or MCP, adds a version.

**Input:** `triage_id` (UUID, required).

**Response:** `{ "triage_id": "<uuid>", "count": 3, "latest_version_no": 3, "versions": [ ... ] }`

---

#### triage_get_version

Reads one saved version.

**Input:** `triage_id` (UUID, required) and `version_no` (positive integer, required).

---

#### triage_accept

Accepts a draft fix so it moves onto the team's board (`draft` → `open`).

**Input:** `triage_id` (UUID, required) and `user_email` (required).

**Response:** `{ "id": "<uuid>", "status": "open", "message": "Fix accepted" }`

---

#### triage_dismiss

Dismisses a fix that is no longer relevant, a false positive, or fixed elsewhere. Its status becomes `archived`.

**Input:** `triage_id` and `user_email` (required), and `resolution_note` (optional, shown to future readers).

**Response:** `{ "id": "<uuid>", "status": "archived", "message": "..." }`

---

#### triage_update_status

Moves a fix to `in_progress`, `resolved`, or `archived`. Setting `resolved` opens the verification watch window.

**Input:**

| Parameter | Type | Required | Description |
| - | - | - | - |
| `triage_id` | UUID | Yes | Fix to move |
| `user_email` | string | Yes | Acting member's email |
| `status` | `in_progress` \| `resolved` \| `archived` | Yes | Target status |
| `resolution_note` | string | For `resolved` and `archived` | What shipped, or why it is closed |

**Response:** `{ "id": "<uuid>", "status": "resolved", "message": "Fix status set to 'resolved'" }`

---

#### triage_update

Edits a fix without changing its status. Pass at least one field. Editing `root_cause`, `evidence_reasoning`, or `recommended_action_md` adds a version.

**Input:** `triage_id` and `user_email` (required), plus any of `title`, `severity` (`critical`, `high`, `medium`, `low`), `triage_label`, `resolution_note`, `root_cause`, `evidence_reasoning`, and `recommended_action_md` (Markdown).

**Response:** `{ "id": "<uuid>", "status": "open", "message": "Fix updated", "updated_fields": ["severity", "root_cause"] }`

---

#### triage_restore_version

Restores an earlier version of root cause, evidence, and recommended action as current. Title, severity, status, and notes are unchanged, and other versions stay in history.

**Input:** `triage_id` and `user_email` (required), and `version_no` (positive integer, required).

**Response:** `{ "id": "<uuid>", "version_no": 4, "restored_from": 2, "message": "..." }`

---

### Service-account sessions

An organization service-account token (`nlsa_` prefix) can also open an MCP session. Send the project ID in the `x-project-id` header. These sessions expose only read tools, and each call is checked against the account's permissions and scopes: `ping`, `whoami`, `search_traces`, `get_trace_context`, `get_trace_evaluations`, `get_project_analytics`, `list_detections`, `get_detection_trend`, `list_detection_groups`, `get_detection_capabilities`, and `get_detection_status`. They also add incident read tools: `list_incidents`, `get_incident`, `list_incident_traces`, `list_incident_spans`, and `get_incident_span_payload`. See [Public API authentication](https://docs.neatlogs.com/api-reference/authentication) for service accounts.

---

### Errors

A tool error looks like this inside the JSON-RPC `result`:

```json
{
  "isError": true,
  "content": [
    {
      "type": "text",
      "text": "{\"error\":\"Trace not found: 4bf92f3577b34da6a3ce929d0e0e4736\",\"errorCode\":\"not_found\"}"
    }
  ]
}
```

| `errorCode` | Meaning |
| - | - |
| `invalid_argument` | A parameter is missing or invalid, or the result is too large |
| `not_found` | The trace, detection, fix, or user email doesn't exist in this project |
| `conflict` | The change conflicts with the current state |
| `forbidden` | The credential isn't allowed to do this |
| `not_enabled` | The feature or parameter isn't enabled on this deployment |
| `rate_limited` | Capacity is exhausted; retry with backoff |
| `timeout` | The call exceeded its time limit |
| `upstream_unavailable` | A dependent service failed; retry |
| `internal_error` | Unexpected server failure |

Transport errors (missing or invalid key, unknown session, rate limit) are plain HTTP responses. See [Error handling](https://docs.neatlogs.com/guides/mcp-integration#error-handling).

---

### Limits

| Limit | Value | Notes |
| - | - | - |
| Request body | 1 MB | POST requests must use `Content-Type: application/json` |
| Tool result | 2 MB | Larger results return `invalid_argument`; narrow the query or paginate |
| Tool time limit | 15 seconds | Per call |
| `log_trace` payload | About 700 KB | Split larger traces across calls |
| Search results | 100 per call | Default 20; page with `offset` |
| Trace spans | 200 per call | Default 50; page with `offset` |
| Rate limit | 60 tool calls per minute per project | Default; shared by every session and key for the project. `ping`, `initialize`, `tools/list`, and stream requests don't count |
| Idle session | 10 minutes | Sessions with no requests close; start a new one |
| Concurrent sessions | 128 per project, 256 per organization | New sessions beyond this get HTTP 429 |

---

### See Also

- [MCP Integration Guide](https://docs.neatlogs.com/guides/mcp-integration) - Connection, sessions, and workflow examples
- [Create a detection](https://docs.neatlogs.com/docs/monitoring/create-a-detection) - Decide what a detection should catch before authoring it here
- [Span Kinds](https://docs.neatlogs.com/sdk/span-kinds) - `MCP_TOOL` and the other span kinds `log_trace` accepts
- [Long-Running Sessions](https://docs.neatlogs.com/guides/long-running-sessions) - Follow a cloud coding-agent run from an incident until it opens a pull request

---

## OpenAI

https://docs.neatlogs.com/integrations/openai

Trace the OpenAI SDK in Python and TypeScript.

Wrap the OpenAI client and `chat.completions.create` and `responses.create` calls are captured as `LLM` spans with the prompt, response, token counts, and model. In Python, `embeddings.create` is also traced (as an `EMBEDDING` span). The Python wrapper also covers `chat.completions.parse`, `responses.parse`, legacy `completions`, images, audio, and moderations. The TypeScript wrapper covers chat completions and the Responses API.

#### Prerequisites

```bash tab="Python"
pip install -U "neatlogs[openai]" openai
```

```bash tab="TypeScript"
npm install neatlogs@latest openai
```

The `openai` extra installs `openai>=1.0.0`. The TypeScript SDK needs Node.js 18 or later.

#### Usage

[Long code sample left out. It is on the page.]

[Long code sample left out. It is on the page.]

That's the whole setup - the parentless `LLM` span is a valid trace root, so this renders in the dashboard with no extra wrapper. Non-root operations such as embeddings receive one automatic `WORKFLOW` parent when needed. Streaming and async clients (`AsyncOpenAI`) are traced too, and token counts are recorded even for streamed responses.

> Making several calls in one run? [Group them into one trace](https://docs.neatlogs.com/integrations#grouping-calls-into-one-trace) with a `WORKFLOW` root.

> **TypeScript:** `wrapOpenAI` is the supported path. TypeScript integrations are explicit; there is no provider-key auto-instrumentation surface. See [TypeScript SDK → Supported Libraries](https://docs.neatlogs.com/sdk/typescript#supported-libraries).

#### Sessions & end-user

Say you're building a chatbot on OpenAI and want every back-and-forth turn to land under one session, tied to whoever is chatting — just wrap your calls in `identify()` and Neatlogs stitches them together. Since `neatlogs.wrap()` already opened the trace root for your OpenAI client, there's nothing extra to thread through: the wrapped call simply picks up the session and end-user from the `identify()` surrounding it:

```python tab="Python"
# Same session_id every turn → one session; end_user_id attributes it to your user.
with neatlogs.identify(session_id=f"conv_{conversation_id}", end_user_id=user_id):
    resp = client.chat.completions.create(
        model="gpt-4o",
        messages=[{"role": "user", "content": message}],
    )
```

```typescript tab="TypeScript"
// Same sessionId every turn → one session; endUserId attributes it to your user.
await identify(
  { sessionId: `conv_${conversationId}`, endUserId: userId },
  async () => {
    await client.chat.completions.create({
      model: 'gpt-4o',
      messages: [{ role: 'user', content: message }],
    });
  },
);
```

The one rule to remember: hand back the same `session_id` on every turn, and the whole conversation stays glued together.

Not every run is a conversation. A **standalone workflow** — a one-off job, not a back-and-forth — is a single trace with no turns to group. You still attribute it to the customer it ran for, sourcing the id and any metadata from your own user or request object:

> **Warning:** **A standalone workflow must not carry a `session_id`.** Omit it entirely — Neatlogs sets `session_id = trace_id`, so the run is its own single-turn session, fully attributed to the end-user. Reusing one `session_id` across unrelated runs wrongly folds them into a single multi-turn conversation.

```python tab="Python"
def summarize(document, user):
    # Standalone workflow — attribute to the end-user; do NOT pass session_id.
    with neatlogs.identify(
        end_user_id=str(user.id),
        end_user_metadata={"plan": user.plan},
    ):
        resp = client.chat.completions.create(
            model="gpt-4o",
            messages=[{"role": "user", "content": f"Summarize:\n{document}"}],
        )
        return resp.choices[0].message.content
```

```typescript tab="TypeScript"
async function summarize(document, user) {
  // Standalone workflow — attribute to the end-user; do NOT pass sessionId.
  return identify(
    { endUserId: String(user.id), endUserMetadata: { plan: user.plan } },
    async () => {
      const resp = await client.chat.completions.create({
        model: 'gpt-4o',
        messages: [{ role: 'user', content: `Summarize:\n${document}` }],
      });
      return resp.choices[0].message.content;
    },
  );
}
```

For the complete picture, dig into [Sessions](https://docs.neatlogs.com/sdk/sessions) and [End-User Identity](https://docs.neatlogs.com/sdk/end-user-identity).

---

## OpenAI Agents SDK

https://docs.neatlogs.com/integrations/openai-agents

Trace the OpenAI Agents SDK in Python and TypeScript.

Register the Neatlogs trace processor once, and all agent runs, LLM generations, and tool calls from the OpenAI Agents SDK are captured.

#### Prerequisites

```bash tab="Python"
pip install -U "neatlogs[openai-agents]" openai-agents
```

```bash tab="TypeScript"
npm install neatlogs@latest @openai/agents
```

#### Usage

```python tab="Python"
import os
import neatlogs

neatlogs.init(api_key=os.environ["NEATLOGS_API_KEY"], workflow_name="openai-agents-demo")

from agents import Agent, Runner, add_trace_processor

add_trace_processor(neatlogs.openai_agents_processor())

agent = Agent(name="assistant", instructions="Be concise.")
result = Runner.run_sync(agent, "In one sentence, what is the OpenAI Agents SDK?")
print(result.final_output)

neatlogs.flush()
neatlogs.shutdown()
```

[Long code sample left out. It is on the page.]

The processor produces a `WORKFLOW` trace root for each agent run, with nested `AGENT`, `LLM` generation, and `TOOL` spans for each tool call — no manual `@span` / `span()` wrapping needed. In Python, handoffs appear as `AGENT` spans, guardrails as `GUARDRAIL` spans, and MCP tool listings as `TOOL` spans.

#### Sessions & end-user

Say a user chats with your OpenAI Agents app across several turns and you want every `Runner.run_sync` call stitched into one session, attributed to that person. The processor opens a `WORKFLOW` root for each agent run, so wrap the run in `identify()` and that root — plus every span beneath it — picks up the session and end-user:

```python tab="Python"
# Same session_id every turn → one session; end_user_id attributes it to your user.
with neatlogs.identify(session_id=f"conv_{conversation_id}", end_user_id=user_id):
    result = Runner.run_sync(agent, message)
```

```typescript tab="TypeScript"
// Same sessionId every turn → one session; endUserId attributes it to your user.
await identify(
  { sessionId: `conv_${conversationId}`, endUserId: userId },
  async () => {
    await run(agent, message);
  },
);
```

Keep reusing that same `session_id` across every run and the turns collapse into a single conversation.

Not every run is a conversation. A **standalone workflow** — a one-off job, not a back-and-forth — is a single trace with no turns to group. Attribute it to the customer it ran for, sourcing the id and any metadata from your own user or request object. When the workflow makes **several** agent runs, wrap them in `trace()` so they roll up into one trace (each `Runner.run_sync` otherwise opens its own root); a single run can use `identify()` instead:

> **Warning:** **A standalone workflow must not carry a `session_id`.** Omit it entirely — Neatlogs sets `session_id = trace_id`, so the run is its own single-turn session, fully attributed to the end-user. Reusing one `session_id` across unrelated runs wrongly folds them into a single multi-turn conversation.

```python tab="Python"
def run_report(topic, user):
    # Multi-step workflow — trace() fuses both runs into ONE trace; no session_id.
    with neatlogs.trace(
        "report",
        end_user_id=str(user.id),
        end_user_metadata={"plan": user.plan},
    ):
        draft = Runner.run_sync(writer_agent, topic)
        return Runner.run_sync(editor_agent, draft.final_output)
```

```typescript tab="TypeScript"
async function runReport(topic, user) {
  // Multi-step workflow — trace() fuses both runs into ONE trace; no sessionId.
  return trace(
    { name: 'report', endUserId: String(user.id), endUserMetadata: { plan: user.plan } },
    async () => {
      const draft = await run(writerAgent, topic);
      return run(editorAgent, draft.finalOutput);
    },
  );
}
```

The [Sessions](https://docs.neatlogs.com/sdk/sessions) and [End-User Identity](https://docs.neatlogs.com/sdk/end-user-identity) guides walk through the whole model.

---

## opencode Plugin

https://docs.neatlogs.com/integrations/opencode

Capture every opencode session as a trace in Neatlogs via its plugin system.

[opencode](https://opencode.ai) is a standalone CLI coding agent. Neatlogs hooks
into its **plugin system**: opencode loads the Neatlogs plugin in-process and the
plugin records each **turn** as its own trace — the assistant turn, tool
executions, token counts, and cost — then ships it to Neatlogs. No `init()` call
or code changes in your project are required.

Each turn is a separate trace (opened on `chat.message`, closed on `session.idle`
after the turn's full tool-loop settles). All the turn-traces of one session are
grouped together in the UI by `neatlogs.session.id`.

The plugin ships spans with a direct, awaited export on each turn (the same
model as the [Claude Code plugin](https://docs.neatlogs.com/integrations/claude-code)), so traces land
reliably even though `opencode run` is short-lived. An awaited dispose hook lets
any in-flight span POSTs settle before a short-lived `opencode run` exits.

---

#### What gets captured

Each opencode turn becomes a trace with this span tree:

| Span | What it represents |
| - | - |
| **Workflow** | `opencode.turn` — the turn root, with the prompt as input and the final reply as output |
| **LLM** | One per assistant message — model, provider, token counts, cost, `neatlogs.llm.finish_reason`, and the assistant text (or the tool call it decided to make) |
| **Tool** | Each tool execution (read, edit, bash, …) with its input and output |

Every span carries the opencode session id as both `neatlogs.conversation.id` and
`neatlogs.session.id`, so all of a session's turn-traces group together in the UI.

---

#### Set up (local plugin file)

opencode auto-loads any `*.ts` under `.opencode/plugin/` in your project (or
`~/.config/opencode/plugin/` globally). Create a plugin file that re-exports the
Neatlogs plugin:

```typescript title=".opencode/plugin/neatlogs.ts"
export { NeatlogsOpencodePlugin as default } from 'neatlogs/opencode';
```

Add a `package.json` next to your project so opencode can resolve the `neatlogs`
import:

```json title="package.json"
{
  "type": "module",
  "dependencies": {
    "neatlogs": "^1.1.30"
  }
}
```

Then run `npm install` (or `pnpm install`).

> **Note:** Once `neatlogs` is installed as an npm dependency you can alternatively register
> it through `opencode.json` with `{ "plugin": ["neatlogs/opencode"] }`. Use the
> `neatlogs/opencode` subpath — the package root doesn't export the plugin as its
> default.

---

#### Run

Set your project key in the environment, then use opencode as usual:

```bash
export NEATLOGS_API_KEY=YOUR_PROJECT_KEY

# one-shot
opencode run -m openrouter/openai/gpt-4o-mini "Read README.md and summarize it"

# or interactive
opencode
```

Each turn shows up in Neatlogs as its own trace — LLM spans and tool spans
nested under the `opencode.turn` workflow root — with all of a session's turns
grouped by `neatlogs.session.id`.

---

#### Configuration

The plugin reads these environment variables:

| Variable | Purpose |
| - | - |
| `NEATLOGS_API_KEY` | Required - your Neatlogs project key |
| `NEATLOGS_ENDPOINT` | Backend base URL (default: `https://ingest.neatlogs.com`; EU projects use `https://eu.ingest.neatlogs.com`) |
| `NEATLOGS_DEBUG` | Set to `true` for debug logging |

System prompts are captured by the plugin without a separate opt-in environment variable. The workflow label is `opencode`.

> **Note:** `YOUR_PROJECT_KEY` is the same Neatlogs project API key you use for the SDK —
> opencode sessions land in that project alongside your application traces.

---

## OpenRouter

https://docs.neatlogs.com/integrations/openrouter

Trace OpenRouter in Python and TypeScript.

OpenRouter gives you 200+ models through one API. The Python SDK (`openrouter`) and the TypeScript agent SDK (`@openrouter/agent`) are both traced with `provider="openrouter"`. In Python, `system` is set to the underlying model vendor (openai / anthropic / google / …) inferred from the `vendor/model` slug; in TypeScript, `system` is `openrouter`.

#### Prerequisites

```bash tab="Python"
pip install -U neatlogs openrouter
```

```bash tab="TypeScript"
npm install neatlogs@latest @openrouter/agent
```

#### Usage

[Long code sample left out. It is on the page.]

[Long code sample left out. It is on the page.]

The parentless `LLM` span is a valid root, so this renders with no extra wrapper. Non-root embeddings and rerank operations receive a workflow parent when needed. The Python SDK traces Chat Completions (`chat.send` and `chat.send_async`), the Responses API (`beta.responses.send` and `send_async`), embeddings (`embeddings.generate`), and rerank (`rerank.rerank`). The TypeScript `@openrouter/agent` LLM span is finalized when you consume the result (`getText()` / `getResponse()`). Sampling params are recorded as model settings, and streaming is supported. In TypeScript, to trace the standalone `callModel` helper instead of the client method, wrap it with `wrapCallModel(callModel)` (from `neatlogs/openrouter-agent`) and call it as `trackedCallModel(openrouter, { ... })`.

> Making several calls in one run? [Group them into one trace](https://docs.neatlogs.com/integrations#grouping-calls-into-one-trace) with a `WORKFLOW` root.

#### Sessions & end-user

Say you're running a chatbot on OpenRouter and want every back-and-forth turn stitched into one conversation and tied to the person on the other end — Neatlogs handles that now. Just wrap each call in `identify()`; since `wrap()` already opens the trace root, the OpenRouter call inside picks up the session and end-user automatically:

```python tab="Python"
# Same session_id every turn → one session; end_user_id attributes it to your user.
with neatlogs.identify(session_id=f"conv_{conversation_id}", end_user_id=user_id):
    resp = client.chat.send(
        model="openai/gpt-4o-mini",
        messages=[{"role": "user", "content": message}],
    )
```

```typescript tab="TypeScript"
// Same sessionId every turn → one session; endUserId attributes it to your user.
await identify(
  { sessionId: `conv_${conversationId}`, endUserId: userId },
  async () => {
    const result = openrouter.callModel({
      model: 'openai/gpt-4o-mini',
      input: message,
    });
    await result.getText();
  },
);
```

The trick is simply reusing the same `session_id` for the whole conversation — that's what keeps the turns together.

Not every run is a conversation. A **standalone workflow** — a one-off job, not a back-and-forth — is a single trace with no turns to group. You still attribute it to the customer it ran for, sourcing the id and any metadata from your own user or request object:

> **Warning:** **A standalone workflow must not carry a `session_id`.** Omit it entirely — Neatlogs sets `session_id = trace_id`, so the run is its own single-turn session, fully attributed to the end-user. Reusing one `session_id` across unrelated runs wrongly folds them into a single multi-turn conversation.

```python tab="Python"
def summarize(document, user):
    # Standalone workflow — attribute to the end-user; do NOT pass session_id.
    with neatlogs.identify(
        end_user_id=str(user.id),
        end_user_metadata={"plan": user.plan},
    ):
        resp = client.chat.send(
            model="openai/gpt-4o-mini",
            messages=[{"role": "user", "content": f"Summarize:\n{document}"}],
        )
        return resp
```

```typescript tab="TypeScript"
async function summarize(document, user) {
  // Standalone workflow — attribute to the end-user; do NOT pass sessionId.
  return identify(
    { endUserId: String(user.id), endUserMetadata: { plan: user.plan } },
    async () => {
      const result = openrouter.callModel({
        model: 'openai/gpt-4o-mini',
        input: `Summarize:\n${document}`,
      });
      return result.getText();
    },
  );
}
```

Dig into [Sessions](https://docs.neatlogs.com/sdk/sessions) and [End-User Identity](https://docs.neatlogs.com/sdk/end-user-identity) when you want the full picture.

---

## Pi Agent

https://docs.neatlogs.com/integrations/pi-agent

Trace maintained and legacy Pi Agent applications with Neatlogs.

Use `piAgentHooks()` with Pi's maintained `Agent` or `AgentHarness`. Neatlogs listens
to Pi lifecycle events and produces nested Agent, Chain, LLM, and Tool spans. The
wrapper is per-instance, so there is no import-order requirement.

### Install

```bash tab="npm"
npm install neatlogs@latest @earendil-works/pi-agent-core @earendil-works/pi-ai
```

```bash tab="pnpm"
pnpm add neatlogs@latest @earendil-works/pi-agent-core @earendil-works/pi-ai
```

Maintained Pi 0.83 requires Node.js 22.19 or newer. The wrapper remains compatible
with legacy `@mariozechner/pi-agent-core` projects through the same event interface.
Pi packages are ESM-only; import them from an ESM project, `.mts`, or `.mjs` file.

### Agent

[Long code sample left out. It is on the page.]

`piAgentHooks()` patches in place and returns the same object. Calling it twice on
one object is a no-op.

### AgentHarness

The maintained package adds sessions, resources, branching, and compaction through
`AgentHarness`. Pass the harness itself to the same helper:

```typescript
import { AgentHarness } from '@earendil-works/pi-agent-core';

const harness = piAgentHooks(
  new AgentHarness({ session, models, model, tools, resources }),
);

await harness.prompt('Investigate incident INC-42.');
await harness.navigateTree(targetEntryId, { summarize: true });
await harness.compact();
```

Ordinary harness prompts use Pi's Agent lifecycle events. `compact()` and summarizing
`navigateTree()` make model calls outside that event loop, so the wrapper captures
them explicitly as `WORKFLOW → CHAIN → LLM`. Non-summarizing navigation produces no
fake LLM span. Pure configuration, session persistence, labels, bookmarks, branches,
and repository operations do not produce spans because they perform no model/tool work.

### Trace shape

```text
AGENT pi_agent.run
└─ CHAIN pi_agent.turn.N
   ├─ LLM pi_agent.llm.<model>
   └─ TOOL pi_agent.tool.<name>
```

Captured data includes run and turn I/O, tool arguments/results, provider and model,
tool calls, token counts, Pi's exact `usage.cost.total`, stop reason, streaming state,
and time to first token. Parallel tool calls remain separate through Pi's `toolCallId`.
Aborted and failed calls close every open span and mark the affected tree as ERROR.

Steering and follow-up messages become further Chain turns in the same run. A later
`prompt()` is a new trace; use a stable session ID to group those conversational turns.

### Sessions and end-users

Bind identity around the operation that creates the root span:

```typescript
import { identify } from 'neatlogs';

await identify(
  { sessionId: conversationId, endUserId: user.id },
  () => harness.prompt(message),
);
```

Reuse the same `sessionId` for each turn of one conversation. For a standalone job,
omit `sessionId` and provide only the end-user identity.

### Functional loops

Functional loop APIs have no object to wrap. Feed every event into a fresh
`tracePiAgentEvents()` listener:

```typescript
import { agentLoop } from '@earendil-works/pi-agent-core';
import { tracePiAgentEvents } from 'neatlogs/pi-agent';

const listener = tracePiAgentEvents(() => context.messages);
const stream = agentLoop(prompts, context, config, undefined, streamFn);
for await (const event of stream) listener(event);
context.messages.push(...(await stream.result()));
```

The same listener works in the sink passed to `runAgentLoop`. The prompt-taking forms
run on a copy of `context.messages`, so append returned messages before a continuation.
Pass `() => context.messages` so continuation input can be recovered.

### Standalone stream functions

Use `tracePiStream()` only for a model stream called outside an Agent or functional loop:

```typescript
import { tracePiStream } from 'neatlogs/pi-agent';

const traced = tracePiStream(
  async (...args: Parameters<typeof streamFn>) => streamFn(...args),
);
const stream = await traced(model, modelContext);
for await (const event of stream) consume(event);
const result = await stream.result();
```

It supports both `EventStream` and `Promise<EventStream>`, observes iteration without
consuming it, records streaming/TTFT and usage, and closes spans on synchronous or
asynchronous failure. Standalone calls receive a `pi_agent.stream` Workflow root.

> **Warning:** Do not wrap the same Pi-routed provider call with `wrapOpenAI`, `wrapAnthropic`, or
> `tracePiStream()`. The Pi event path already records it, so a second wrapper creates
> duplicate LLM spans. Provider wrappers are only for calls made directly outside Pi.

Await every active run before the final `flush()`/`shutdown()`. `waitForIdle()` is
useful when work was started elsewhere or queue operations may still be active.

---

## Pydantic AI

https://docs.neatlogs.com/integrations/pydantic-ai

Trace a Pydantic AI agent with Neatlogs (Python).

Wrap a Pydantic AI `Agent` with `neatlogs.wrap()` and its runs — model calls and tool calls — are captured.

#### Prerequisites

```bash
pip install -U "neatlogs[pydantic-ai]" pydantic-ai
```

#### Usage

```python
import os
import neatlogs

neatlogs.init(api_key=os.environ["NEATLOGS_API_KEY"], workflow_name="pydantic-ai-demo")

from pydantic_ai import Agent

agent = neatlogs.wrap(Agent("openai:gpt-4o", system_prompt="Be concise."))

result = agent.run_sync("In one sentence, what is Pydantic AI?")
print(result.output)

neatlogs.flush()
neatlogs.shutdown()
```

`wrap()` covers `run`, `run_sync`, `run_stream`, and `iter`. The agent run becomes an `AGENT` trace root automatically, with nested `LLM` and `TOOL` spans — no manual `WORKFLOW` wrapper needed. Add one only to group several agent runs into a single trace.

> **Note:** If you pass `instrumentations=["pydantic_ai"]` to `neatlogs.init()`, Neatlogs uses Pydantic AI's built-in OpenTelemetry traces instead, and `wrap()` leaves the agent unchanged. Pick one path.

#### Sessions & end-user

Say your Pydantic AI agent runs a handful of times over one back-and-forth and you want all of it filed under a single session, credited to the person you're serving — Neatlogs handles that. Wrap the run in `identify()` and the root the Agent opens picks up the session and end-user from that block:

```python
# Same session_id every turn → one session; end_user_id attributes it to your user.
with neatlogs.identify(session_id=f"conv_{conversation_id}", end_user_id=user_id):
    result = agent.run_sync(message)
```

Not every run is a conversation. A **standalone workflow** — a one-off job, not a back-and-forth — is a single trace with no turns to group. You still attribute it to the customer it ran for, sourcing the id and any metadata from your own user or request object:

> **Warning:** **A standalone workflow must not carry a `session_id`.** Omit it entirely — Neatlogs sets `session_id = trace_id`, so the run is its own single-turn session, fully attributed to the end-user. Reusing one `session_id` across unrelated runs wrongly folds them into a single multi-turn conversation.

```python
def summarize(document, user):
    # Standalone workflow — attribute to the end-user; do NOT pass session_id.
    with neatlogs.identify(
        end_user_id=str(user.id),
        end_user_metadata={"plan": user.plan},
    ):
        return agent.run_sync(f"Summarize:\n{document}").output
```

[Sessions](https://docs.neatlogs.com/sdk/sessions) and [End-User Identity](https://docs.neatlogs.com/sdk/end-user-identity) walk through the whole model.

---

## Agent Skills

https://docs.neatlogs.com/integrations/skills

Teach your coding agent to instrument code with Neatlogs correctly.

Neatlogs publishes [Agent Skills](https://agentskills.io) that give your coding agent — Claude Code, Cursor, Codex, Windsurf, and others — expert knowledge of the Neatlogs SDK. Once installed, the agent knows the correct `@span` / `trace()` patterns, when to use `wrap()` versus auto-instrumentation, how prompt-template tracking works, and the framework-specific helpers — so when you ask it to "add Neatlogs tracing to my OpenAI calls," it does it the right way instead of guessing.

> **Note:** Agent Skills teach Codex to instrument **your application**. To capture Codex's
> own turns, tools, and subagents, use the separate [`@neatlogs/codex`
> integration](https://docs.neatlogs.com/integrations/codex).

---

#### Install

The recommended way works across every agent. Run it from your project folder (requires Node.js):

```bash
npx skills add neatlogs/skills --skill "neatlogs-py"
```

The CLI auto-detects which agent you have installed and links the skill into its
skills directory. Choose `neatlogs-ts` for TypeScript, `neatlogs-go` for Go, or
`neatlogs-ingest` when the application uses another language and sends JSON or
OTLP directly. Choose `neatlogs-public-api-cli` when the agent needs to read
traces or manage a cloud project through the Public API or standalone CLI.

For a global install (available in every project):

```bash
npx skills add neatlogs/skills --skill "neatlogs-py" -g
```

To target a specific agent explicitly:

```bash
npx skills add neatlogs/skills --skill "neatlogs-py" --agent "claude-code"
npx skills add neatlogs/skills --skill "neatlogs-py" --agent "cursor"
```

> **Note:** No Node.js? Just ask your agent in chat: *"Install the Neatlogs AI skill from github.com/neatlogs/skills"* — it will clone the repo and link the skill itself.

---

#### Core skills

| Skill | Stack | Covers |
| - | - | - |
| `neatlogs-py` | Python | Decorators, spans, prompt templates, and framework integrations for the Python SDK |
| `neatlogs-ts` | TypeScript / Node.js | Span wrappers, explicit provider/framework helpers, and prompt templates for the TypeScript SDK |
| `neatlogs-go` | Go | Gemini wrapping, custom spans, unsupported providers, and request identity for the Go SDK |
| `neatlogs-ingest` | Other languages | Nested JSON ingest or OTLP/gRPC for applications without a Neatlogs SDK |
| `neatlogs-public-api-cli` | Public API / terminal | Project-scoped authentication, trace readback and pagination, and the standalone `neatlogs-cli` |
| `neatlogs-local-testing` | Any agent you test | Run an A/B test of your agent with [Experiments (beta)](https://docs.neatlogs.com/docs/experiments): cases, judge, detections, rounds and results. The experiments setup prompt installs it for Claude Code and Codex. Steps and commands: [Reference for coding agents](https://docs.neatlogs.com/docs/experiments/agent-reference) |

The repository also includes focused framework skills for OpenAI, LangChain,
LangGraph, CrewAI, Mastra, the Vercel AI SDK, and more, so an agent can load only
the guidance relevant to the detected stack.

The [Skills source catalog](https://github.com/neatlogs/skills/tree/main/skills)
lists the current skills. The [latest published skill menu](https://github.com/neatlogs/skills/releases/latest/download/skill-menu.json)
lists the packages in the latest Skills release.

---

#### Claude Code — native plugin install

Claude Code (CLI, desktop, and IDE extensions) can install this as a plugin instead.

**Slash commands (CLI / desktop):**

```
/plugin marketplace add neatlogs/skills
/plugin install neatlogs-py@neatlogs
```

The `neatlogs` marketplace also lists `neatlogs-ts`, `neatlogs-go`, `neatlogs-ingest`, and `neatlogs-public-api-cli`. Install the one that matches your stack, for example `/plugin install neatlogs-ts@neatlogs`.

**GUI (VS Code / JetBrains extension):** open the Claude Code panel → **Manage Plugins** → **Marketplaces** → paste `https://github.com/neatlogs/skills` → **Add**, then switch to the **Plugins** tab and install `neatlogs-py`. Restart Claude Code when prompted.

---

#### Where the skill is installed

| Agent | Project-level | Global |
| - | - | - |
| Claude Code | `.claude/skills/neatlogs-py/` | `~/.claude/skills/neatlogs-py/` |
| Cursor | `.agents/skills/neatlogs-py/` | `~/.cursor/skills/neatlogs-py/` |
| Codex | `.agents/skills/neatlogs-py/` | `~/.codex/skills/neatlogs-py/` |
| Windsurf | `.windsurf/skills/neatlogs-py/` | `~/.codeium/windsurf/skills/neatlogs-py/` |

`.agents/skills/` is the [open-standard](https://agentskills.io) shared directory that Cursor, Codex, Windsurf, and several other agents all read from.

---

#### Verify it worked

Open your agent and ask any Neatlogs question:

> *"What's the difference between `@span` and `trace()` in neatlogs?"*

If the skill is active, the answer references Neatlogs-specific patterns — the `@span(kind="...")` decorator with kinds like `WORKFLOW`, `AGENT`, `TOOL`, and prompt-template tracking via `trace()`. If the answer is generic, the skill didn't load — restart your agent or check the install path above.

This verifies skill discovery only. It does not prove that an SDK exported a complete trace or that the backend persisted it.

#### Instrumentation and verification

The Wizard detects the project, downloads the needed Skill from the latest
[Skills release](https://github.com/neatlogs/skills/releases/latest), applies
the documented instrumentation, and runs the applicable project checks.
Running Doctor is optional and is not a prerequisite for editing the project.

Afterward, exercise a real application path and verify its persisted trace.
Local installation and build success alone do not prove end-to-end ingestion.

---

#### Update

```bash
# CLI users
npx skills update

# Manual clone users
cd ~/neatlogs-skills && git pull
```

Claude Code plugin users can refresh from **/plugin → Installed** (CLI/desktop) or **Manage Plugins → Marketplaces** (IDE extension).

---

> **Note:** After a successful setup, the [wizard](https://docs.neatlogs.com/docs/get-started/wizard) leaves a project-specific `neatlogs-observability` skill in your project's `.claude/skills/` folder so Claude Code can keep instrumenting new code. It does not install the catalog skills above; add them with `npx skills add` when you want them in other agents or projects.

---

## Strands

https://docs.neatlogs.com/integrations/strands

Trace Strands agents in Python.

The Python Neatlogs hook routes a Strands agent's tracing through Neatlogs and adds input and output content, so the spans render fully in the dashboard. Register it on the agent after you construct it. `neatlogs.wrap(agent)` does the same thing.

#### Prerequisites

```bash
pip install -U "neatlogs[strands]" strands-agents
```

#### Usage

```python
import os
import neatlogs

neatlogs.init(api_key=os.environ["NEATLOGS_API_KEY"], workflow_name="strands-demo")

from strands import Agent
from strands.models import BedrockModel

agent = Agent(model=BedrockModel(model_id="us.anthropic.claude-haiku-4-5-20251001-v1:0"))
neatlogs.strands_hooks(agent)

print(agent("In one sentence, what is Strands?"))
```

> **Warning:** TypeScript Strands is not currently supported. The exported `strandsHooks()` compatibility stub throws because the upstream tracer relies on process-global OpenTelemetry context, which cannot satisfy Neatlogs' private-provider isolation contract.

#### Sessions & end-user

Say a single conversation with your Strands agent runs across a handful of turns and you want them grouped as one session. Strands self-instruments and opens its own trace root, so wrap each turn in `identify()` and that root — plus every span beneath it — picks up the session and end-user:

```python
# Same session_id every turn → one session; end_user_id attributes it to your user.
with neatlogs.identify(session_id=f"conv_{conversation_id}", end_user_id=user_id):
    response = agent(message)
```

Not every run is a conversation. A **standalone workflow** — a one-off job, not a back-and-forth — is a single trace with no turns to group. You still attribute it to the customer it ran for, sourcing the id and any metadata from your own user or request object:

> **Warning:** **A standalone workflow must not carry a `session_id`.** Omit it entirely — Neatlogs sets `session_id = trace_id`, so the run is its own single-turn session, fully attributed to the end-user. Reusing one `session_id` across unrelated runs wrongly folds them into a single multi-turn conversation.

```python
def summarize(document, user):
    # Standalone workflow — attribute to the end-user; do NOT pass session_id.
    with neatlogs.identify(
        end_user_id=str(user.id),
        end_user_metadata={"plan": user.plan},
    ):
        return agent(f"Summarize:\n{document}")
```

For the whole picture, head to [Sessions](https://docs.neatlogs.com/sdk/sessions) and [End-User Identity](https://docs.neatlogs.com/sdk/end-user-identity).

---

## User MCP Catalog

https://docs.neatlogs.com/integrations/user-mcp

How user OAuth MCP discovers, prepares, executes and recovers operations from the shared NeatLogs catalog.

User MCP exposes a small set of generic protocol tools. Product actions are discovered from the backend operation catalog rather than installed as hundreds of individually named tools. Availability depends on the deployment, signed-in actor, scopes, organization/project context and feature gates.

See [native remote connection setup](https://docs.neatlogs.com/guides/mcp-integration#user-oauth-connection) before using this interface. Once enabled and qualified in your deployment, Codex, Claude Code, Cursor, current VS Code, Gemini CLI and current Windsurf / Devin Local can connect directly over HTTP with browser OAuth; a local companion is optional for secret custody. The [legacy project-key tools](https://docs.neatlogs.com/integrations/mcp-tools) belong to a different endpoint and catalog.

### Discovery and execution

| Tool | Purpose |
| - | - |
| `get_execution_identity` | Identify the current authenticated execution principal. |
| `search_actions` | Find relevant permitted product actions in the live catalog. |
| `describe_action` | Read the operation's schemas, target/context, credential policy, effect, confirmation, limits and recovery rules. |
| `prepare_action` | Validate and reserve an invocation without dispatching the feature action. |
| `run_read_action` | Execute a prepared read using the original registered policy/handler pipeline. |
| `run_write_action` | Execute a prepared write or compute action under its declared confirmation and admission rules. |
| `get_action_status` | Read current invocation state under current authorization. |
| `cancel_action` | Request cancellation; accepted work may still require settlement. |
| `get_action_result` | Read an eligible confirmed mutation result using the original invocation. |
| `get_saved_action_result` | Recover an eligible original mutation response using its operation, input and idempotency key after invocation expiry; does not repeat the mutation. |
| `get_compute_execution` / `cancel_compute_execution` | Inspect or cancel a durable compute execution under its current lifecycle policy. |
| `read_action_result` | Read a declared retained result in digest-checked chunks under current authorization. |

Agents must negotiate the catalog version and schema dialect advertised by the server. Catalog v2 is a read-only HTTP/JSON compatibility path. Catalog v4 supports the canonical execution protocol; do not substitute a schema dialect from another version or silently fall back after rejection.

### What an action descriptor contains

The descriptor identifies the operation's HTTP method/path and operation ID, input and response schemas, semantic headers, target/context, allowed credential kinds, OAuth scopes/permissions, read/write/compute effect, confirmation, idempotency and result/recovery behavior. These fields describe the contract; the backend still checks current access at execution and recovery.

CLI and MCP reuse the registered Public API handlers and existing feature services. A matching catalog entry does not prove successful execution, feature activation, usable fixtures or external-provider readiness. A successful job admission does not prove worker completion or artifact contents.

### Credential differences

User OAuth cannot execute an operation that requires a service-account or guest credential. Examples are external incident ingestion, incident-review publication by a service account and guest-review tokens. Use those dedicated credential paths instead.

Secret-producing operations require the supported native custody transport. Wrapped results stay outside the model; explicit local reveal is a separate human action. Do not put unwrapped keys or guest secrets in tool input, a conversation, logs or configuration.

### Context, errors and limits

Use accessible organization/project IDs from normal discovery. The OAuth application client ID is not a user ID. Current membership, resource state, scope and applicable quotas can deny a previously discoverable action.

Use only descriptor-declared parameters, query keys, bodies and semantic headers. Respect explicit pagination limits. Preserve canonical error code/status and distinguish a rejection before invocation from an unknown outcome after sending a write. Never retry an uncertain mutation or job under a fresh key.

Large results must be consumed completely through the declared result protocol with digest/version checks. Receipt capacity and other limits remain enforced across tokens/clients for the same principal; changing identity/project to bypass them is not recovery.

### Activity

Access auditing and feature audits are separate from short-lived invocation state. Audit visibility follows the product's normal roles and entitlements. It is not a conversation transcript.

---

## Vercel AI SDK

https://docs.neatlogs.com/integrations/vercel-ai

Trace the Vercel AI SDK with Neatlogs (TypeScript).

Wrap the `ai` module with `wrapAISDK` to capture `generateText`, `streamText`, `generateObject`, `streamObject`, `embed`, `embedMany`, and `rerank` — including tool calls, token counts, and model names.

Neatlogs supports AI SDK v6 and v7 (`ai >=6 <8`) through the same `wrapAISDK(ai)` API. The wrapper selects v6's `experimental_telemetry` or v7's `telemetry` option automatically.

#### Prerequisites

```bash tab="npm"
npm install neatlogs@latest ai @ai-sdk/openai
```

```bash tab="pnpm"
pnpm add neatlogs@latest ai @ai-sdk/openai
```

AI SDK v6 works with Node.js 18+. AI SDK v7 and its OpenTelemetry adapter require Node.js 22+. `neatlogs` installs `@ai-sdk/otel` automatically as an optional dependency; install `@ai-sdk/otel@^1` explicitly only if your package-manager configuration disables optional dependencies.

#### Usage

[Long code sample left out. It is on the page.]

`wrapAISDK` returns the same module shape in v6 and v7, so you destructure and call the functions exactly as before. `generateText` / `generateObject` / `streamText` / `streamObject` get a parent `WORKFLOW` span with `LLM` and `TOOL` spans nested under it; `embed` / `embedMany` / `rerank` are captured as `CHAIN` spans.

Agents are covered too: construct `ToolLoopAgent` (or v6's `Experimental_Agent` alias) from the wrapped module, for example `const { ToolLoopAgent } = wrapAISDK(ai)`, and the agent's model and tool calls receive the same telemetry configuration.

> **Note:** `wrapAISDK` works regardless of which provider you plug into the AI SDK (OpenAI, Azure, Anthropic, Google, …) — it instruments the SDK functions, not the provider.

For `streamText` / `streamObject`, output and finish-reason metadata are captured from the AI SDK's `onFinish` callback (the tokens arrive after the call returns). Any `onFinish`/`onError` you pass is preserved and still runs. Structured output is mapped to the LLM child, model reasoning is retained as thinking, and v7 `execute_tool` spans retain the complete tool name, nested arguments, and result.

#### Instrument one call directly

`createAITelemetry()` has the same API in both majors; use the option name expected by the installed AI SDK:

[Long code sample left out. It is on the page.]

You can also pass your own tracer to `createAITelemetry({ tracer, functionId, metadata })`. Neatlogs then mirrors the AI SDK's spans to your tracer and to Neatlogs.

#### Sessions & end-user

Say you're building a chatbot on the Vercel AI SDK and want every turn's `generateText` or `streamText` generation to roll up under one session and point back to the person chatting. Since `wrapAISDK` already opens the trace root, wrap the turn in `identify()` and the generation picks up the session and end-user:

```typescript
// Same sessionId every turn → one session; endUserId attributes it to your user.
await identify(
  { sessionId: `conv_${conversationId}`, endUserId: userId },
  async () => {
    await generateText({
      model: openai('gpt-4o-mini'),
      prompt: message,
    });
  },
);
```

Not every run is a conversation. A **standalone workflow** — a one-off job, not a back-and-forth — is a single trace with no turns to group. You still attribute it to the customer it ran for, sourcing the id and any metadata from your own user or request object:

> **Warning:** **A standalone workflow must not carry a `sessionId`.** Omit it entirely — Neatlogs sets `sessionId = traceId`, so the run is its own single-turn session, fully attributed to the end-user. Reusing one `sessionId` across unrelated runs wrongly folds them into a single multi-turn conversation.

```typescript
async function summarize(document, user) {
  // Standalone workflow — attribute to the end-user; do NOT pass sessionId.
  return identify(
    { endUserId: String(user.id), endUserMetadata: { plan: user.plan } },
    async () => {
      const { text } = await generateText({
        model: openai('gpt-4o-mini'),
        prompt: `Summarize:\n${document}`,
      });
      return text;
    },
  );
}
```

[Sessions](https://docs.neatlogs.com/sdk/sessions) and [End-User Identity](https://docs.neatlogs.com/sdk/end-user-identity) walk through the complete picture.

---

## Vertex AI

https://docs.neatlogs.com/integrations/vertex-ai

Trace Gemini on Vertex AI in Python and TypeScript.

A `google-genai` / `@google/genai` client in Vertex mode is traced as `provider="vertex_ai"`. `generate_content`, `generate_content_stream`, chat sessions, `embed_content`, and `count_tokens` are all captured, and the sampling params you pass (`temperature`, `top_p`, `max_output_tokens`) show up as model settings on the span.

#### Prerequisites

```bash tab="Python"
pip install -U "neatlogs[vertex-ai]" google-genai
```

```bash tab="TypeScript"
npm install neatlogs@latest @google/genai
```

#### Usage

[Long code sample left out. It is on the page.]

[Long code sample left out. It is on the page.]

The parentless `LLM` span is a valid trace root, so this renders with no extra wrapper. Non-root operations such as embeddings receive one automatic `WORKFLOW` parent when needed.

> Making several calls in one run? [Group them into one trace](https://docs.neatlogs.com/integrations#grouping-calls-into-one-trace) with a `WORKFLOW` root.

#### Sessions & end-user

Say you're running a multi-turn Gemini chat on Vertex AI and you want every turn to fold into one session tied back to the user who's talking — that's a wrap of `identify()` around the turn. Because `wrap()` already opens the trace root, the wrapped Vertex call just inherits the session and end-user from the block around it:

```python tab="Python"
# Same session_id every turn → one session; end_user_id attributes it to your user.
with neatlogs.identify(session_id=f"conv_{conversation_id}", end_user_id=user_id):
    resp = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=message,
    )
```

```typescript tab="TypeScript"
// Same sessionId every turn → one session; endUserId attributes it to your user.
await identify(
  { sessionId: `conv_${conversationId}`, endUserId: userId },
  async () => {
    await client.models.generateContent({
      model: 'gemini-2.5-flash',
      contents: message,
    });
  },
);
```

Not every run is a conversation. A **standalone workflow** — a one-off job, not a back-and-forth — is a single trace with no turns to group. You still attribute it to the customer it ran for, sourcing the id and any metadata from your own user or request object:

> **Warning:** **A standalone workflow must not carry a `session_id`.** Omit it entirely — Neatlogs sets `session_id = trace_id`, so the run is its own single-turn session, fully attributed to the end-user. Reusing one `session_id` across unrelated runs wrongly folds them into a single multi-turn conversation.

```python tab="Python"
def summarize(document, user):
    # Standalone workflow — attribute to the end-user; do NOT pass session_id.
    with neatlogs.identify(
        end_user_id=str(user.id),
        end_user_metadata={"plan": user.plan},
    ):
        resp = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=f"Summarize:\n{document}",
        )
        return resp.text
```

```typescript tab="TypeScript"
async function summarize(document, user) {
  // Standalone workflow — attribute to the end-user; do NOT pass sessionId.
  return identify(
    { endUserId: String(user.id), endUserMetadata: { plan: user.plan } },
    async () => {
      const resp = await client.models.generateContent({
        model: 'gemini-2.5-flash',
        contents: `Summarize:\n${document}`,
      });
      return resp.text;
    },
  );
}
```

[Sessions](https://docs.neatlogs.com/sdk/sessions) and [End-User Identity](https://docs.neatlogs.com/sdk/end-user-identity) walk through the full model.

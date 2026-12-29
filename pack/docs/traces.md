## Traces, spans, and sessions

https://docs.neatlogs.com/docs/core-concepts/traces-spans-sessions

Learn how neatlogs represents one run, the operations inside it, and related runs over time.

> **Note:** **At a glance (plain English):**
>
> - **Trace:** One complete run of your AI assistant from the user's question to the final answer (for example, one reply in a support chat).
> - **Span:** One individual step inside that run (for example, checking the refund policy, looking up an order, or calling the language model).
> - **Session:** A full conversation that links multiple related traces together over time.

Think of a trace as the evidence folder for one agent run, spans as the stamped receipts for each step inside it, and a session as the thread connecting follow-up questions in the same conversation.

Multiple related turns linked by `session_id`:

```text
Session Refund conversation · Customer 42
├── Trace 1 “Is order 781 refundable?” (640 ms · 4 spans)
│   ├── Span: classify intent (LLM, 140 ms)
│   ├── Span: retrieve refund policy (Retriever, 180 ms)
│   ├── Span: look up order 781 (Tool, 165 ms)
│   └── Span: generate answer (LLM, 250 ms)
└── Trace 2 “When will the refund arrive?” (510 ms · 3 spans)
    ├── Span: load conversation context (Memory, 105 ms)
    ├── Span: look up refund status (Tool, 170 ms)
    └── Span: generate answer (LLM, 185 ms)
```

Where your app sets these boundaries determines what teammates and coding agents can search, evaluate, detect, and turn into [Incidents](https://docs.neatlogs.com/docs/incidents) later.

### Trace: one complete execution

A **trace** represents one request, job, or agent run from its entry point to its outcome. It normally carries a trace ID, root input and output, status, timing, and aggregate fields such as tokens or cost when the instrumentation provides them.

The right trace boundary matches the unit people will ask about:

| Application behavior | Useful trace boundary |
| - | - |
| Chat assistant | One user turn and its response |
| Research agent | One complete research task |
| Document pipeline | One document processed from input to result |
| Background support workflow | One ticket-handling attempt |
| Browser agent | One assigned goal or meaningful task |

Do not split one logical execution into separate traces merely because it crosses a service or process. Propagate trace context so the downstream work remains connected. Start another trace when a new independent execution begins.

### Span: one operation inside the trace

A **span** records one timed operation and its relationship to the rest of the run. Common span kinds include workflow, agent, chain, LLM, tool, MCP tool, retrieval, reranking, embedding, vector store, memory, log, and guardrail work.

A useful span answers:

- what operation ran;
- when it started and ended;
- what input it received;
- what output or error it produced;
- which parent operation called it;
- which model, tool, or attributes describe it.

For the refund trace, the retrieval span can show the query and returned documents. The tool span can show the order ID and API response. The LLM span can show the prompt context and generated text. Together they explain how the final answer was produced.

#### Parent and child relationships

Spans form a tree through parent IDs.

```text
refund_workflow
├── classify_intent
├── gather_context
│   ├── retrieve_policy
│   └── lookup_order
└── generate_response
```

The tree answers which operation caused or contained another. It is different from timing: sibling spans may run sequentially or at the same time.

#### The root span

Every trace is anchored by a **root span**: a parentless span of kind `WORKFLOW`, `CHAIN`, `AGENT`, `MCP_TOOL`, or `LLM`. In the current Python and TypeScript SDKs, a lone wrapped model call uses its `LLM` span as the root; the Go SDK opens a `WORKFLOW` root around it instead. A standalone non-root operation such as `TOOL`, `GUARDRAIL`, or `RETRIEVER` gets one automatic `WORKFLOW` parent, so it also renders without extra code.

Each wrapped call with no surrounding context becomes its own trace. When one run makes several calls, or mixes provider calls with your own functions, give the run its own root, such as a `WORKFLOW`, `AGENT`, or `CHAIN` span around the entry point. The calls then nest under that root, and automatic rooting steps aside. In the refund example above, `refund_workflow` is the root. See [span kinds](https://docs.neatlogs.com/sdk/span-kinds) for which layer emits which kind.

#### Names and kinds serve different jobs

The **kind** describes the broad operation category, such as LLM or TOOL. The **name** describes its role in your application, such as **retrieve_refund_policy** or **lookup_order**.

Stable, specific names become useful filters and landmarks. Names such as **run**, **invoke**, or **call** make unrelated operations difficult to distinguish.

### Session: related traces over time

A **session** groups separate traces that belong to one larger interaction, such as a chat conversation or a multi-turn agent task. Each turn is its own trace. Your application supplies a stable session ID on the root of every turn, and traces that share it form one session. neatlogs does not infer session membership from similar text or the same user.

If a trace arrives without a session ID, neatlogs uses its trace ID as the session ID. The trace becomes a single-turn session of its own: nothing breaks, but it will not group with other turns. See [Sessions](https://docs.neatlogs.com/sdk/sessions) for where each SDK takes the ID.

A session ID answers **which interaction?** An end-user ID answers **which person or account?** One user can have many sessions, and one session can contain many traces. Set the end-user ID in the same place as the session ID, on the root of each turn; see [End-user identity](https://docs.neatlogs.com/sdk/end-user-identity).

When one session starts another, for example a parent agent delegating to a child agent, the TypeScript and Go SDKs can record the parent session ID on the child session's root ([session lineage](https://docs.neatlogs.com/sdk/sessions#session-lineage-and-discovery-fields)). The Python SDK does not expose it yet. neatlogs keeps it as session metadata on that root span. It does not merge the two sessions or nest one inside the other.

On **traces**, use **View by** to switch the list from **Traces** to **Sessions** or **Users**. Opening a trace that belongs to a multi-turn session shows the whole session conversation.

Use sessions when a later trace depends on context from earlier traces. For example, a follow-up question such as “When will it arrive?” is difficult to understand without the earlier refund request.

Do not use one permanent session for every event from a customer. That creates an unbounded history that no longer represents one coherent interaction.

### Identity and relationships

| Identifier | Connects | Typical use |
| - | - | - |
| **Project ID** | Telemetry with one access and configuration boundary | Separate applications or controlled data domains |
| **Trace ID** | All spans in one execution | Open, link, and investigate a run |
| **Span ID** | One operation | Cite exact evidence |
| **Parent span ID** | A child operation to its caller | Reconstruct the execution tree |
| **Session ID** | Related traces | Follow a conversation or multi-run task |
| **End-user ID** | Activity from one person or account | Search customer impact across sessions |
| **Workflow name** | Runs of the same application behavior | Compare quality, cost, and latency |
| **Environment** | Production, staging, or another deployment context | Avoid comparing unlike traffic |

These identifiers are useful only when they remain stable and are propagated consistently.

### Time in a trace

Each span has its own start and end time. The trace duration covers the execution, while summing span durations can overcount work because spans may overlap.

Use the timeline to distinguish:

- one slow operation;
- several operations running in parallel;
- repeated retries;
- idle gaps between spans;
- a long parent whose child work was brief.

Timing explains where time was spent. It does not by itself explain why the operation was slow.

### Native and imported traces

Native traces arrive through neatlogs instrumentation. Imported traces arrive from another observability platform. Both can be searched, reviewed, evaluated, detected, and investigated when they contain the required evidence.

neatlogs normalizes common concepts so imported and native runs can be read consistently. It cannot manufacture information the source did not export.

| Missing source data | Result in neatlogs |
| - | - |
| Parent IDs | A flatter or disconnected tree |
| Tool input or output | An investigation cannot inspect the call fully |
| Stable session ID | Related traces cannot be grouped reliably |
| Model and token attributes | Model, cost, or token analysis may be incomplete |
| Root input or output | The final request or outcome may be difficult to identify |

Source markers help distinguish imported and native evidence. Keep workflow and environment names aligned if you intend to compare both sources.

### Read the same trace in different views

No single view answers every question. All of these live on the trace page, which opens the run as a transcript already at its final state.

| View | Best question |
| - | - |
| Transcript (default) | What did each step receive and return, in order? |
| Trace index | Which operation called which, and where did execution branch? |
| **Show graph** | Which agent delegated to which tool or sub-agent? |
| **Show timeline** | What was slow, concurrent, retried, or idle? |
| Span inspector (**I/O** and **Attributes** tabs) | What exactly did this operation receive, return, and record? |
| **Search this trace** | Where does a span name or phrase appear in this run? |
| Session conversation | What happened across related runs in the same interaction? |
| **Watch replay** | In what order did the steps start and finish? |

For a multi-turn session, the trace page shows the session conversation, and **Replay** offers **Replay this turn** or **Replay full session**. See [Find and read a run](https://docs.neatlogs.com/docs/investigate/find-and-read-a-run#choose-the-right-view) for where each control sits.

![Show timeline, Show graph and the span inspector on a trace](https://docs.neatlogs.com/media/traces-timeline.gif)

*The timeline reveals duration and overlap. Open the span inspector to see the evidence behind a bar.*

#### Session Replay (experimental)

**Session Replay** is a separate page, labeled **experimental**, for agentic session replay. It is not in the sidebar: open `/sessions` in the dashboard. It replays an agent run from its recorded spans as a step-by-step story, with **Story** and **Tree** views and optional graph and timeline panels.

- **Demos** replays bundled sample runs, such as **ReAct loop** and **Hierarchical delegation**.
- **Live** lists traces from the current project and replays the one you pick, one trace at a time.

Session Replay does not capture or replay browser sessions, screens, or user clicks. Everything it shows comes from traces your instrumentation already sent. Because it is experimental, its views and behavior may change. For everyday reading, use the trace page and **Watch replay**.

### Trace-level and span-level judgment

Detections and Evals can operate at different levels. Choose the smallest subject that still contains all required evidence.

| Question | Better level |
| - | - |
| Did the assistant resolve the customer's request? | Trace |
| Did retrieval return a currently valid policy? | Retrieval span |
| Did the agent avoid unnecessary tool loops? | Trace |
| Did this tool call use the required account ID? | Tool span |

If the question depends on several steps, absence, order, or the final outcome, use the trace. If one local operation contains the complete answer, use the span.

### Evidence quality sets the ceiling

A complete-looking trace can still omit the information needed for judgment. Before trusting a conclusion, check:

- whether the root input and final output are present;
- whether important tool and retrieval results were captured;
- whether parent relationships are intact;
- whether timestamps and statuses are reliable;
- whether redaction removed evidence required by the question;
- whether the trace ended cleanly or stopped before finalization.

An investigation should state when missing evidence limits confidence.

### Common modeling problems

| Symptom | Likely cause |
| - | - |
| One request appears as unrelated traces | Context was not propagated across a boundary, or the calls do not share a root span |
| The tree is flat | Parent span IDs are missing |
| Every operation looks the same | Names describe generic functions instead of business operations |
| The final answer is hard to find | The root or final workflow span does not record it |
| A session is empty or fragmented | Session IDs are missing or inconsistent |
| One session contains months of unrelated work | A user ID was used as the session ID |
| Imported traces lack detail | The source export omitted fields or relationships |

### Frequently asked questions

#### Can a trace contain another trace?

No. Work inside one trace is represented by child spans. Related but separate executions belong in a session.

#### Can a span exist without a parent?

The root span has no parent and is normally a `WORKFLOW`, `CHAIN`, `AGENT`, `MCP_TOOL`, or `LLM` span. Current Python and TypeScript SDKs give a standalone tool, guardrail, or retriever span an automatic `WORKFLOW` parent. Additional parentless spans may appear when context propagation or imported relationships are incomplete.

#### Is a workflow the same as a project?

No. A project is a telemetry, access, and configuration boundary. A workflow identifies an application behavior within that project.

#### Can imported traces use detections and Evals?

Yes, when the imported fields contain the evidence required by the rule or question.

#### Does Session Replay record browser sessions?

No. [Session Replay](https://docs.neatlogs.com/docs/core-concepts/traces-spans-sessions#session-replay-experimental) is an experimental agentic replay built from the spans in your project's traces, not a browser or screen recording, so it needs no extra capture. Its **Live** mode replays one trace at a time. To follow every turn of a multi-turn session, open one of its traces and select **Replay**, then **Replay full session**.

### Next step

[Find and read a real run →](https://docs.neatlogs.com/docs/investigate/find-and-read-a-run)

---

## Find and read a run

https://docs.neatlogs.com/docs/investigate/find-and-read-a-run

Find the right production run, reconstruct its execution, and identify the evidence behind its outcome.

A trace is useful only when you can answer a concrete question with it. This guide shows how to go from a customer report or suspicious metric to a defensible account of what the agent actually did.

Use one question to guide the read. For example:

> Why did the refund assistant quote policy v2 when the request date was after that policy expired?

That question tells you which outcome to confirm and which retrieval, tool, and model evidence matters. Reading every field without a question creates activity, not understanding.

> **Note:** **Using traces from a coding agent (MCP & CLI):** Agents connected to the [neatlogs MCP server](https://docs.neatlogs.com/integrations/mcp-tools#trace-tools) can search runs and pull full span evidence directly using `search_traces`, `get_trace_context`, and `get_trace_evaluations`. From a terminal or CI script with `neatlogs-cli` (`0.2.3+`), run `neatlogs traces list`, `neatlogs traces get <trace-id>`, and `neatlogs traces spans list <trace-id>` ([CLI trace commands](https://docs.neatlogs.com/cli/commands/traces)).

### Before you search

Collect any identifiers that narrow the candidate set:

- approximate timestamp and timezone;
- project and workflow;
- session ID or user ID;
- trace ID, tag, or metadata value your application records (for example an environment or release);
- error text, tool name, or distinctive output;
- source platform if traces were imported.

Start with the narrowest trustworthy fact. A trace ID is definitive; a user ID plus a ten-minute window is usually better than a broad behavioral search.

### Find the run

1. **Open Traces and confirm the project.** Select **traces** in the sidebar and check the active organization and project before interpreting an empty result as missing data. Trace lists are project-scoped.
2. **Set the time range.** Use the time range picker to choose a preset (from **15 mins** to **6 months**) or **Custom**. Include the reported timestamp and account for timezone differences, delayed imports, and long-running executions.
3. **Filter stable dimensions.** Add filters from the filter bar: **Trace ID**, **Session ID**, **User ID**, **Workflow**, **Tags**, **Metadata** (any key and value), **Detections**, **Evals**, **Comment**, **Latency**, **Cost**, **Span count**, or **Status**. **Status** is the processing state (**Ready**, **Processing**, **Processing failed**), not whether the agent succeeded. Add one filter at a time so you know which condition removed a candidate.
4. **Search distinctive content.** Type an uncommon phrase from the input, output, error, or tool result into **Search traces…**. Then press **Enter** or select the search icon. Typing alone does not search, and clearing the field shows the full list again. Results are **Sorted by relevance**, and the matching spans appear under each trace. If the list says it is a bounded ranked window, refine the phrase or narrow the filters. If you only know the behavior, switch to [Search across production](https://docs.neatlogs.com/docs/investigate/search-production).
5. **Confirm the candidate.** Match the opening input, final output, timestamp, and known user or session context before treating the trace as the affected run.

Use **View by** to switch the list between **Traces**, **Sessions**, and **Users** when the report names a conversation or a customer rather than one run. Use **Display preferences** to show or hide columns such as **Workflow**, **Latency**, **Cost**, **Tags**, **Session**, **User ID**, and **Trace ID**, to group rows (for example by date), or to change the ordering. The **Detections**, **Evals**, and **Comments** columns show which runs already carry a label or discussion; select a detection chip to open the trace focused on that match.

![The trace list, a Workflow filter, and a run opened as a transcript with its trace index](https://docs.neatlogs.com/media/traces-view.gif)

*Use the trace list to narrow the population, then open one run to reconstruct its execution.*

![Searching traces for a phrase: typing alone keeps the list, Enter runs the search, and clearing the field shows every trace](https://docs.neatlogs.com/media/trace-search.gif)

*Search runs when you press Enter. Results are sorted by relevance, with the matching spans under each trace.*

### Read the run from outcome to cause

Opening a trace shows the whole run as a transcript, already at its final state. First identify the final outcome. Then work backward through the steps that could have produced it.

1. Read the root input and final output.
2. Find the span that produced or assembled the output.
3. Inspect the model input, tool results, and retrieved context available at that point.
4. Continue backward until you find the earliest evidence that explains the divergence.
5. Check sibling branches for contradictory or ignored evidence.

The root is a parentless span of kind `WORKFLOW`, `CHAIN`, `AGENT`, `MCP_TOOL`, or `LLM`. The structure shows an eligible semantic root at the top, with agent, model, tool, retrieval, and other operations beneath it. If a run you expected to see as one trace appears as several, the application may not give those calls a shared root; see [span kinds](https://docs.neatlogs.com/sdk/span-kinds).

This avoids a common mistake: labeling the final LLM call as the root cause when an earlier retrieval, tool, or state-management step supplied the wrong information.

### Choose the right view

All views live on the trace page. The trace index and the graph and timeline toggles sit at the top left of the transcript.

| View | Best for | Look for |
| - | - | - |
| Transcript (default) | Reading the run in order | Inputs, outputs, and each step's place in the run |
| Trace index (the pill showing the workflow name and span count) | Branching agents and nested tool use | Parent-child structure; select a span to jump the transcript to it |
| **Show graph** | Delegation between agents and tools | Which agent called which tool or sub-agent |
| **Show timeline** | Latency, concurrency, and ordering | Long spans, gaps, overlapping calls, late results |
| Span inspector (**Attributes**) | One operation | Exact input and output on the **I/O** tab; model, tokens, errors, and custom attributes on the **Attributes** tab |
| **Watch replay** | Following execution in time order | The order in which steps started and finished |

![Show timeline, Show graph and the span inspector on a trace](https://docs.neatlogs.com/media/traces-timeline.gif)

*The timeline answers when work happened; it does not replace reading the content of the relevant spans.*

Hover a step to reveal its actions, then select **Attributes** to open the span inspector. On the **Attributes** tab, hover a metadata value to filter traces by it in a new tab, which is a quick way to find other runs that share that value. **Search this trace** in the header finds a span name or a phrase in span content within the current run. For a multi-turn session, the trace page opens the session conversation, and **Replay** offers **Replay this turn** or **Replay full session**.

### Read each kind of evidence

#### Model calls

Compare the effective instructions and context with the output. Check model identity, settings, token truncation, structured-output errors, and whether the model received the facts needed to succeed. The input shown is the payload the SDK recorded for the provider call, so it reflects your code's prompt formatting.

#### Tool calls

Check the selected tool, arguments, return value, status, retries, and whether the agent used the result. A successful HTTP response can still contain a business-level failure.

#### Retrieval

Inspect the query, returned chunks, ranking, document version, and whether relevant context survived into the model prompt. Separate “the right document was not retrieved” from “it was retrieved but ignored.”

#### Agent and workflow steps

Look for routing decisions, repeated loops, missing handoffs, state overwritten between steps, and branches that completed after the final answer was already chosen.

### Add the surrounding evidence

Detections tell you which known conditions matched. Eval results tell you how a reviewer judged the run. Comments preserve context and decisions. None of them replaces the underlying span: open the evidence that supports the label or verdict.

On the trace page, detection matches appear on the steps they flagged, and findings that apply to the whole run appear above the transcript. When you open a trace from a detection, use the match bar to move between flagged steps. Eval chips on a step open that step's evaluation responses. Use **Comments** in the header to open the discussion, or hover a step and select **Comment** to anchor a note to it.

### Ask a question about the run

Select **Ask neat AI** in the trace header to open the **neat AI** panel for the trace you are viewing. It opens with a **Trace summary** and **Quick actions** such as **What happened in this trace?** and **Show me any errors**, and it answers follow-up questions by reading the run's spans. You can also highlight text anywhere in the trace and select **Ask neat AI** to attach that passage to your question before you send it. Use **History** in the panel to return to an earlier conversation.

Use it for bounded questions such as:

```text
Which span first introduced the policy version quoted in the final answer?
```

```text
Show the slowest tool calls and whether any were retried.
```

Open the spans it points to before you rely on an answer.

The panel starts from the run you are viewing. For behavioral questions across many runs, use [Search across production](https://docs.neatlogs.com/docs/investigate/search-production). If the question needs a root cause, ask it to investigate the trace; see [Investigate a failure](https://docs.neatlogs.com/docs/investigate/investigate-a-failure).

[Video: traces-ai-assistant.webm](https://docs.neatlogs.com/traces-ai-assistant.webm)

### Know when you are done

You can stop reading when you can state:

- the observed outcome;
- the execution path that produced it;
- the earliest supported divergence from expected behavior;
- the evidence for that claim;
- what is still uncertain.

If you can describe what happened but not why, start an investigation. If you cannot identify the run, search across production.

### Avoid common reading mistakes

| Mistake | Why it misleads |
| - | - |
| Opening the first keyword match | Similar text may belong to another user or workflow |
| Starting at the first span | The final outcome tells you which path is relevant |
| Treating an error status as the cause | The error may be a downstream symptom |
| Reading model output without its prompt context | The model may not have received the required fact |
| Treating a successful tool status as business success | A valid response can still report a declined or empty result |
| Trusting a detection or Eval label without opening evidence | Labels summarize a rule or judgment, not the execution |
| Ignoring missing spans | Absent evidence limits what the trace can prove |

### Record the account of what happened

Before moving to an investigation, write a compact evidence summary:

```text
Outcome: The answer quoted policy v2.
Execution: retrieve_policy returned v2, and generate_answer used it.
Earliest divergence: retrieval received no request date.
Evidence: linked retrieval and model spans.
Unknown: whether the date was unavailable or dropped before the call.
```

This preserves the distinction between the observed execution and the causal question that still needs investigation. To share the raw run with someone outside Neatlogs, open **Trace actions** in the trace header and choose **Copy Markdown**, **Download Markdown**, **Download CSV**, or **Download OTLP JSON**.

### Frequently asked questions

#### Why is a span missing?

The source may not instrument that operation, context may have been lost across a boundary, or a short-lived process may have exited before export. Compare the application path with the captured tree and review [missing traces](https://docs.neatlogs.com/docs/help/missing-traces).

#### Why does a trace show Processing?

Neatlogs has received the trace but has not finished finalizing it, so some derived data may not appear yet. **Processing failed** means finalization did not complete. If that persists, contact [support](https://docs.neatlogs.com/docs/help/support) with the trace ID.

#### Why do imported and native traces look different?

Neatlogs normalizes both, but it cannot reconstruct fields or relationships the source did not provide.

#### Should I judge the whole trace or one span?

Judge the trace when quality depends on the end-to-end result. Judge a span when the standard applies to one operation and its local evidence.

### Next step

[Investigate the failure →](https://docs.neatlogs.com/docs/investigate/investigate-a-failure)

---

## Search across production

https://docs.neatlogs.com/docs/investigate/search-production

Find an unknown run, measure the scope of a behavior, and build a confirmed evidence set.

Search across production when the question is larger than one known trace.

You may have a customer report without a trace ID, a detection spike with no obvious cause, or one failure that might affect many workflows. The goal is not a plausible summary. It is a confirmed set of runs that answers a scoped question.

Plain-language production search happens in **investigate** in the sidebar: a Neatlogs AI chat that searches and reads the traces in your active project, runs read-only analytics queries over them, and links its answers back to the traces and spans it used. Anyone with access to the project can use it.

### Decide whether you need filtering or investigation

| Need | Start with |
| - | - |
| Find one run from a timestamp, user, workflow, or phrase | Trace filters and **Search traces…** on [Traces](https://docs.neatlogs.com/docs/investigate/find-and-read-a-run) |
| Find every run matching known structured fields | Trace filters or a detection |
| Ask a behavioral question across many runs | **investigate** |
| Compare failures with successful controls | **investigate**, followed by an [investigation](https://docs.neatlogs.com/docs/investigate/investigate-a-failure) |
| Continuously watch a defined condition | [Detection](https://docs.neatlogs.com/docs/monitoring/create-a-detection) |

Use deterministic filters before a plain-language question when you already know the exact field.

### Turn the report into a search question

Suppose support reports: “Some customers saw payment failed even though the payment completed.”

A useful search question defines three parts:

| Part | Example |
| - | - |
| **Population** | Checkout assistant, production |
| **Period** | Last 24 hours |
| **Behavior** | Payment tool succeeded, but final answer said payment failed |

```text title="Scoped production question"
Find checkout-assistant runs in production from the last 24 hours
where the payment tool succeeded but the final answer said payment failed.
```

Avoid “find checkout problems.” It leaves the system to invent both the population and the definition of a problem.

### Search in four passes

#### 1. Establish the scope

Open **investigate** and confirm the active project. A chat searches one project; it cannot reach other projects.

Below the input, set the scope chips before you ask:

- the workflow chip (**All workflows** until you choose one or more workflows);
- the date chip, which defaults to the last 14 days. Choose **14 days**, **30 days**, **3 months**, **Any time**, or a custom range.

The chips apply to every question you send in the chat. Name other stable dimensions in the question itself, such as environment, end user, session, model, tool, detection, or release tag. Use **Attach files** from the **+** menu to add a support export or screenshot when it defines the population.

Start near the reported incident. Expand only when you need a baseline, recurrence history, or more comparison cases.

#### 2. Ask for the behavior

Describe the relationship that matters, not only a keyword. “Tool succeeded but final answer reported failure” is more precise than searching for the word “payment.”

[Video: aisearch-query.webm](https://docs.neatlogs.com/aisearch-query.webm)

*A strong query defines the population and the behavior that separates a match from a normal run.*

#### 3. Open the returned evidence

Answers link to the traces and spans they rely on, and each link opens in a new tab. When an answer returns a table, it opens in a side panel with a **Trace ID** column and **Export CSV**.

Review a small set before refining the query:

- one clear match;
- one near miss;
- one successful run from the same workflow;
- one result from a different slice if the search spans models or releases.

Confirm that each result matched for the intended reason. Shared words, generic error text, or reused metadata can produce misleading candidates.

#### 4. Refine one dimension at a time

Follow-up questions retain the thread context. Use them to narrow or compare without changing several assumptions at once.

```text
Compare those failures with successful runs from the same workflow,
model, and release.
```

```text
Which span is the earliest consistent difference between the two groups?
```

```text
Do the failures affect one customer cohort or all checkout traffic?
```

[Video: aisearch-followup.webm](https://docs.neatlogs.com/aisearch-followup.webm)

*Follow-up questions keep the established scope, but every important conclusion should still link to inspectable evidence.*

If the chat grows too long for the model to continue, start a new chat and restate the scope and the confirmed traces.

### Separate findings from explanations

A search can establish:

- where the behavior occurred;
- how often it appeared in the searched population;
- which slices are affected;
- which runs are useful comparisons;
- where executions appear to diverge.

It does not automatically prove a root cause. “All failures used model X” is not causal if all successful runs also used model X.

Treat an uncited summary as a hypothesis. A material claim should lead to traces or spans that support it. Counts from a chat come from the samples and queries it ran, so ask how many runs it examined before you treat a rate as the whole population.

### Keep the thread and turn the finding into work

Chats are saved automatically in your chat history (the **chats** tab in the sidebar, or **New chat** to start over). They are private to you in that project and cannot be shared, so copy the question, the scope, and the trace links when you hand the finding to someone else.

When the confirmed finding represents actionable work, record:

- the original question and scope;
- representative matches and controls;
- observed and expected behavior;
- affected workflows, releases, or cohorts;
- impact and known uncertainty.

Then choose the next step:

- **Find the cause.** Ask the chat to investigate a specific confirmed trace. When the investigation reports a finding, **Track as issue** adds it to **Incidents**. See [Investigate a failure](https://docs.neatlogs.com/docs/investigate/investigate-a-failure).
- **Watch for recurrence.** Ask the chat to draft a detection from the rule you confirmed. Review its preview, which shows sample matches from your data; nothing is created until you select **Approve and create**, which activates the detection.
- **Add to existing work.** If an incident already covers the behavior, add the evidence as a comment on it.

Neatlogs creates incidents from production evidence and investigation results; there is no form for creating one by hand. Start an investigation before prescribing a fix when the cause is not yet supported.

### Author a detection or alert from AI Search

AI Search can turn a well-scoped conversation into a monitoring draft. Ask it to create a detection for a repeatable behavior or an alert for a response threshold. The draft opens in an artifact canvas beside the conversation so you can review configuration without losing the search context.

For a detection draft:

1. review the proposed scope, type, and condition;
2. preview or retest it against representative traces;
3. correct false matches and missed cases;
4. save the draft, then approve or activate it when the evidence is sound.

For an alert draft, confirm the underlying detection or metric, threshold, window, severity, destinations, and cooldown. Saved alert versions remain available so you can recover the last known configuration if a later edit or activation fails.

> **Warning:** AI Search creates a draft from the evidence and wording in the thread. Review and test it before activation; a plausible rule can still have the wrong scope or produce noisy matches.

### Know when the search is complete

You should be able to state:

1. exactly which population was searched;
2. what counted as a match;
3. which traces confirm the finding;
4. how broad the behavior appears to be;
5. what remains unknown.

If you cannot name representative traces, refine the search. If you have enough evidence to explain the problem but need a cause, continue with an investigation.

### Frequently asked questions

#### Is plain-language search the same as a detection?

No. Search answers a current question. A detection continuously evaluates a defined condition. **investigate** can draft a detection for you, but it is created only after you approve the preview.

#### What can investigate read?

Traces, spans, and sessions in the active project, detections, Eval results, and read-only analytics queries over project data. It can also use apps you connected yourself under **Settings → Account → Tools & MCP**, with your own account's permissions. Those actions are read-only unless you explicitly ask for a change in a connected GitHub repository. Custom MCP servers are not used by **investigate**. See [Tools and MCPs](https://docs.neatlogs.com/docs/workspace/tools-and-mcps).

#### Which model answers?

**Neatlogs Fast** by default. Use the model picker to choose **Neatlogs Pro**, or a model from a provider key added under **Settings → Project → AI Providers**. See [Model providers](https://docs.neatlogs.com/docs/workspace/model-providers).

#### Why did search miss an imported run?

Check the target project, the date chip, source mapping, and whether the imported fields contain the searched content.

#### Can I search across projects?

No. Each chat is scoped to the active project. Switch projects and ask again when evidence is intentionally isolated.

#### Should I search all history immediately?

Usually not. Start with the incident window, confirm the behavior, then widen the date chip to measure recurrence or find controls.

### Next step

[Investigate the confirmed finding →](https://docs.neatlogs.com/docs/investigate/investigate-a-failure)

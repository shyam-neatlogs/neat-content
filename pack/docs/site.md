## Your agent is already running. That’s not the same as working

> neatlogs finds what’s failing, works out why, and hands you a fix.

- Canonical URL: https://neatlogs.com/

- Setup prompt for coding agents: https://neatlogs.com/prompt.md
- [Start free](https://app.neatlogs.com)
- [Book a demo](https://neatlogs.com/demo.md)

Trusted by teams at: VWO + AB Tasty, Runway, CFO.ai, Gobblecube, Vorflux, Passionfroot, CxConnect, Ziva.sh, Cipherstash, Swirls.

### Import your traces from anywhere

Connect your current platform, or instrument directly.

### Add the context your traces are missing

Connect customer feedback and business context to agent runs.

### Catch failures other tools miss

neatlogs monitors every run, surfaces failures, and groups related cases into a single incident.

### Ship a fix that stays fixed

neatlogs watches production to make sure it holds.

Example report **ISS-284: Checkout requests time out after retry policy removal** (Support agent · 05 Sep, 92% confidence):

- **Failure:** checkout_agent.run ended without completing order NL-10482. create_checkout returned a 504 after 11.8s. _(2 of 247 spans)_
- **Root cause:** create_checkout fails with a gateway timeout after the retry policy was removed. The failing runs all resolve to retry_policy: undefined. _(Run 284 · span 12)_
- **Evidence:** The same sequence appears across 47 recent runs. Six relevant spans line up with the release change and three linked customer signals. _(47 runs · 6 spans · 3 signals)_
- **Recommended fix:** Restore a bounded retry policy on create_checkout and fail fast with a typed GatewayTimeout when the upstream remains unavailable. _(Patch brief attached)_

A coding agent then applies the fix brief:

1. Found the retry policy removed in v2.8 (create_checkout · span 12)
2. Added two bounded retries (250ms backoff)
3. Return GatewayTimeout after the final retry (Typed failure · +28 −4)
4. Confirmed the duplicate charge guard (Order remains idempotent)
5. Checkout safety tests passed (12 passed · no duplicate charge)

### Evals so simple even non-devs can run them

Describe what good looks like, and let AI evaluate at scale.

[Book free evals working session](https://neatlogs.com/evals-session)

### Everything your agents need to keep working

#### Ask @neatlogs anything

Do it in plain English, from Slack or the app. Get an answer you can verify.

#### Investigate from the terminal

Find the root cause through the CLI or MCP. Hand your coding agent the exact fix.

#### Catch failures automatically

Detect critical events. Route them to the right people with impact, severity, and context.

#### Build dashboards by asking

Describe what you want to track in plain language. Get a view tailored to your needs.

### Works everywhere your team does

#### Frameworks

- [LangChain](https://docs.neatlogs.com/integrations/langchain)
- [CrewAI](https://docs.neatlogs.com/integrations/crewai)
- [LlamaIndex](https://docs.neatlogs.com/sdk/supported-libraries#agent-frameworks)
- [Vercel AI SDK](https://docs.neatlogs.com/integrations/vercel-ai)
- [Pydantic AI](https://docs.neatlogs.com/integrations/pydantic-ai)
- [Agno](https://docs.neatlogs.com/integrations/agno)
- [DSPy](https://docs.neatlogs.com/integrations/dspy)
- [Mastra](https://docs.neatlogs.com/integrations/mastra)

#### Coding agents

- [Claude Code](https://docs.neatlogs.com/integrations/claude-code)
- [Cursor](https://docs.neatlogs.com/integrations/mcp#connect)
- [Codex](https://docs.neatlogs.com/integrations/codex)
- [Copilot](https://docs.neatlogs.com/integrations/mcp#connect)

#### Business tools

- [Slack](https://docs.neatlogs.com/docs/features/integrations#app-connections)
- [Linear](https://docs.neatlogs.com/docs/features/integrations#app-connections)
- [GitHub](https://docs.neatlogs.com/docs/features/integrations#app-connections)
- [Jira](https://docs.neatlogs.com/docs/features/integrations#app-connections)
- [Notion](https://docs.neatlogs.com/docs/features/integrations#app-connections)
- [Discord](https://docs.neatlogs.com/docs/features/integrations#webhooks)
- [Webhooks](https://docs.neatlogs.com/docs/features/integrations#webhooks)
- [Asana](https://docs.neatlogs.com/docs/features/integrations#app-connections)

#### SDKs

- [Python](https://docs.neatlogs.com/sdk/python)
- [TypeScript](https://docs.neatlogs.com/sdk/typescript)
- [OpenTelemetry](https://docs.neatlogs.com/sdk/opentelemetry)
- [REST API](https://docs.neatlogs.com/sdk/http-injection)

Plus an open SDK, to instrument anything that makes an LLM call.

### Start free. Scale when your agents do

Bring your own model key at no extra cost. Enjoy unlimited users on every paid plan.

#### Free

For trying neatlogs on a real project.

- **Monthly:** $0 Forever
- **Annual:** $0 Forever

What’s included:

- $5 AI credits
- 3 investigations a month
- Traces, sessions & replay
- AI chat
- 5 detectors
- Unlimited detections and evals
- 2 users · 1 project
- 50k spans a month · hard cap
- 14-day retention

[Start free](https://app.neatlogs.com)

#### Starter (Popular)

For teams shipping agents to production.

- **Monthly:** $99 /month
- **Annual:** $84 /month (Billed annually)

Everything in Free, plus:

- $50 AI credits
- Autonomously surface incidents every 24 hours
- Cloud agents open a PR from any issue
- Unlimited users · 5 projects
- PII redaction, roles & webhooks
- 250k spans a month · then $10 per 100k
- 30-day retention

[14-day free trial](https://app.neatlogs.com)

#### Pro

For teams running several agents at scale.

- **Monthly:** $499 /month
- **Annual:** $424 /month (Billed annually)

Everything in Starter, plus:

- $250 AI credits
- Autonomously surface incidents every 6 hours
- Unlimited projects
- Audit log & SSO
- 90-day retention
- 1M spans a month · then $8 per 100k
- Priority support in a shared Slack channel

[Get started](https://app.neatlogs.com)

#### Enterprise

For security, compliance, and scale.

- **Monthly:** Custom Annual pricing
- **Annual:** Custom Annual pricing

Everything in Pro, plus:

- Custom span volume · negotiated rate
- Custom retention
- SAML/SCIM & data residency
- SOC 2 / ISO, DPA & security review
- VPC or self-hosted ingest
- Dedicated support with an SLA

[Talk to us](https://neatlogs.com/demo)

\* A span is one ingested step of an agent run (an LLM call, a tool call, or a retriever step). A typical trace is 5–20 spans.

### FAQs

#### Can’t I just hand the traces to Claude?

For one small run, yes.

At production scale, traces are large, repetitive, and mostly scaffolding. More context costs more and can actually make the answer worse.

neatlogs compares the right runs, isolates the critical spans, and sends Claude or Cursor only the failure, likely cause, and evidence.

#### Do I need to replace my current platform?

No. Import your history from Langfuse, LangSmith, Braintrust, Raindrop, or Phoenix while your existing setup keeps running.

Many teams run both on the same production data before deciding.

#### How is this different from another observability dashboard?

A dashboard shows you where to look. neatlogs does the looking.

It finds the failure, adds the missing business context, isolates the likely cause, prepares the fix brief, and checks whether the change worked.

#### Does neatlogs change my code automatically?

No, never.

neatlogs assembles the failure, cause, and evidence into a focused brief for Claude Code, Cursor, or whichever coding agent you use. You review the change like any other pull request.

Nothing ships without your approval.

#### Is neatlogs only for engineers?

Not at all, and that’s deliberate.

Engineers can investigate from the app or terminal. Support leads and domain experts can answer specific questions from Slack or email. Everyone works from the same production evidence without everyone learning to read traces.

#### Can neatlogs catch failures when the run technically succeeded?

Yes, and that’s actually the point.

Many costly failures throw no exception. Every tool responds, every span is green, and the outcome is still wrong.

In neatlogs, detections, evals, customer feedback, and business context surface what ordinary error monitoring misses.

#### What happens after a fix ships?

neatlogs turns the failure into a regression case and watches the affected behavior across new production runs.

If the failure returns (or quality starts slipping), the incident reopens with fresh evidence.

#### How hard is it to get started?

You can instrument directly or import traces from your current observability platform.

The Free plan includes 50k spans per month. You can test neatlogs on production without a credit card or a surprise bill.

Still unsure? We’ll look at your stack with you. [Book a demo](https://neatlogs.com/demo.md)

### Your agent is already running. Find out if it’s working

Connect your production traces in minutes. No credit card required.

- Setup prompt for coding agents: https://neatlogs.com/prompt.md
- [Start free](https://app.neatlogs.com)

### Product

- [Traces & Detections](https://neatlogs.com/product/traces.md)
- [Investigations](https://neatlogs.com/product/investigations.md)
- [Evals](https://neatlogs.com/product/evals.md)
- [Collaboration](https://neatlogs.com/product/collaboration.md)

---

## Traces you don’t have to read

> Inspect runs and catch failures as they happen.

- Canonical URL: https://neatlogs.com/product/traces

_Clean traces, detections & alerts_

neatlogs removes the noise, and labels what matters.

Works with the traces you already have. Import yours in seconds: Langfuse, LangSmith, Braintrust, Phoenix, Raindrop, OpenTelemetry.

- [Start free](https://app.neatlogs.com)
- [Read the docs](https://docs.neatlogs.com)

### Make traces useful

Raw traces are hard for people to read, and expensive for models to reason over. neatlogs turns them into structured evidence first.

#### Deduplicate

Collapse redundant instrumentation and repeated calls into one legible execution.

#### Clean

Extract prompts, responses, tool inputs, and outputs from wrappers and metadata.

#### Label

Mark broken tools, bad arguments, drift, degraded output, and anything else you define.

#### Simplify

Surface the spans that affected the outcome, so every investigation starts with the strongest evidence.

### Search in plain English

Find every refund run where customer history was available but not used.

Ask in plain English, and neatlogs returns the answer with the policy evidence attached.

- Example question: “Find refund runs that missed the repeat-delivery exception”
- Example answer: 3 runs match. support_agent.run ignored two prior delivery failures before deciding the refund.

### Traces tell you what happened. Detections show where to look

Detections are read-only labels attached to the exact span where a condition or behavior appeared.

#### Start with suggested detections

neatlogs finds recurring patterns in imported traces and suggests detections you can accept, edit, or ignore.

#### Define what matters to you

Create exact-match, regex, threshold, or classifier-based detections for business-specific judgment.

#### Alert the right people

Send Slack or email alerts based on severity, frequency, evaluation window, and cooldown, with the evidence attached.

#### Monitor detections

Track frequency, trends, affected workflows, and overlap with failed evals and known incidents.

### Bring the traces you already have

_Start with production history_

Import production history from your current platform, or instrument directly. Supported platforms: Langfuse, LangSmith, Braintrust, Phoenix, Raindrop, OpenTelemetry.

- [Import my traces](https://app.neatlogs.com)
- [Instrument directly](https://docs.neatlogs.com)

### One system. Four different questions

- **Trace:** What happened in this run?
- **Detection:** Where did a known condition appear?
- **Eval:** Did the behavior meet an explicit standard?
- **Investigation:** Why did it happen, and what should change?

### FAQs

#### What’s the difference between a trace and a span?

A trace is the complete record of one agent task. A span is one operation inside that trace, such as a model call, retrieval, tool invocation, agent handoff, or deterministic function.

#### Do detections affect my application?

No. Detections are read-only labels applied to recorded spans. They help people and downstream analysis find relevant behavior without changing how the application runs.

#### Can neatlogs catch failures that do not produce errors?

Yes. Classifiers and application-specific detections can flag behavior such as irrelevant retrieval, user frustration, missing actions, policy violations, and plausible but incorrect outcomes—even when the workflow completed without an exception.

#### Do I need to replace my existing tracing platform?

No. You can instrument applications with neatlogs or import traces from supported platforms. This lets you adopt neatlogs for monitoring and investigations without replacing your existing stack first.

#### What’s the difference between a detection and an alert?

A detection labels an event inside a trace.

An alert rule determines when one event, or a pattern across events, deserves a notification.

#### Can I create detections for my own application?

Yes. You can define detections around the workflows, spans, attributes, patterns, thresholds, and behaviors that matter to your product.

#### How do detections relate to evals?

Detections surface events and behaviors continuously. Evals apply an explicit rubric to determine whether an agent’s behavior met a quality standard. A failed eval may become a signal worth monitoring; a detection may identify the cases that should be evaluated.

#### What happens after a detection fires?

You can inspect the triggering span, filter for related runs, monitor its frequency, create an alert, or open the incident in Investigations to determine the cause and prepare a fix.

### More from neatlogs

- [Investigations](https://neatlogs.com/product/investigations.md): Turn failures into evidence and a focused fix.
- [Evals](https://neatlogs.com/product/evals.md): Define good output. Check every run against it.
- [Collaboration](https://neatlogs.com/product/collaboration.md): Keep your team working from the same evidence.

---

## neatlogs investigates. You decide what ships

> Turn failures into evidence and a focused fix.

- Canonical URL: https://neatlogs.com/product/investigations

_Investigations, root cause & fixes_

neatlogs gathers the evidence, finds the root cause, and writes the fix brief. You review it before anything changes

- [Start free](https://app.neatlogs.com)
- [Read the docs](https://docs.neatlogs.com)

Findings go where your team already works: Slack, Linear, Jira, GitHub, Claude Code, Cursor, MCP.

### Every incident starts with the evidence attached

#### A detection fired

A rule, threshold, regex, or classifier flagged the exact span where the behavior appeared.

The detector attached the issue to the step where the repeat-delivery history was dropped.

#### An eval failed

A human or AI evaluator judged the output against your standard. And it fell short.

The failed criterion and the evaluator reasoning arrive with the issue.

#### Someone reported it

A customer or teammate reported a bad outcome in Slack, Discord, email, or Intercom.

The conversation is resolved to the production run behind the report.

#### neatlogs found it

neatlogs spotted a broken execution or suspicious behavior without waiting for a predefined rule or report.

The incorrect decision path is already isolated when the issue is created.

### Then neatlogs works the case

neatlogs investigates everything already known about the incident.

#### Read the runs and feedback

Bring together affected traces, detections, evals, comments, and feedback from all your tools.

#### Compare what failed with what worked

Match failed runs with similar successful ones, and isolate where their paths diverged.

#### Apply your business context

Use your policies, evals, and previous decisions to determine what correct meant in this case.

#### Challenge the conclusion

Check the suspected cause against conflicting evidence. Test candidate changes before recommending a fix.

### One report, four answers

Example report **ISS-284: Checkout requests time out after retry policy removal** (Support agent · 05 Sep, 92% confidence):

- **Failure:** checkout_agent.run ended without completing order NL-10482. create_checkout returned a 504 after 11.8s. _(2 of 247 spans)_
- **Root cause:** create_checkout fails with a gateway timeout after the retry policy was removed. The failing runs all resolve to retry_policy: undefined. _(Run 284 · span 12)_
- **Evidence:** The same sequence appears across 47 recent runs. Six relevant spans line up with the release change and three linked customer signals. _(47 runs · 6 spans · 3 signals)_
- **Recommended fix:** Restore a bounded retry policy on create_checkout and fail fast with a typed GatewayTimeout when the upstream remains unavailable. _(Patch brief attached)_

### Review it. Ship it. neatlogs sees if it held

Bring the refund investigation to your team, hand the customer-history fix to your coding agent, and watch the same decision path after it ships.

#### Discuss the investigation

Comment on it, question the reasoning, and bring in the people with missing context.

#### Create the ticket

Send the incident to Linear or Jira with its severity, evidence, fix, and acceptance criteria.

#### Hand it to your coding agent

Send the fix to Claude Code, Cursor, or another MCP-compatible agent.

#### Reopen the case

Run the investigation again when a teammate adds context, or new evidence changes the conclusion.

#### Verify it in production

neatlogs watches the behavior after the fix ships and resurfaces the issue if it returns.

### Investigate a failure you already have

_Start with production history_

Import your production history, choose a failed run, and see what neatlogs finds.

- [Import my traces](https://app.neatlogs.com)
- [Instrument directly](https://docs.neatlogs.com)

### One system. Four different questions

- **Trace:** What happened in this run?
- **Detection:** Where did a known condition appear?
- **Eval:** Did the behavior meet an explicit standard?
- **Investigation:** Why did it happen, and what should change?

### FAQs

#### What’s an incident?

An incident is a flagged problem in an agent’s behavior. It carries a severity, a source, and the runs it belongs to. An incident can come from a fired detection, a failed eval, a person reporting something, or neatlogs raising one on its own.

#### How long does an investigation take?

It runs in the background and tells you when it’s done. It’s actually an agent working through every related trace, comparing runs and testing variants. So you don’t have to sit and monitor it.

#### Does neatlogs deploy the fix?

Never. Nothing merges and nothing deploys.

neatlogs writes the recommended change, the reasoning behind it, and how to verify it. You can send it to a coding agent or push it to your tracker; the final approval is yours.

#### What does the investigation agent actually read?

Labeled evidence first: detections, span metadata, eval results, comments, customer feedback, and related runs, including ones that succeeded. It opens raw prompt and response content only when nothing else resolves the issue. Sending a whole trace to a model burns tokens and weakens its reasoning.

#### How does neatlogs know what’s correct for my business?

From the business context you connect, from the tools your team uses.

Customer conversations, internal decisions, policies and eval standards all feed the investigation, so the recommended fix reflects how your company actually operates rather than a general idea of good behavior.

#### What happens when the investigation isn’t confident?

neatlogs stops and asks. Rather than producing a conclusion it can’t support, the agent routes the specific uncertain question to a person and states what it’s unsure about.

#### How do I know the fix worked?

Every report includes verification steps, and neatlogs keeps monitoring the behavior the fix was meant to correct. If it comes back, you hear about it.

#### What’s the difference between a detection and an investigation?

A detection labels an event inside a trace and tells you where to look. An investigation determines why it happened and what to change.

Detections flag; investigations diagnose.

#### Do I need evals set up before I can use investigations?

No. An investigation can start from a detection, a report from a teammate, or a failure neatlogs finds on its own. Evals are one source of issues among several, and one of the ways a fix is confirmed.

#### Can I re-run an investigation on the same issue?

Yes. When new context arrives, you can re-run the analysis against everything now known.

#### Can I ask questions about a specific run?

Yes, in plain English, from Slack or the web app. Chat is scoped to one run or session at a time. It answers what happened inside a specific agent run rather than running cross-project analytics.

### More from neatlogs

- [Traces & Detections](https://neatlogs.com/product/traces.md): Inspect runs and catch failures as they happen.
- [Evals](https://neatlogs.com/product/evals.md): Define good output. Check every run against it.
- [Collaboration](https://neatlogs.com/product/collaboration.md): Keep your team working from the same evidence.

---

## Turn your team’s judgment into evals that scale

> Define good output. Check every run against it.

- Canonical URL: https://neatlogs.com/product/evals

Your team defines what good looks like. AI applies that standard across production. Human review keeps it aligned.

Not sure what to measure? We’ll build your first eval with you, free.

- [Start free](https://app.neatlogs.com)
- [Read the docs](https://docs.neatlogs.com)
- [Book free evals working session](mailto:sales@neatlogs.com)

### Every eval starts with a decision only your team can make

Turn the refund judgment your team already makes into a clear standard that people and AI can apply to every production run.

#### Ask a question worth answering

Skip vague questions. Ask something specific, like: would we send this to an actual customer?

#### Let your experts set the standard

Domain experts answer based on how your business works. That becomes the reference.

#### Let AI apply the standard at scale

Use an LLM to judge in one pass, or an agent to investigate the context before deciding.

#### Keep AI judgment anchored to people

Send the same question to humans and AI. Track their agreement and recalibrate.

### Build an eval in minutes

Write the refund standard, choose who should answer it, and test the evaluator against real customer-history traces before it reviews anything automatically.

#### Write the questions

Write your own in the form builder, or describe what matters and let neatlogs draft them.

#### Choose who answers

Route each question to a person, an AI evaluator, or both. Keep human judgment in the loop.

#### Choose what they review

Evaluate complete runs or specific spans across all traces or a controlled sample.

#### Test before you trust

Run the AI evaluator on an actual trace. See how it performs before it reviews production.

#### Investigate failures

A failed eval becomes an incident with the run attached. From there, neatlogs investigates it.

[See how investigations work](https://neatlogs.com/product/investigations)

### Reviewers never have to read a trace

Send each refund-policy question into the tools your team already uses, with the customer message and evidence needed to answer it.

### Read the results four ways

#### By subject: One refund run, every judgment

See how one run or span performed across every question.

#### By question: Find which refund standard fails often

Find standards that fail repeatedly across many runs.

#### By evaluator: Keep human and AI judgment aligned

Compare reviewers and track whether AI judgment still agrees with your team.

#### Aggregate: Watch the refund evaluation as a whole

Follow completion, verdicts, scores, agreement, and trends across the evaluation.

### Your first eval is the hardest one

_Start with one hard question_

Bring us your agent and a failure you don’t know how to score. We’ll help define the standard, and decide what humans should review and what AI can evaluate.

[Book free evals working session](https://neatlogs.com/evals-session)

Backed by Hamel Husain, Claire Hughes Johnson, Siqi Chen, Info Edge.

### One system. Four different questions

- **Trace:** What happened in this run?
- **Detection:** Where did a known condition appear?
- **Eval:** Did the behavior meet an explicit standard?
- **Investigation:** Why did it happen, and what should change?

### FAQs

#### What is an eval?

An eval is a set of questions asked about an agent’s output, answered against a standard your business defines. Detections identify events; evals decide whether the behavior was acceptable.

#### Do I need to write code to run an eval?

No. There’s no DSL and no scoring harness. Evals are built in a form builder and answered in Slack or the web app.

#### What’s the difference between a human evaluator and an AI evaluator?

Human evaluators establish the standard. They know what correct means at your company.

AI evaluators apply that standard at production volume, judging in one pass or investigating the trace and its business context first.

#### Can one question go to both a person and an AI evaluator?

Yes, and it’s the first one to build. It’s how you find out whether your evaluator is calibrated before you rely on it running unsupervised.

#### Do reviewers need to open neatlogs?

They can answer from Slack, with the questions and evidence attached.

#### What’s the playground for?

Trying an AI evaluator before it judges real work. Point it at a real trace from your project or type an input and output yourself, and read the verdict. Playground runs never count as a review and never enter your results.

#### Should I evaluate whole runs or single spans?

Trace level asks whether the task was done right.

Span level asks whether one retrieval, tool choice or message was correct.

Span level is slower and far more diagnostic; use it once you know roughly where the problem is.

#### What happens when an eval fails?

It becomes an incident, with the run attached and can open an investigation—the same way a fired detection does. Once a fix ships, the same eval is what tells you whether it held.

#### How do I know my AI evaluator is right?

Route a question to both a person and the evaluator and compare. An AI evaluator inherits your standard, blind spots included. If the people who set the reference were wrong about something, it will be wrong about it consistently and at scale. We recommend re-checking periodically.

#### What can evals not do?

They tell you an output was wrong, not why. The why is an investigation. And human review is real work. We’ve made it as small as we can, but an eval nobody answers produces nothing.

### More from neatlogs

- [Traces & Detections](https://neatlogs.com/product/traces.md): Inspect runs and catch failures as they happen.
- [Investigations](https://neatlogs.com/product/investigations.md): Turn failures into evidence and a focused fix.
- [Collaboration](https://neatlogs.com/product/collaboration.md): Keep your team working from the same evidence.

---

## Get everyone on the same page

> Keep production evidence, business judgment, team decisions, and engineering action together.

- Canonical URL: https://neatlogs.com/product/collaboration

Evidence, failures, feedback, decisions, and fixes all stay connected. Everyone works from the same context, in the tool they’re already using.

- [Book a demo](mailto:sales@neatlogs.com)
- [Start free](https://app.neatlogs.com)

Works where your team already does: Slack, Discord, Intercom, Gmail, Linear, Jira.

### Turn feedback into production context

Customers and teammates describe problems in their own words. neatlogs connects the message to the relevant run and the exact step it describes.

#### Start with the feedback

Sarah says the customer’s repeat-delivery history was ignored. No trace ID or span name is required.

#### Find the execution behind it

neatlogs connects the message to support_agent.run and the customer_history step behind the refusal.

#### Keep the meaning intact

The original message stays attached, so poor judgment does not get flattened into a technically successful run.

### Comment on the exact evidence

Tag your experts.  
Keep their answers next to the questions.

#### On a span

Point to the prompt, retrieval, tool argument, or line of output that needs attention.

#### On a detection

Decide whether the signal is useful, noisy, or scoped incorrectly.

#### On an investigation

Challenge the root cause, add missing context, or review the recommended fix.

#### On an eval

Discuss the verdict, the standard, or why two reviewers disagreed.

### Use neatlogs without opening neatlogs

Review the failed refund eval, answer whether the repeat-delivery exception applies, and reply from Slack with the customer history attached.

Reply in Slack. The same thread updates in neatlogs.

### From feedback to a verified fix

Follow the original report from the first signal through investigation, handoff, and verification without losing the people or production evidence behind it.

#### Someone notices

A customer, support lead, PM, or engineer says something went wrong, in the tool they’re already working in.

#### neatlogs finds the run

It connects the message to the runs it’s about, and raises it as an issue with severity and source attached.

#### The investigation uses their context

The reported outcome, business rules, and team decisions become part of the diagnosis.

#### The fix moves forward

The report goes to the owner as a ticket, or to your coding agent with the evidence intact.

#### The loop closes

The person who raised the problem can see what changed. neatlogs watches your agent to check whether the fix held.

[See how investigations work](https://neatlogs.com/product/investigations)

### People and AI work the same case

- neatlogs assembles the evidence.
- Experts add business context, and set standards.
- neatlogs catches failures, and creates fixes.
- You approve each fix, and ship it to your coding agent.
- neatlogs monitors production to see if the fix held.

### Get your whole team looking at the same run

_Start with production history_

Import traces from your current platform. Then connect the places where customers and teammates already report problems.

- [Import my traces](https://app.neatlogs.com)
- [Instrument directly](https://docs.neatlogs.com)

### FAQs

#### Do reviewers need to understand traces?

Not at all. Someone answering a question in Slack sees the output being judged and the evidence behind it. Because the people who know what correct means at your company are usually not the people who can read a trace.

#### What does neatlogs read from my Slack?

Only the channels you connect. You can see what was read and disconnect a source at any time. Nothing is pulled from channels you haven’t chosen.

#### How does a message get matched to a run?

neatlogs looks for the customer, the behavior, the timing and the identifiers in the message and ties it to the runs it’s about. Where a message has nothing identifying in it, you can attach it to a run yourself.

#### What’s the difference between a comment and an incident?

A comment is a discussion attached to a span, a detection, a report or an eval. An incident is a flagged problem that carries a severity, a source, and the runs it belongs to, and can trigger an investigation.

#### Can a customer’s message become an incident?

Yes. Conversations from Intercom, email and connected Slack channels are treated as business context. If one describes a problem, it can be raised as an issue with the customer’s own words carried through to the investigation.

#### Where do comments live?

On the specific object they’re about. The argument about whether a detection is too noisy sits on the detection. The argument about whether a fix is right sits on the investigation report. Nothing lives in a second tool, so nothing has to be kept in sync with one.

#### Is this a chat tool?

No. Threads live on refund evidence. There are no direct messages, channels, or presence. Slack stays Slack.

#### Which tools can I connect?

Slack, Discord, email and Intercom for business context.

Linear and Jira for tickets.

Claude Code, Cursor and MCP-compatible agents for fixes.

#### Does everyone need a seat?

Reviewing the refund eval, answering the alert, or replying to the case can happen in Slack.

### More from neatlogs

- [Traces & Detections](https://neatlogs.com/product/traces.md): Inspect runs and catch failures as they happen.
- [Investigations](https://neatlogs.com/product/investigations.md): Turn failures into evidence and a focused fix.
- [Evals](https://neatlogs.com/product/evals.md): Define good output. Check every run against it.

---

## Something strange is happening in agent development

> A letter from Ajay on why building agents is easy, but making them reliable is still painfully manual.

- Canonical URL: https://neatlogs.com/manifesto

- Launch film: https://neatlogs.com/launch/launch.mp4
- Launch post: https://x.com/bettersayAJ/status/2109639214723932495

Building an agent has become remarkably easy. You can get a first version working in days. But getting it into production, and keeping it reliable once it’s there, can still take months.

I learned why while building a CX agent for Wingify few years ago.

When it failed, engineering would show that it had followed its instructions precisely. And yet CX would say the outcome was wrong. Working out what went wrong involved navigating multiple Slack threads, screenshots, spreadsheets, emails, and recurring meetings. Sprint after sprint came and went, and our agent stayed in staging.

> Every month, our CEO would say: “Your agent should be live by now.”
>
> Every month, we agreed. We still didn’t know what to do next.

### More visibility hasn’t solved reliability

The industry has tried to throw more traces, tests, evals, alerts, dashboards, and automated judges at the problem. Engineers can now see almost everything an agent did.

**But seeing isn’t fixing.**

- Traces are the source of truth, but the evidence is buried in noisy, repetitive spans while customer feedback and business context live somewhere else.
- If you hand the entire raw trace to a coding agent, the context explodes. And you pay more for worse reasoning.
- Evals don’t close the loop either. A single LLM judge is too shallow for complex work and too expensive to run over every production run.
- Meanwhile, the people who know which outcome is right for the business are outside the workflow entirely.

Engineering still has to find failures, recover the context, investigate the root cause, decide what to change, test the fix, and verify that it held.

### Reliability is still a manual process

It should be a continuous loop: from failure, to evidence, to business context, to fix, and back to production.

That’s why we built neatlogs.

It connects what happened in production with what should have happened, then does the work of turning failures into fixes (and keeping them fixed).

In neatlogs, people do just two things: give feedback and approve fixes. neatlogs does the rest.

> Anyone can build an agent now. Making one reliable should be just as quick and easy. We’re building neatlogs to make that possible.

If you want to see what that looks like, [come talk to us](https://neatlogs.com/demo).

— Ajay Yadav

---

## Agent development glossary

> The core vocabulary of AI agent observability — traces, spans, evals, metrics, guardrails, and human-in-the-loop review. Clear, self-contained definitions for the terms engineers and AI teams hit when building, debugging, and shipping agents in production.

- Canonical URL: https://neatlogs.com/glossary

Agent development is still new. The language people use to describe it is changing almost as quickly as the technology itself. Different tools use the same words to mean different things; and different teams solve the same problems with different mental models.

This glossary is our attempt to make that language a little clearer. It brings together the terms engineers and AI teams encounter when building, debugging, evaluating, and shipping agents in production. Where there is broad agreement, we explain the common definition. Where the field is still evolving, we explain the different ways people use the term.

- [Docs](https://docs.neatlogs.com)
- [Try neatlogs](https://app.neatlogs.com)

### Start here

Most people don’t actually learn these concepts in alphabetical order. You usually encounter them as you build. First you’re trying to understand what happened during an agent run. Then you’re trying to evaluate whether the agent is actually good enough. Eventually you’re trying to monitor it in production, and make it more reliable over time. We’ve organized this guide to follow that journey.

- **If you’re building agents**, start with [agent run](https://neatlogs.com/glossary#agent-run), [trace](https://neatlogs.com/glossary#trace), [span](https://neatlogs.com/glossary#span), then [offline evaluation](https://neatlogs.com/glossary#offline-evaluation).
- **If you’re evaluating tools**, start with [online evaluation](https://neatlogs.com/glossary#online-evaluation), [guardrails](https://neatlogs.com/glossary#guardrails), [drift detection](https://neatlogs.com/glossary#drift-detection), then [human-in-the-loop evaluation](https://neatlogs.com/glossary#human-in-the-loop-evaluation).

### Fundamentals

The concepts you'll encounter almost immediately when building or debugging an agent.

#### AI agent

An AI agent is a system that uses a large language model (LLM) to pursue a goal, instead of generating a single response.

Along the way, it can reason, call tools, retrieve information, remember context, and make decisions across multiple steps.

#### Agent run

Also called: `session`

An agent run is one complete execution of an agent, from the moment it receives an input until it produces its final output.

If a customer asks for a refund, everything the agent does to handle that request — from retrieving account details to calling APIs and generating a response — belongs to the same run.

#### Trace

A trace is the complete, ordered record of an agent run.

It captures every step the agent took, in the specific order it happened, so you can understand both the final answer and how the agent arrived there. That usually includes LLM calls, tool calls, retrievals, memory operations, and other system events — all nested to show what triggered what.

#### Span

Also called: `observation`

A span is a single operation within a trace — one LLM call, one tool execution, or one retrieval.

Together, spans form the sequence of events that makes up a trace, with each span recording its inputs, outputs, timing, and other metadata.

### Instrumentation & tracing

How an agent's work becomes something you can inspect and understand.

#### Instrumentation

Instrumentation is the code that records what an agent is doing while it runs.

Instead of only producing a final response, the agent also emits information about each step it takes: LLM calls, tool calls, retrievals, and other events. That information becomes the traces and spans you use to debug and understand the system.

Instrumentation is usually added through an SDK or an OpenTelemetry integration.

#### OpenTelemetry GenAI conventions

The OpenTelemetry GenAI conventions are an emerging standard for describing LLM and agent activity as telemetry.

The goal is portability. If different tools record traces in the same way, teams can move observability data between platforms without changing how their applications are instrumented. The specification is still evolving, and some conventions continue to change as the ecosystem matures.

#### Tool call

A tool call is the moment an agent asks another system to do work — searching the web, querying a database, sending an email, calling an API, or running custom code.

In a trace, each tool call is typically recorded as its own span, along with the inputs, outputs, execution time, and result status (whether it succeeded or not).

#### Nested spans

Nested spans preserve the parent-child relationships between operations in an agent run, so you can see what happened as well as what caused each step to happen.

Agent runs are rarely a flat sequence of events. An LLM may call a tool, which starts another workflow, which calls another model. Without that structure, complex traces quickly become difficult to follow.

#### Metadata

Also called: `attributes`

Metadata is the additional context attached to a trace or span that describes the circumstances around it — for example the model version, prompt version, user, environment, latency, cost, or experiment.

Metadata makes it possible to filter, compare, group, and investigate runs without reading every trace individually.

### Evaluation

How teams measure whether an agent is actually getting better.

#### Offline evaluation

Offline evaluation is running an agent against a fixed, curated set of test cases before it reaches production.

Because every version is evaluated against the same dataset, teams can compare changes over time and catch regressions before they affect actual users.

#### Online evaluation

Online evaluation is scoring agent runs on live production traffic, as they happen, instead of waiting for users to report problems.

This makes it easier to detect regressions, unexpected behavior, or changes in performance in real time.

**TL;DR:** Offline evaluation tells you how an agent performs on known examples; online evaluation tells you how it behaves in the real world.

#### LLM-as-a-judge

LLM-as-a-judge is using one LLM to evaluate the output of another.

This is useful when quality depends on judgment rather than exact correctness — when it's too subjective for a fixed rule. For example, whether an answer is helpful, follows a policy, or explains something clearly.

Because the evaluation itself is model-based, teams often combine LLM judges with deterministic checks and human review.

#### Trajectory evaluation

Trajectory evaluation looks beyond the final output and evaluates the entire sequence of decisions an agent made along the way.

That can include the reasoning process, the tools it chose, the order it used them, and how efficiently it reached its goal.

An agent can produce the right answer for the wrong reasons. Trajectory evaluation helps uncover those cases.

#### Tool-calling evaluation

Tool-calling evaluation checks whether an agent interacted with external tools correctly.

Depending on the workflow, that might mean checking whether it selected the right tool, supplied the correct arguments, called tools in the right order, or avoided unnecessary calls.

For many production agents, the quality of tool use matters just as much as the quality of the final response.

#### Golden dataset

A golden dataset is a collection of representative test cases with expected outcomes, used as a fixed benchmark for evaluating new versions of an agent.

It makes it easier to measure improvements, detect regressions, and compare different prompts, models, or workflows under consistent conditions.

#### Scorer

A scorer is a function or judge that evaluates one aspect of an agent run.

- Some scorers are deterministic, checking conditions with exact rules.
- Others use LLMs to assess qualities that require judgment, such as helpfulness or policy compliance.
- Most evaluation systems combine multiple scorers, with each one measuring a different dimension of quality.

### Metrics & quality signals

The signals teams watch to understand whether an agent is becoming more reliable over time.

#### Task completion

Task completion is a measure of whether the agent actually achieved the user's goal, rather than producing a plausible-sounding output.

An answer can be well written and still fail to complete the task the user asked for, which is why, for many production agents, task completion is the metric that matters most.

#### Plan adherence

Plan adherence measures how closely an agent followed its own plan as it completed a task.

Some agents create a plan before taking action. Large deviations can sometimes indicate that the agent became confused, encountered unexpected information, or made unnecessary decisions along the way.

#### Faithfulness

Faithfulness is a measure of whether an agent's output is supported by the information it retrieved or was given.

A faithful answer stays grounded in its available evidence instead of introducing unsupported claims or details.

Faithfulness is especially important in retrieval-augmented generation (RAG) systems, where the goal is to answer using retrieved documents rather than the model's own knowledge.

#### Hallucination

A hallucination is information an agent presents as true even though it is not supported by its inputs, retrieved context, or tool outputs.

Hallucinations are often written confidently, which makes them difficult to detect without checking the underlying evidence.

Not every incorrect answer is a hallucination, though. The defining characteristic is that the agent invents information instead of relying on available facts.

#### Latency

Latency is the time an agent takes to complete a full run.

It can be measured across the entire workflow or broken down into individual spans, making it easier to identify whether delays come from model inference, retrieval, external APIs, or other parts of the system.

#### Cost

Cost is the token usage and API spend of an agent run.

Teams typically track both, for the full run as well as for individual spans. Breaking cost down this way makes it easier to identify workflows, prompts, or tools that are disproportionately expensive.

#### Drift

Drift is the gradual change in an agent's behavior or output quality over time.

The workflow may not have changed, but the agent's outputs become different because something around it has — a new model version, updated retrieval data, changes in user behavior, or shifting production inputs. Because drift happens gradually, it often goes unnoticed until quality has already declined.

### Production monitoring & guardrails

How teams keep agents reliable after they reach production.

#### Production tracing

Production tracing is recording traces from live user traffic.

Development and test environments can uncover many issues, but they rarely capture the variety of situations that appear in production. Tracing live runs helps teams understand how agents behave under real workloads and investigate failures after they happen.

#### Guardrails

Guardrails are automated checks that help prevent an agent from producing unsafe, off-policy, or low-quality outputs.

Some guardrails run before the model generates a response. Others evaluate the output before it reaches the user. Depending on the application, they may enforce safety policies, validate structured outputs, detect sensitive information, or block responses that fail quality standards.

Guardrails reduce risk, but they do not replace evaluation or human oversight.

#### Regression detection

Regression detection is identifying a drop in quality across different agent versions.

Teams often compare a new version against a previous one by running the same evaluation suite before deployment. If the agent performs worse on important tasks, the change can be investigated before it reaches production.

The goal is to prevent improvements in one area from introducing problems somewhere else.

#### Drift detection

Drift detection is monitoring a deployed agent for changes in behavior or quality relative to an established baseline.

Unlike regression detection, which compares versions before release, drift detection monitors production systems over time. It helps teams spot when changes in models, data, or user behavior cause an agent to drift away from its expected performance.

#### Alerting

Alerting is notifying a team when a monitored signal crosses a set threshold.

Alerts can be triggered by rising latency or error rates, or by quality signals such as failing evaluations, increasing hallucination rates, or declining task completion.

The goal is to surface meaningful problems early, before they become widespread.

### Human-in-the-loop

Where human judgment remains an intentional part of building reliable agents.

#### Human-in-the-loop evaluation

Human-in-the-loop evaluation brings people into the evaluation process alongside automated checks.

Some aspects of quality can be measured with rules or language-model judges. Others require human judgment — whether a response is genuinely helpful, follows company policy, or handles an unusual situation appropriately is often something only a person can decide. Human review is especially important for high-stakes, ambiguous, or customer-facing workflows.

#### Human review queue

A human review queue is a collection of agent runs routed to people for inspection.

Teams typically prioritize runs that failed an evaluation, triggered a guardrail, or crossed a predefined risk threshold, so reviewers spend their time on the cases that matter most.

#### Annotation

Annotation is the process of adding human labels to agent runs.

Those labels might identify whether a response was correct or incorrect, rate its quality, explain what went wrong, or suggest a better outcome. Over time, annotations become valuable training data for evaluation datasets, LLM judges, and future improvements.

#### Escalation policy

An escalation policy is the set of rules that define when an agent should hand a task to a person instead of continuing on its own.

The decision might depend on confidence, risk, failed evaluations, policy requirements, or the type of request. A well-designed escalation policy ensures people spend their time where human judgment adds the most value.

#### Feedback loop

Also called: `eval flywheel`

A feedback loop is the cycle of turning production failures into future improvements.

When an agent makes a mistake, that run becomes a new evaluation case. Future versions of the agent are then tested against it, making it less likely that the same failure will happen again. Over time, the evaluation suite grows from actual user behavior rather than hypothetical examples, helping reliability improve with every iteration.

If you want to see these concepts in practice — an actual agent run, traced and evaluated — [here’s how neatlogs does it](https://neatlogs.com/).

---

## Start an Eval report and come back later

> Eval reports can take a while to generate. You can now start one, leave the page, and come back when it’s ready.

- Canonical URL: https://neatlogs.com/changelog/updates/eval-reports

_September 29, 2026_

Your report runs in the background, and its status stays visible if you refresh or navigate away. You’ll see when your report is still generating, and you can retry if it fails. Your previous report also stays available while the new one is being generated.

### Small changes, big impact

- **Browse traces by session or user:** Switch the Traces list to Sessions or Users to see related runs together.
- **Find settings more easily:** Controls are grouped by account, organization, and project.
- **Download Eval reports as PDFs:** Save a report to review or share outside neatlogs.
- **Do more with the Public API:** Manage more of your workspace through the Public API, including supported write operations. Roles, permissions, and plan limits still apply.

[See the Public API endpoints](https://docs.neatlogs.com/api-reference/endpoints)

---

## Write detections in code

> Regex and thresholds are great for common patterns. But sometimes the thing you care about is more specific.

- Canonical URL: https://neatlogs.com/changelog/updates/code-detections

_September 7, 2026_

### How it works

You can now write custom function detections in neatlogs. Pick a target, write a function, and return a boolean. Your code runs against a snapshot of every span or trace in scope, and anything that returns true gets flagged.

Use it for checks that need your own logic, like marking traces where cost, latency, metadata, and span content combine in a way simple rules can’t express. You can also train a classifier on your own labeled spans and run it across your traces as a detection, giving you another way to catch patterns that are easier to recognize than hard-code.

### Release notes: v1.17.0 · Custom function detections (September 2026)

Write detection logic in code and run it across every span or trace in scope.

- **Enhancement:** Cost analytics by metadata: Group trace cost by any metadata key, so you can see spend by customer, feature, model, or any other tag you send.
- **Enhancement:** Broader PII redaction: Server-side redaction now covers every supported span kind.
- **Fixed:** More reliable trends and evals: Detection trends and evals now handle large repeated query arrays more gracefully.

---

## Review traces with AI evaluators

> Every trace can now be reviewed automatically, not just the ones your team has time to open.

- Canonical URL: https://neatlogs.com/changelog/updates/ai-evaluators

_July 27, 2026_

### How it works

Build custom AI evaluators with your own rubric and verdict schema. Use an LLM judge for a fast one-pass review, or an agent judge when the evaluation needs to inspect span data, call tools, or check external context first.

Agent judges can use connected integrations, custom MCP servers, or allowlisted HTTP fetches during review.

Test an evaluator against a real trace in the playground, then assign it per question alongside your human reviewers.

Evals now live at /evals, with old /feedback links redirecting automatically. Trace and span eval results are also exposed to agents querying over MCP, so evaluation outcomes can feed back into debugging and investigation workflows.

[Read the AI Evaluators docs](https://docs.neatlogs.com/docs/features/evals/ai-evaluators)

---

## Replay an agent run step by step

> Session Replay turns a run into a player you can step through, watching the agent's structure unfold, where time went, and what each step decided, in order.

- Canonical URL: https://neatlogs.com/changelog/updates/session-replay

_July 1, 2026_

A span tree shows the shape of a run, but not how it played out. Replay lets you move through it in sequence, where it branched, where it stalled, what each step decided, which is usually faster than reading a static tree when you're trying to understand behavior.

A persistent shell wraps every replay: transport controls, a structure graph, a timeline that exposes concurrency and idle gaps, and an inspector for the selected step. Switch the center between a narrative Story walkthrough and a proportional Tree-plus-gantt view. It runs on your live traces or bundled demo architectures, and reads the same span data as Traces, so anything your instrumentation captures shows up with no extra setup.

[Read the Session Replay docs](https://docs.neatlogs.com/docs/features/session-replay)

### Release notes: v1.15.0 · Session Replay (July 2026)

Play an agent run back step by step: structure, timeline, and decisions, as a guided replay.

- **Feature:** Session Replay player on the Sessions page: step or play through a run
- **Feature:** Structure graph, timeline, and inspector views, plus a narrative Story walkthrough
- **Feature:** Runs on live traces or bundled demo architectures (parallel fan-out, ReAct, delegation, multi-turn)

---

## See cost, latency, and errors across every run

> Analytics rolls all your traces into one dashboard, so you watch cost, latency, error rates, and detection trends across your whole system instead of one run at a time.

- Canonical URL: https://neatlogs.com/changelog/updates/analytics

_June 16, 2026_

A single trace tells you what happened in one run: it won't tell you that p95 latency crept up this week or which model is quietly driving your bill. Analytics gives you that aggregate view and groups recurring failures together, so a regression shows up as a trend instead of a surprise.

The dashboard is built from widgets you can show, hide, and reorder, a KPI strip, cost breakdown by model or workflow, tool latency, error clusters, and detection trends. One filter bar scopes everything by time range, workflow, model, tool, or detection, and every number drills straight back into the traces behind it, since it's all computed from the same span data.

[Read the Analytics docs](https://docs.neatlogs.com/docs/features/analytics)

### Release notes: v1.9.0 · Analytics (June 2026)

Aggregate dashboards for cost, latency, errors, tools, and detection trends across all your traces.

- **Feature:** Analytics dashboard: KPI strip, cost breakdown, tool latency, error clusters, and detection trends
- **Feature:** Configurable widgets you can show, hide, and reorder
- **Feature:** One filter bar scopes the whole dashboard by time, workflow, model, tool, or detection
- **Feature:** Drill from any aggregate straight into the individual traces behind it

---

## Triage in Your Editor

> Stop alt-tabbing between Neatlogs and your code. Push a triage result to Cursor or Claude Code and keep debugging without losing context.

- Canonical URL: https://neatlogs.com/changelog/updates/triage-in-your-editor

_May 29, 2026_

### Continue investigations in your editor

Go from root cause to code fix without rebuilding context.

Finding the root cause is only half the job. The actual fix happens in your editor. Instead of switching tools and reconstructing the investigation, you can continue from where it left off.

Send any triage result directly to Cursor or Claude Code. The handoff includes the root cause, supporting evidence, affected traces, and recommended fixes, so your AI coding assistant has the context it needs from the start.

[How to use Triage in Your Editor](https://docs.neatlogs.com/docs/incidents/hand-off-a-fix)

### Release notes: v1.4.0 · Triage in Your Editor (May 2026)

Stop context switching. When you find a bug in Neatlogs, push your investigation directly into Cursor or Claude Code. See the trace context, root cause, and suggested fix without leaving your editor. Neatlogs is no longer just a dashboard, it's part of your coding loop.

- **Feature:** Click 'Send to IDE' and your triage result opens in Cursor or Claude Code with full trace context
- **Feature:** Real-time streaming: watch investigation summaries, root causes, and code suggestions arrive as you debug
- **Feature:** IDE-native preview cards show span details, error stacks, and suggested fixes at a glance
- **Feature:** One-click deep dive: jump from your editor back into Neatlogs to explore related traces
- **Feature:** Optimized streaming pipeline eliminates jank and reduces latency for multi-turn debugging sessions

---

## Import Your Traces from LangSmith and Braintrust

> Your traces are yours. If you're on LangSmith or Braintrust and curious about Neatlogs, migrate your trace history in minutes. No data loss. No manual work.

- Canonical URL: https://neatlogs.com/changelog/updates/import-your-traces

_May 28, 2026_

### Bring your trace history with you

Evaluating a new observability platform shouldn't mean starting from an empty dashboard.

Neatlogs can now import traces from LangSmith and Braintrust, so you can explore your existing workloads from day one.

Imported data includes traces, spans, metadata, attributes, cost information, and source attribution for every trace. We also filter out low-signal infrastructure spans, making it easier to focus on your agents rather than the underlying framework.

Whether you're evaluating Neatlogs or planning a migration, your existing history comes with you.

[Migration Guide](https://docs.neatlogs.com/quickstart/migrate)

### Release notes: v1.3.0 · Unified Trace Import (May 2026)

Bring your existing traces into Neatlogs without friction. We've built native importers for LangSmith, Braintrust, and Raindrop that preserve full trace fidelity, automatically calculate costs, and intelligently surface only the traces that matter. Your data stays accurate. Your workflow stays simple.

- **Feature:** Import traces from LangSmith and Braintrust with full provenance and cost attribution, no data loss, no manual mapping
- **Feature:** Raindrop integration to bridge bookmarks and saved articles into your trace library
- **Enhancement:** Smart filtering removes noise (pure HTTP calls) and promotes root agent workflows to the surface
- **Enhancement:** Import history with one-click rollback if you need to undo a migration
- **Enhancement:** Tenant-aware tagging ensures imported data lands in the right project automatically

---

## Ask your trace data anything

> AI Search is now on neatlogs. Describe what you're looking for in plain English and we'll find the matching traces, no filter-building required.

- Canonical URL: https://neatlogs.com/changelog/updates/ai-search

_May 1, 2026_

### Search your traces in plain English

Ask questions about your traces without writing filters or queries.

AI Search understands natural language, whether you're looking for a specific failure or investigating patterns across multiple traces. Use Fast mode for quick lookups or Pro mode for deeper investigations across spans and traces.

You can ask questions like:

• Show me traces where the agent failed to call a tool  
• Find runs from last week where token count exceeded 10,000  
• Which model generated the most errors today?

AI Search also remembers context within a session, so you can ask follow-up questions naturally without repeating yourself.

[Read the AI Search docs](https://docs.neatlogs.com/docs/investigate/search-production)

---

## Keep sensitive data out of your traces

> PII Redaction is now available on neatlogs. Two layers: mask before export from your process, redact before storage on the backend.

- Canonical URL: https://neatlogs.com/changelog/updates/pii-redaction

_April 12, 2026_

### Keep sensitive data out of your traces

Protect sensitive information without sacrificing observability.

You can now redact PII before it leaves your application or before it's written to storage in Neatlogs. Built-in detection covers common entities like names, email addresses, phone numbers, and financial information, and you can choose which span types are affected.

Client-side redaction gives you complete control over what gets sent to Neatlogs, while server-side redaction uses Presidio to automatically identify and remove sensitive data before it's stored.

```python
neatlogs.init(
    api_key=...,
    workflow_name="support-agent",
    pii_enabled=True,
    pii_span_types=["LLM", "TOOL", "RETRIEVER"],
)
```

[Read the PII Redaction docs](https://docs.neatlogs.com/sdk/pii-redaction)

### Release notes: v1.2.0 · PII Redaction (May 2026)

Two-layer PII protection: client-side masking before export and server-side Presidio redaction before storage. Configure entity types, operators, and affected span types from Settings.

- **Feature:** Server-side Presidio redaction: detects and redacts names, emails, phone numbers, and addresses before storage
- **Feature:** Client-side masking via mask parameter in neatlogs.init() or per-span on @span and trace()
- **Feature:** pii_enabled and pii_span_types parameters in neatlogs.init() for programmatic control
- **Feature:** Team-level configuration in Settings > PII Redaction: entity types, operator (replace / mask / redact), span types

---

## Version your prompts like code

> Prompt management is now on neatlogs. Every edit creates a new version. Promote to production with a label change, no redeploy needed.

- Canonical URL: https://neatlogs.com/changelog/updates/prompts

_March 5, 2026_

### Manage prompts without redeploying

Update prompts independently of your application code.

Store prompts in Neatlogs and fetch them at runtime instead of hardcoding them. Test changes in the Playground before promoting them to production, keep a complete version history, and roll back instantly if needed.

If you're already using Langfuse, you can import your existing prompts from Experiments → Prompts → Import.

```python
prompt = neatlogs.get_prompt("system-prompt", label="production")
compiled = prompt.compile(user_name="Alex")
```

[Read the Experiments docs](https://docs.neatlogs.com/docs/experiments)

### Release notes: v0.9.0 · Experiments: Prompts & Playground (February 2026)

Version-controlled prompt storage with production and staging labels. Test prompt changes in the Playground sandbox before shipping to production.

- **Feature:** Prompt versioning: every edit creates a new version with full history and one-click rollback
- **Feature:** Labels (production, staging) for fetching the right version at runtime via neatlogs.get_prompt()
- **Feature:** Playground sandbox: test prompt changes against live model calls before deployment
- **Feature:** neatlogs.get_prompt(), update_prompt(), save_as_version(), list_prompts() SDK methods
- **Feature:** Import prompts from Langfuse via Experiments > Prompts > Import

---

## Instrument multi-turn conversations

> Sessions are now on neatlogs. Group every turn of a chatbot or multi-turn workflow under a single session, one parameter change.

- Canonical URL: https://neatlogs.com/changelog/updates/sessions

_January 20, 2026_

### Group related traces into sessions automatically

Keep every trace from a conversation together without managing session IDs yourself.

Enable auto_session and Neatlogs automatically groups all traces produced by your process into the same session. If you already manage conversation state externally, you can provide your own session ID instead.

```python
neatlogs.init(
    api_key=...,
    workflow_name="support-chatbot",
    auto_session=True,
)
```

[Read the Sessions docs](https://docs.neatlogs.com/sdk/sessions)

### Release notes: v0.8.0 · Sessions for multi-turn apps (January 2026)

Group traces from the same conversation under a single session. One parameter change instruments chatbots, voice assistants, and any multi-turn workflow.

- **Feature:** auto_session=True in neatlogs.init(): generates a session ID at startup and attaches it to every trace automatically
- **Feature:** session_id parameter for supplying your own identifier when you manage conversation state externally
- **Feature:** Session timeline view in the dashboard grouping all turns from the same conversation

---

## Collaborate on traces with your team

> Comments are now on neatlogs. Pin context directly to any span, highlight what you're referencing, and tag the right person, without leaving the trace.

- Canonical URL: https://neatlogs.com/changelog/updates/comments

_December 10, 2025_

### Discuss traces where the work happens

Keep feedback attached to the trace instead of scattered across chat messages and issue trackers.

Comment directly on any output, failed tool call, suspicious span, or attribute. Every comment stays attached to the exact part of the trace you're discussing, making it easy to review findings and collaborate without losing context.

Use @mentions to bring teammates into the conversation and reactions to keep discussions organized.

[Read the Comments docs](https://docs.neatlogs.com/docs/collaboration/comments-and-mentions)

### Release notes: v0.7.0 · Leave comments directly on traces (December 2025)

Debugging context now stays attached to the exact span, output, or tool call your team is reviewing.

- **Feature:** Pin a comment to any span, highlight the specific content you’re referring to, and tag teammates with @mentions when you need another set of eyes
- **Feature:** Comments are team-wide, persist across sessions, and support reactions for quick acknowledgement
- **Enhancement:** Discuss agent behavior right where it happened instead of moving screenshots into Slack or losing context in side threads

---

## See exactly what your AI agent did

> Traces are the core of neatlogs. Every agent run is captured as a full span tree, LLM calls, tool invocations, retrievals, with inputs, outputs, timing, and cost.

- Canonical URL: https://neatlogs.com/changelog/updates/traces

_November 18, 2025_

### Understand every agent run from end to end

See the complete execution path behind every request.

Neatlogs captures each agent run as a trace, showing the full span hierarchy, execution order, and where time was spent. Inspect prompts, completions, token usage, costs, timing, and other metadata for every span.

Whether you're debugging failures or investigating performance, traces give you the context you need to understand what happened.

```python
neatlogs.init(
    api_key=os.environ["NEATLOGS_API_KEY"],
    workflow_name="customer-support",
    instrumentations=["langchain", "chromadb"],
)

@neatlogs.span(kind="WORKFLOW")
def handle_request(user_input: str) -> str:
    ...
```

[Read the Traces docs](https://docs.neatlogs.com/docs/core-concepts/traces-spans-sessions)

---

## Catch issues before your users do

> Detections are now on neatlogs. Rules that run against your traces automatically and flag the spans that match, no manual scanning.

- Canonical URL: https://neatlogs.com/changelog/updates/detections

_November 5, 2025_

### Automatically flag runs that need attention

Surface important runs without manually inspecting every trace.

Create detections using regex patterns, numeric conditions, built-in PII detection, or semantic classifiers. Matching runs are automatically labeled in the traces list, and you can filter by detection type to quickly review related issues.

[Read the Detections docs](https://docs.neatlogs.com/docs/monitoring/create-a-detection)

### Release notes: v0.6.0 · Flag important spans automatically (November 2025)

neatlogs can now run rules across your traces and mark the spans that match, so you can spot issues without opening every run one by one.

- **Feature:** Create regex detections for exact patterns, condition detections for numeric thresholds like total_tokens > 8000 or latency_ms > 5000, and classifier detections for semantic checks that look at meaning instead of exact text.
- **Feature:** Detection badges now appear on the traces list, so you can scan runs at a glance and filter the entire list by detection type in one click.

---

## Zero-config observability for every framework

> You can now instrument OpenAI, Anthropic, LangChain, CrewAI, and a dozen vector databases on neatlogs with a single init call, no decorators, no wrappers.

- Canonical URL: https://neatlogs.com/changelog/updates/auto-instrumentation

_October 22, 2025_

### Instrument your AI stack with a single configuration option

Capture LLM calls, tool invocations, retrievals, and more without adding manual wrappers.

Pass the libraries you use to instrumentations and Neatlogs automatically instruments supported frameworks and SDKs. Just make sure neatlogs.init() runs before importing any instrumented library.

```python
neatlogs.init(
    api_key=os.environ["NEATLOGS_API_KEY"],
    workflow_name="rag-pipeline",
    instrumentations=["openai", "langchain", "chromadb"],
)
```

[See all supported libraries](https://docs.neatlogs.com/sdk/supported-libraries)

### Release notes: v1.0.0 · Expanded library support (March 2026)

Added Anthropic, Azure AI Inference, Amazon Bedrock, Google GenAI, and LiteLLM to auto-instrumentation. CrewAI and LangGraph support with first-class prompt template binding.

- **Feature:** Anthropic, azure_ai_inference, bedrock, google_genai, and litellm added as instrumentation keys
- **Feature:** CrewAI support via neatlogs.bind_templates() and neatlogs.register_crewai_task()
- **Feature:** langgraph instrumentation key for graph-level span capture
- **Feature:** MCP_TOOL span kind for tools invoked via Model Context Protocol
- **Feature:** instructor and guardrails added as supported instrumentation libraries
- **Enhancement:** Span deduplication handles overlapping spans when two instrumentation layers cover the same call

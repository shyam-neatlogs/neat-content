## Detections, incidents, and alerts

https://docs.neatlogs.com/docs/core-concepts/detections-incidents-alerts

Understand how detections label repeated production behavior, incidents organize the response, and alerts notify the right people.

A production problem often appears more than once. Neatlogs separates recognizing the pattern, deciding whether it needs work, and notifying the right people.

| Object | What it does | Example |
| - | - | - |
| **Detection** | Defines a condition Neatlogs can look for repeatedly | The same tool is called at least five times in one run |
| **Detection match** | Records that the condition occurred on a specific span or trace | Trace `abc123` called `lookup_order` seven times |
| **Alert** | Defines when matches or operational measurements should notify someone | Notify Slack when the condition appears in three traces within 15 minutes |
| **Incident** | Tracks one production problem through investigation and resolution | Repeated order lookups are increasing latency and cost |

The distinction matters. A match is evidence, an alert is a response policy, and an incident is the problem the team follows up on. A match does not automatically become an alert or an incident.

### Follow one example through the system

Suppose a support agent occasionally gets stuck calling `lookup_order` again and again.

1. You create a trace-level detection for five or more calls to the same tool in one completed trace.
2. The detection evaluates incoming traces. A run with seven calls becomes a detection match.
3. The match stays attached to that trace, where you can inspect the calls and compare it with normal runs.
4. Once you know the usual match rate, you create an alert for a burst of three matching traces within 15 minutes.
5. The alert fires when that threshold is crossed. It tells the team that the known pattern is happening often enough to need attention.
6. Because the pattern keeps recurring, Neatlogs's automatic incident analysis can group the matching runs into an incident on **incidents**.
7. A teammate reviews the evidence, starts an investigation, and moves the incident from **Open** to **Investigating** to **Resolved** as the work progresses.

Nothing in this flow changes the running agent. Detections observe completed evidence. Alerts notify. Incidents organize the response.

```text
Completed trace
    ↓
Active detection evaluates it
    ↓
Match is attached to the trace or span
    ↓
Search and trend the matches
    ↓
Alert policy may notify the team
    ↓
Incident analysis may group the evidence into an incident
```

### A detection is a rule, not a finding

A **detection** is the reusable definition. It states what evidence to inspect, where to inspect it, and what counts as a match.

A **detection match** is one result of applying that definition. It points back to the span or trace that satisfied the rule. Matches can be filtered, counted, reviewed, and used as evidence in later work.

This separation lets one definition answer questions over time:

- Where has this happened before?
- Is it becoming more common?
- Which workflows, environments, models, or tools are affected?
- Did it stop after a change?

A well-named detection describes the observed condition, not an assumed cause. `Repeated order lookup calls` is useful. `Broken agent logic` claims a cause that the match itself has not proved.

### Choose the level that contains the evidence

Neatlogs evaluates detections at span level, trace level, or session level.

#### Span-level detections

Use span level when one operation contains everything needed to decide. You can scope the rule to **All spans**, selected span types (**Run on types**), or specific span names (**Run on names**).

Examples include:

- a tool call returned an error status;
- a model output contains a known secret pattern;
- a retrieval span exceeded a latency limit;
- a particular tool received a malformed identifier.

The match points to the individual operation that satisfied the rule.

#### Trace-level detections

Use trace level when the condition depends on the completed run, several operations, or the relationship between them.

Examples include:

- the same tool was called repeatedly;
- a required validation step never ran;
- one operation occurred before or after another;
- the total number, duration, or token count of selected spans crossed a limit;
- the final trace status or output matched a condition.

The match points to the run as a whole. You can then open its spans to inspect the supporting sequence.

#### Session-level detections

Use session level when the condition depends on several turns of one conversation or task. A session-level detection evaluates all turns of the logical session once, across its traces. It is available with the **Decision Model** and **Code** types. Sessions exist only when your application sends a stable session ID; see [Traces, spans, and sessions](https://docs.neatlogs.com/docs/core-concepts/traces-spans-sessions#session-related-traces-over-time).

> **Note:** Choose the smallest level that still contains all the evidence. If one tool result proves the condition, use a span-level rule. If you need counts, absence, order, or the final outcome, use a trace-level rule. If the condition spans several turns, use a session-level rule.

### Choose a detection type

The type controls how the condition is expressed. Start with the simplest type that represents the behavior precisely.

| Type | Best for | Example | Avoid it when |
| - | - | - | - |
| **Conditions** | Comparisons on structured span fields | Status is `ERROR` and duration is above 5 seconds | The boundary depends on meaning rather than a field value |
| **Regex** | Stable text patterns in span input or output | Output contains a known secret prefix | Wording varies enough that a pattern becomes fragile |
| **PII** | Supported categories of sensitive information | A model response contains an email address or phone number | You need to prevent capture or redact stored data |
| **Classifier** | Semantic categories scored by a built-in classifier | A response expresses refusal or a jailbreak attempt | The condition can be stated exactly with fields or text patterns |
| **Decision Model** | A plain-language criterion that a model checks, without training | The tool failed to complete the requested action | A deterministic type can express the condition exactly |
| **Trace Rules** | Counts, repeats, absence, order, and aggregates across a run | A payment tool ran before identity verification | One span contains the complete answer |
| **Code** | Business-specific logic in a Python or JavaScript `detect()` function | An output total differs from the sum of returned line items | A built-in rule can express the same condition more clearly |

Regex, Conditions, and PII run at span level. Trace Rules run on the complete trace. Decision Model and Code can target span, trace, or session level, and Classifier can run at trace level when a built-in classifier supports traces.

Detection types can produce different kinds of evidence. A deterministic rule may provide a direct boolean match, while a classifier can also carry a score. Treat the score as part of the signal, not as proof that the underlying conclusion is correct.

### When detections run

A detection is active as soon as you create it. Neatlogs evaluates every trace in the background after the trace completes, including imported traces, so matches appear shortly after a run finishes. Creating or enabling a detection also backfills matches over the last 14 days of traces.

To stop a detection, **Pause** keeps its past results but stops checking new traces, and **Disable** hides past results as well. See [Create a detection](https://docs.neatlogs.com/docs/monitoring/create-a-detection#what-happens-after-creation) for the full lifecycle.

### Review matches before assigning meaning

A match means the configured condition was satisfied. It does not tell you by itself whether the behavior is harmful, why it happened, or what should change.

Review a useful sample of:

- clear matches;
- normal runs that should not match;
- near misses around a threshold;
- different workflows and environments;
- changes in match frequency after deployments or traffic shifts.

This is how you find rules that are technically correct but operationally noisy. For example, repeated tool calls may be a defect in one workflow and expected pagination in another. Narrowing the scope is usually better than teaching people to ignore the signal.

[Video: detections-on-traces.mp4](https://docs.neatlogs.com/detections-on-traces.mp4)

*A detection match remains attached to the underlying run so the label can be checked against the evidence.*

### How a match becomes part of an incident

An **incident** is one production problem on the **incidents** page, with its evidence, investigations, priority, and status in one place. A match does not become an incident by itself. Incidents reach the page in two ways:

- **Neatlogs raises them.** Automatic analysis reviews recent span errors, latency above each operation's normal baseline, and detection matches. A model judges which detection matches indicate a real problem, and related events, such as the same error from the same operation, are grouped into one incident. When the problem continues, Neatlogs updates the existing incident instead of opening a new one.
- **You ask for one in investigate.** Describe the problem in **investigate** and Neatlogs can create an incident for it, checking the page for an existing one first. An investigation you start from chat produces a draft visible only to you, under **Drafts**, until you select **Track as issue**.

There is no control on the incidents page for creating an incident by hand.

Each incident brings the useful context together:

- the affected behavior, in **What we know so far** on the **Overview** tab;
- representative traces, spans, and detection matches on the **Evidence** tab;
- first seen, last seen, and how many runs were affected;
- priority and status;
- each investigation and its report on the **Investigations** tab, with the latest **Recommended action** on **Overview**;
- status changes, hand-offs, and comments on the **Activity** tab.

When an investigation turns out to describe an incident that is already open, Neatlogs links it to that incident and marks it **Duplicate** instead of creating a second incident.

#### Status tracks the work

The page groups incidents into **Open**, **Investigated** (an investigation has completed), **Resolved**, and **Drafts** tabs, and keeps archived incidents behind the **Archived fixes** (archive icon) button. Change an incident's status to **Open**, **Investigating**, **Resolved**, or **Archived** from its **Status** menu, and reopen a resolved incident the same way. Neatlogs never overwrites a status or priority that a person set. It can, however, resolve an incident it raised when nobody has changed or investigated it and later analysis no longer finds the problem.

Incidents have no assignee. Use comments to coordinate who is working on one.

#### Priority describes impact

Priority tells the team how urgently a problem deserves attention: **Critical**, **High**, **Medium**, or **Low**. Neatlogs gives an incident it raises an initial priority from fixed rules, for example ranking an error that ends a trace above an error in a nested step, and an investigation report carries its own. Change it with **Priority** on the incident when you know more about the impact.

Priority should reflect customer and business impact, not simply the number of matches or the confidence of a classifier. A high-confidence match can describe a low-impact condition. A single match can be critical if it exposes sensitive data or performs an unsafe action.

### When an alert should fire

An alert is useful only when a person or system should act. Create it after the detection is stable enough that you understand its normal volume.

| Alert rule | Use it when | Example |
| - | - | - |
| **Per event** | One occurrence deserves immediate attention | A high-risk data exposure detection matches |
| **Threshold** | A burst or sustained count matters more than one match | Five tool failures occur within 10 minutes |
| **Compound** | Several detection conditions together indicate the problem | Repeated tool calls and an error response occur in the same window |
| **Metric threshold** | An aggregate operational measurement crosses a boundary | Average latency rises above the accepted limit |
| **Ingestion health** | Missing telemetry is itself an operational problem | A production project stops receiving traces |

Set the evaluation window, threshold, severity (**Critical**, **Warning**, or **Info**), delivery channel, and cooldown to match the response you expect. Cooldowns prevent the same ongoing condition from sending a stream of identical notifications.

Every alert appears in the app. A rule can also notify by email, Slack, or one webhook. Alerts do not create evidence that was not already present, and firing an alert does not prove a root cause.

Incidents do not need an alert rule. Each new incident notifies project members according to their **Incident alerts** preference in **Settings → Account → Notifications**, and a project can also post new incidents to an **Incident Slack channel** under **Settings → Project → Notifications**. Alert rules cannot be muted or snoozed; disable a rule to stop it.

### Detections and Evals answer different questions

Both can identify concerning behavior, but they serve different jobs.

| Use a detection when... | Use an Eval when... |
| - | - |
| You can define a repeatable matching condition | You need judgment against a quality standard |
| The answer comes from fields, patterns, categories, or trace structure | The answer comes from a rubric and supplied evidence |
| The main result is where and how often the condition appeared | The main result is a comparable verdict for each subject |
| You want a stable production signal for filtering or alerting | You want human or AI reviewers, calibration, and aggregate results |

For the support agent, `lookup_order was called at least five times` is a detection. `The agent resolved the request without unnecessary steps` is an Eval question. A failed Eval may lead you to discover a repeatable failure mode and create a detection for it.

### Boundaries to keep clear

- A detection observes completed spans or traces. It does not block a model or tool call.
- PII detection labels evidence that may contain sensitive data. It does not redact what is captured, stored, or displayed.
- A match proves that the configured rule fired. It does not prove a defect or root cause.
- An alert decides when to notify. It does not investigate or resolve the condition.
- An incident records one problem and stays linked to its evidence, investigations, and resolution. Neatlogs can raise it, but people decide when it is resolved.

### Frequently asked questions

#### Does every detection need an alert?

No. Many detections are most useful as searchable labels and trends. Add an alert only when a defined response is expected.

#### Does every match become an incident?

No. Neatlogs's incident analysis decides which detection matches indicate a problem and groups related ones. A match may be expected, low impact, or useful only as a trend.

#### Can I test a detection before creating it?

Yes, for most types. While you configure a detection, the wizard previews recent spans or traces marked **Match** or **No match**. PII has no preview step. Review both matching and non-matching evidence before relying on the rule. Preview behavior differs by type because deterministic, scored, and code-based rules use different evaluation paths.

#### What if the match rate suddenly changes?

Open the underlying traces before assuming quality improved or declined. A deployment, traffic mix, workflow rename, instrumentation change, or missing telemetry can all change the count.

#### Can an imported trace produce matches?

Yes, if the imported trace contains the fields and relationships the detection needs. Normalization cannot evaluate evidence that the source did not export.

### Next step

[Create and test a detection →](https://docs.neatlogs.com/docs/monitoring/create-a-detection)

---

## Create a detection

https://docs.neatlogs.com/docs/monitoring/create-a-detection

Define a known production condition, test it against real traces, and turn matches into a useful signal.

A detection answers: **where did this known condition occur?** It labels matching spans or traces so you can filter, trend, investigate, and optionally alert on them.

Detections are best for conditions you can describe before the next run arrives. They do not decide whether the overall behavior met a subjective quality standard. That is an [Eval](https://docs.neatlogs.com/docs/core-concepts/evals-evaluators).

### Define the condition first

Write examples before choosing an implementation:

```text title="Condition"
Match: a tool call returns success=false or a 5xx status.
Do not match: the tool returns an empty but valid result.
Evidence: tool output and status attributes.
```

If you cannot name the evidence that proves a match, investigate more cases before automating it.

For example, “bad refund answer” is not yet a detection condition. “The final output mentions policy v2 after its retirement date” is closer, but it still needs a reliable request date and policy version field or text pattern.

### Choose a detection type

| Type | Level | Use it for | Example |
| - | - | - | - |
| **Regex** | Span | Deterministic text patterns in a span's input or output | Secret prefix, known error phrase, malformed identifier |
| **Conditions** | Span | Span fields such as status, name, latency, and tokens, combined with `AND`/`OR` logic | Error status and latency above a threshold |
| **PII** | Span | Selected personal-data types: **Email Address**, **Phone Number**, **Credit Card**, **IP Address**, **URL** | An email address in a model output |
| **Classifier** | Span, or trace when the classifier supports it | A built-in semantic classifier with a score | Jailbreak attempts or agent refusals |
| **Decision Model** | Span, trace, or session | A plain-language criterion that a model checks, without training | The tool failed to complete the requested action |
| **Trace Rules** | Trace | Match, count, order, aggregate, and absence checks across the complete trace | Tool called more than five times in one trace |
| **Code** | Span, trace, or session | A Python or JavaScript `detect()` function that returns true on a match | Business-specific validation |

Choose the simplest deterministic type that expresses the condition. Use **Classifier** or **Decision Model** only when the boundary is semantic, and **Code** only when built-in rules cannot represent it clearly.

### Create and test the detection

1. **Open Detections and start a new detection.** Select **detections** in the sidebar, then **Create detection**. Depending on your workspace configuration, the wizard opens directly to choosing the detection level and type (or offers a plain-English drafting step with **or set it up manually →** to jump straight to the manual path below).
2. **Choose the level.** Select **Span-level** when one operation contains the evidence. Select **Trace-level** when the rule depends on the whole execution or relationships across spans. Select **Session-level** when the evidence spans several turns of one conversation.
3. **Choose the type.** The cards depend on the level: span level offers Regex, Conditions, Classifier, Decision Model, PII, and Code; trace level offers Trace Rules, Decision Model, Code, and Classifier when a built-in classifier supports traces; session level offers Decision Model and Code. Use the decision table above.
4. **Set the scope.** For span-level rules, choose **All spans**, **Run on types** (for example LLM, tool, or MCP spans), or **Run on names** (specific span names from your traces). Trace-level and session-level rules evaluate the complete trace or session and skip this step.
5. **Configure and preview.** Add patterns, conditions, PII types, a classifier, a criterion, trace rules, or code. Most types show a preview of recent spans or traces marked **Match** or **No match** while you configure them. PII has no preview step.
6. **Review and create.** Enter a **Name** that describes the condition, an optional **Description** (or select **Autofill** to suggest both), and choose a **Detection group**. Check the level, type, scope, and configuration, then select **Create detection**.

![Creating a detection](https://docs.neatlogs.com/media/detections.gif)

*Create a detection from the Detections page, then validate it on evidence before relying on its matches.*

### Scope at the right level

Use **span level** for statements such as:

- this tool returned an error;
- this model output contains a secret pattern;
- this retrieval step exceeded the latency limit.

Use **trace level** for statements such as:

- the agent called the same tool repeatedly;
- the run completed without ever calling the required validator;
- total tool-call count exceeded the workflow limit.

A broad scope makes testing look successful because it finds many obvious matches. A useful scope finds the exact operational condition and excludes nearby normal behavior.

Use **session level** for statements such as:

- the user repeated the same request across turns without getting an answer;
- the assistant contradicted an earlier turn in the same conversation.

A session-level rule evaluates all turns of a logical session once, across its traces.

### Validate with positives and negatives

Review more than the first matching row:

| Test set | What it reveals |
| - | - |
| Clear positive examples | Whether the rule catches the intended failure |
| Clear negative examples | Whether normal behavior is mislabeled |
| Near misses | Whether boundaries and thresholds are correct |
| Different workflows or environments | Whether the scope leaks beyond its intended population |

[Video: detections-on-traces.mp4](https://docs.neatlogs.com/detections-on-traces.mp4)

*A match remains attached to the underlying trace evidence so it can be reviewed rather than trusted as an unexplained label.*

### Name and group it for operations

Prefer names that describe the matched condition, such as `Refund policy version missing`, over vague names such as `Bad response`. Groups should help readers interpret the signal consistently across the project.

After creating the detection, observe its baseline frequency before creating an alert. Traffic mix, a new workflow, or improved instrumentation can change volume without indicating a quality regression.

### What happens after creation

A new detection is active as soon as you create it. Neatlogs evaluates each trace in the background after the trace completes, so matches appear shortly after a run finishes. The detection never blocks or modifies the running agent.

Creating or enabling a detection also starts a backfill over traces from the last 14 days. The detection page shows **Backfilling historical data** with its progress until it finishes. Changing the rule or scope of an existing detection clears its earlier matches and backfills again.

Matches appear on the affected spans or traces, on the detection's **Flagged spans** or **Flagged traces** tab, and in detection trends on the **detections** list and the detection's **Overview** tab.

To stop a detection, open its menu and select **Pause** (keeps past results but stops checking new traces) or **Disable** (hides past results and stops checking new traces). If active alerts depend on the detection, Neatlogs lists the affected alerts for confirmation (`acknowledgedAlerts` in the Public API) before changing its status. Use the **Active**, **Paused**, and **Disabled** filters on the list to find them again.

The list also has a **Drafts** tab for AI-authored detections you have not approved yet, and a **Suggested** tab where Neatlogs proposes detections for your project. Review a suggestion, then accept or dismiss it.

Creating, editing, pausing, or deleting a detection requires the **Project Member** or **Project Admin** role on the project. If you are a **Project Viewer**, ask a project admin or an organization owner or admin to make the change.

> **Note:** **Using detections from a coding agent (MCP & CLI):** Agents can list rules, check backfills and trends, dry-run candidates, and draft rules using MCP `list_detections`, `get_detection_trend`, `get_detection_status`, `preview_detection`, and `create_detection` ([MCP tools](https://docs.neatlogs.com/integrations/mcp-tools#detection-tools)), or via `neatlogs detections` in [neatlogs CLI](https://docs.neatlogs.com/cli). Turning on or activating a drafted detection against live production traffic requires **Project Admin** approval.

### Diagnose a weak detection

| Symptom | Likely cause | Better response |
| - | - | - |
| Too many normal runs match | Scope or condition is too broad | Add negative examples and narrow the rule |
| Known failures do not match | Required evidence is missing or the pattern is too strict | Inspect fields and near misses |
| Matches cluster in an unrelated workflow | Span names, types, or project scope are too broad | Restrict the eligible population |
| Classifier scores are difficult to interpret | The semantic boundary or threshold is unclear | Review scored examples and clarify the condition |
| Code rule is hard to maintain | Built-in rules may express the same condition | Prefer Conditions, Regex, or Trace Rules when possible |
| Frequency changes after instrumentation work | The measurement changed | Compare field coverage before calling it a regression |

### Know when the detection is ready

Rely on it operationally when:

1. the condition is stated in observable terms;
2. the level and scope contain all required evidence;
3. clear positives match;
4. clear negatives do not match;
5. near misses behave as intended;
6. the name describes the condition rather than an assumed cause;
7. someone knows how matches will be reviewed.

Observe its normal production rate before attaching a paging alert.

### Frequently asked questions

#### Is PII detection the same as redaction?

No. Detection labels evidence that appears to contain selected PII. [Redaction](https://docs.neatlogs.com/sdk/pii-redaction) controls what is captured, stored, or displayed.

#### Can I change the level or type later?

No. Level and type are fixed once a detection exists, and **Duplicate** keeps them too. Create a new detection with the level and type you need, test it, then pause or disable the old one. You can edit the scope, configuration, name, description, and group of an existing detection with **Edit**.

#### Why does preview behavior differ by type?

Regex, Conditions, Trace Rules, and Code are deterministic, so a preview shows exactly which recent spans or traces match. Classifier and Decision Model results come from a model, so review several matches and non-matches rather than trusting one sample. PII has no preview in the wizard: review its first matches on the detection page after the backfill.

#### Should every detection create an alert?

No. Alert only when a match rate or threshold requires timely action. Many detections are more useful as filters and trends.

### Next step

[Create an alert from a stable signal →](https://docs.neatlogs.com/docs/monitoring/create-an-alert)

## Read the Home briefing

https://docs.neatlogs.com/docs/monitoring/home-digest

Use Home to see what needs attention, check that traces are arriving, and read the daily digest.

Home is the first page of a project. It shows what needs you now, whether traces are arriving, the project's key figures, and a short daily digest with links to the evidence.

### Confirm the scope first

Check the active project before you read Home. Everything on the page belongs to that project. A new project shows a setup checklist until the first traces arrive.

### Read Home from the top

#### Headline

The headline sums up the state of the project in one line. It tells you how many items need you, that traces have stopped, or that the project is calm.

#### Needs you

The **Needs you** card lists open and investigating incidents, plus alerts that fired recently and detections that fire far above their usual rate. Critical items come first, then the latest. The card shows five rows. Select **Show N more** to see the rest. Select **View incidents** to open the [Incidents board](https://docs.neatlogs.com/docs/incidents/review-incidents).

Select a row to open the incident, alert, or detection behind it. Home does not replace those pages. It points you to them.

#### Traces stopped

If a project that usually sends at least 10 traces a day goes quiet for three hours or more, Home shows a **Traces per day** card for the last 7 days. Select **Check instrumentation** to find out why traces stopped (see [Traces are not arriving](https://docs.neatlogs.com/docs/help/missing-traces)). Select **Mark as expected** if the silence is planned. For a rule that notifies you, create an **Ingestion health** [alert](https://docs.neatlogs.com/docs/monitoring/create-an-alert).

#### Daily digest

The digest is a short written summary of the day with evidence chips. Select a chip to open its evidence panel and the page that holds the full data. Each panel asks **Useful?**. Your answer helps improve later digests.

Use the arrows beside the digest to move to the previous or next day. A past digest is a saved snapshot, so it does not change. If a day shows **No digest for this day**, no digest was prepared for it. Nothing is sent when every project is quiet.

If a digest could not be prepared, Home offers a retry. Other parts of Home stay available.

Digests are prepared in the background from saved project data. Opening Home does not generate one. You can choose whether to receive the digest by Slack and email under **Settings → Account → Notifications**. The daily digest is also a [webhook](https://docs.neatlogs.com/docs/workspace/integrations) event.

#### Project figures

The project panel shows six figures for a range you choose: **last 24 hours**, **last 7 days**, or **last 30 days**. The figures are the error rate, evals passed (or eval runs), sessions, spend, open incidents, and detections watching. Read totals beside rates. More spend with a steady cost per run usually means more traffic.

For a deeper view of cost, latency, errors, and tokens, open **analytics**. See [Monitor quality and operations](https://docs.neatlogs.com/docs/monitoring/quality-and-operations).

### Move from summary to action

Use this sequence for a material item:

1. open the linked evidence;
2. confirm the affected population and time range;
3. open the related incident, or investigate the evidence when the cause is unknown;
4. create or tune a detection when the behavior can be defined repeatedly;
5. verify the change against new production evidence.

### Frequently asked questions

#### Is Home a real-time alert feed?

No. [Alerts](https://docs.neatlogs.com/docs/monitoring/create-an-alert) handle time-sensitive response. Home gives a current picture and a daily summary.

#### Can I edit a past digest?

No. Past digests are read-only. Use their linked evidence to continue work in Incidents, Investigate, Detections, Alerts, or Evals.

#### Does a calm Home prove every run was correct?

No. It means nothing needs you right now. A behavior without a detection or Eval can still go wrong.

### Next step

[Review incidents that need attention →](https://docs.neatlogs.com/docs/incidents/review-incidents)

---

## Monitor quality and operations

https://docs.neatlogs.com/docs/monitoring/quality-and-operations

Read quality, cost, latency, errors, and production evidence as one operational picture.

Monitoring tells you **where behavior changed**. Traces and investigations tell you **what happened and why**.

Start on [Home](https://docs.neatlogs.com/docs/monitoring/home-digest) when you want a period briefing and prioritized findings. Open Analytics when you need to explore the underlying quality, cost, latency, token, and error measurements directly.

The useful monitoring loop is:

```text
Choose a production question
    ↓
Read the relevant quality and operational signals
    ↓
Compare equivalent populations and periods
    ↓
Open representative traces
    ↓
Investigate or alert when action is needed
```

### Start with a question, not a dashboard

Examples:

- Did refund-answer quality decline after release 2026.08.20?
- Is the checkout agent slower because of model latency or repeated tools?
- Did the recently fixed policy failure return?
- Are costs rising because traffic increased or because each run uses more tokens?

The question determines the project, time range, workflow, comparison period, and signals you need.

For a daily check, open **home**. Its **Needs you** card surfaces open incidents, detections firing well above their usual rate, and alerts that fired. Home also shows a **Traces per day** card when a project that normally sends traces has been silent for at least three hours. The **daily digest** summarizes the day. Treat these as starting points, then scope the question in **analytics** or **traces**.

### Establish a fair scope

Before interpreting a movement, confirm:

- project;
- workflow, model, agent, or tool;
- time range (time pickers use your browser's local time);
- release, prompt, or model version;
- traffic volume and customer mix;
- Eval sampling rate and schedule;
- detection scope and recent edits.

**analytics** covers one project. It filters by **Workflow**, **Model**, **Agent**, **Tool**, **Framework**, **Detection**, **Status**, **Session ID**, and **User ID**, over presets from **15 mins** to **3 months** or a **Custom** range of up to 90 days (the default is the last 14 days). It has no environment or release filter. Record environment and release as [tags](https://docs.neatlogs.com/sdk/tags), as described in [Keep environments and releases separate](https://docs.neatlogs.com/docs/workspace/projects-and-workflows#keep-environments-and-releases-separate), and filter **traces** by **Tags** or **Metadata** to compare them.

Compare equivalent populations. A quality score can fall because a new workflow or harder customer cohort entered the sample.

### Read quality signals

#### Eval results

Use a **Recurring** Eval schedule for questions that require a rubric. Compare batches with the same question, reviewers, and **Sampling rate**. Neatlogs does not chart Eval results across batches, so open each batch's **Report** tab, or export its responses, and compare them side by side. See [Read results and calibrate evaluators](https://docs.neatlogs.com/docs/evals/results-and-calibration).

Open failed and surprising verdicts. A changed average may come from one failure slice or a rubric update rather than a broad regression.

#### Detection frequency

Detections track known conditions. Read counts together with traffic volume and open representative matches.

The **detections** list shows a **Trend** sparkline for each detection, and a detection's **Overview** tab charts it over **7d**, **14d**, **30d**, or **3m**. In **analytics**, the **Detection rate** card and the **Detection analysis** widget show hits and hit rate per detection.

A spike can mean:

- the behavior truly became more common;
- traffic shifted toward an affected workflow;
- the detection's rule or scope was edited, which clears its earlier matches and backfills the last 14 days;
- instrumentation began capturing evidence that was previously absent.

#### Team and customer reports

Reports can reveal failures not covered by existing Evals or detections. [Link them to traces](https://docs.neatlogs.com/docs/collaboration/flag-a-problem), then decide whether the pattern deserves a new signal.

### Read operational signals

**analytics** opens with six cards: **Total traces**, **Avg duration**, **Total cost**, **Error rate**, **Avg tokens**, and **Detection rate**. Each card compares the selected range with the previous period of the same length. Below them are the **Time breakdown**, **Cost breakdown**, **Error analysis**, **Detection analysis**, **Tool performance**, **Trace comparison**, and **Arc patterns** widgets.

![The analytics cards and widgets](https://docs.neatlogs.com/media/analytics.gif)

*Scope the dashboard before interpreting a change, then open the runs behind the affected signal.*

A pill at the bottom of the page cycles through short notes on what changed in your data, such as a tool failing more often or a detection spiking. Use the arrows to move between them. Widgets also have an **Ask AI** button. It opens **investigate** with a ready-made question that you can edit before you send it. See [Search across production](https://docs.neatlogs.com/docs/investigate/search-production).

Do not rely only on averages:

| Signal | Read alongside |
| - | - |
| **Avg duration** | Slow runs in **Trace comparison**, tool p50 and p95 in **Tool performance**, workflow mix |
| **Total cost** | **Total traces**, cost per run, and **Cost breakdown** by model, agent, or workflow |
| Error count | **Error rate**, categories and first and last seen in **Error analysis**, total traffic |
| **Avg tokens** | Model and prompt version, tokens per group in **Cost breakdown** |
| Tool latency | **Error %**, **Retry %**, and p95 in **Tool performance**, provider status |

Trace duration is shown as an average only. Percentiles are available per tool in **Tool performance**, and as the **P95** and **P99** aggregations of a [Metric threshold alert](https://docs.neatlogs.com/docs/monitoring/create-an-alert).

### Move from trend to evidence

When a chart changes:

1. identify when the movement began;
2. compare release, prompt, model, workflow, and traffic changes;
3. segment the affected population;
4. open traces from before and after (chart points do not link to traces, so filter **traces** to the same window and filters, or open a tool's recent traces from its row in **Tool performance**);
5. inspect the execution path behind the signal;
6. decide whether the change is a regression, expected movement, or measurement change.

| Possible explanation | Evidence to check |
| - | - |
| Real quality regression | Same population and rubric, worse verdicts, confirmed traces |
| Traffic-mix change | Workflow, customer, model, or environment slices |
| Release regression | Release tag boundary and changed execution path |
| Instrumentation change | Field coverage and span structure before and after |
| Detection drift | Matches, near misses, and edits in the detection's **Update history** |
| Sampling change | Eval **Sampling rate**, batch cap, and schedule |

### Compare models, workflows, and tools

Change one primary dimension at a time where possible. Comparing model A in production refund traffic with model B in staging checkout traffic cannot isolate model behavior.

Use stable workflow, environment, release, and model identity. Then inspect cases that explain the aggregate difference.

In **analytics**, filter by **Model**, **Workflow**, **Agent**, or **Tool**, and group **Cost breakdown** or **Time breakdown** by model or agent. **Trace comparison** lines up recent runs of one workflow and flags outliers against the median; select **Pin as baseline** to compare the others with a known-good run. It compares runs within a workflow, not releases.

### Watch recently fixed behavior

For every important fix, monitor:

- the original failure signal;
- the Eval that represents expected behavior;
- operational guardrails affected by the change;
- representative new production traces;
- the release or prompt version containing the fix.

Define how long and how much traffic is enough before closing the incident. See [Verify a fix](https://docs.neatlogs.com/docs/incidents/verify-a-fix).

### Decide whether to alert or investigate

| Situation | Next action |
| - | - |
| Known stable signal needs a timely response | Create or tune an alert |
| Trend changed but cause is unclear | Open representative traces and investigate |
| One run is clearly wrong | Flag it and start from that failure |
| Eval and detection disagree | Compare their questions and populations |
| Data disappears | Create an **Ingestion health** alert and follow [Traces are not arriving](https://docs.neatlogs.com/docs/help/missing-traces) |

Not every regression should page someone. Alert only when an owner has a defined response.

### Frequently asked questions

#### Why do Eval and detection trends disagree?

They may measure different questions, subjects, or populations. Compare scope, time range, rubric, and detection condition.

#### What is the difference between Analytics and Investigate?

Analytics summarizes configured measurements. Investigate gathers evidence to answer an open causal question.

#### How do I compare releases?

Neatlogs has no release filter. Attach a stable release identifier as a tag during instrumentation, filter **traces** by **Tags** for each period, and keep other population dimensions comparable.

#### What if cost rises while cost per run stays stable?

Traffic likely increased. Confirm trace volume and workflow mix before treating it as an efficiency regression.

#### Can I export Analytics or change its layout?

Analytics has no export. You can rearrange widgets, hide them, and reset the layout from its edit control.

#### Should a dashboard movement automatically create an incident?

No. Confirm the evidence and impact first. Track the behavior as an incident only when it represents actionable work.

### Next step

[Investigate a change in production →](https://docs.neatlogs.com/docs/investigate/search-production)

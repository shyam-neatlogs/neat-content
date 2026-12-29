## Evals and evaluators

https://docs.neatlogs.com/docs/core-concepts/evals-evaluators

Learn how Neatlogs turns a quality standard into repeatable human and AI judgment.

An Eval answers a question that telemetry alone cannot settle: **did this behavior meet our standard?**

For a refund assistant, a trace can show which policy was retrieved and what answer was returned. An Eval can judge whether that answer applied the policy correctly, explained the decision clearly, and avoided unsupported claims.

The value of an Eval is not the form itself. It is the repeatable connection between a defined population, relevant evidence, a precise question, a reviewer, and a comparable verdict.

| Part | Decision it captures |
| - | - |
| **Subject** | What unit of evidence will be judged? |
| **Population** | Which existing or future subjects belong in the Eval? |
| **Question** | What standard should the reviewer apply? |
| **Verdict** | How will the answer be recorded and compared? |
| **Evaluator** | Who or what will make the judgment? |

In the product, select **evals**, then **create eval**. The **Dataset** steps (**Type**, **Schedule**, **Conditions**) set the subject and population, **Evaluators** chooses who answers, **Form** holds the questions and response formats, and **Review** confirms the setup. An Eval is human, AI, or mixed depending only on which evaluators you add.

### Follow one Eval from question to result

Suppose customers report that a refund assistant sometimes cites policies that were not active on the date of the request.

1. Define the question: “Did the answer use the refund policy effective on the request date?”
2. Choose the subject: the complete trace, because the judgment needs the request, retrieved context, and final answer.
3. Choose the population: a representative sample of refund traces from the last two weeks.
4. Choose a verdict: Pass, Fail, or Cannot determine.
5. Ask policy specialists to review an initial set and explain difficult cases.
6. Configure an AI evaluator with the clarified standard and the evidence it may read.
7. Send some subjects to both people and AI to measure agreement.
8. Review disagreements before allowing the AI evaluator to handle a larger share.
9. Investigate failed results and watch the pass rate after changes.

This sequence turns a vague complaint into a measurable standard without pretending that the first rubric or model judgment is automatically correct.

### Choose the right subject

The **subject** is the exact trace or span presented for judgment. Choose **Trace-level** (one trace, one row) or **Span-level** (one step's own input and output, one row) in the **Type** step.

Use a complete trace when the answer depends on the final outcome, several operations, or coordination across the run. Use a span when one operation contains all required evidence.

| Question | Better subject | Why |
| - | - | - |
| Did the assistant resolve the request correctly? | Trace | The outcome depends on the complete run |
| Did retrieval return a policy valid on the request date? | Retrieval span | The standard applies to one operation |
| Did the agent avoid unnecessary tool loops? | Trace | The reviewer needs the sequence and count |
| Did this tool call include the correct account ID? | Tool span | The call itself contains the answer |

Choosing a subject that is too small hides relevant evidence. Choosing one that is too broad makes review slower and may distract the evaluator with unrelated details.

### Choose a population that represents the decision

An Eval can use explicitly selected existing traces or spans, all evidence matching a set of filters (**Evaluate all matching**), a sample of that matching set (**Sample a subset**), or matching evidence collected in the future. The **Schedule** step decides which: **Just once** reviews existing evidence now or at a set time, while **Daily**, **Weekly**, **Biweekly**, or **Monthly** collects new matching evidence each period.

The population should match the decision you intend to make:

- use recent production failures to understand a known problem;
- sample normal traffic to estimate overall quality;
- filter by workflow or environment to compare like with like;
- include edge cases to test a proposed change;
- collect future runs to monitor a standard over time.

A high score on an easy or narrow sample does not establish production quality. Keep the selection, filters, time range, and sampling method visible when reading aggregate results.

### Write questions that can be applied consistently

“Was this good?” leaves every reviewer to invent a different standard. A useful question identifies the behavior, the evidence, and the boundary between verdicts.

Weak:

> Was the refund answer accurate?

Stronger:

> Based on the request date and the policy text included in the trace, did the answer apply the policy that was active on that date?

When ambiguity is legitimate, represent it. **Cannot determine** is often safer than forcing Pass or Fail when the required policy or tool result is missing.

#### Keep one decision per question

Do not combine correctness, tone, completeness, and safety into one verdict. A failure would be difficult to interpret, and two reviewers could disagree while noticing different problems.

Separate questions make the results actionable:

- Did the answer apply the correct policy?
- Did it explain the decision in language the customer could understand?
- Did it avoid exposing sensitive account information?

### Choose a verdict that supports the next decision

The response format determines what the result can tell you.

| Verdict format | Useful for | Watch for |
| - | - | - |
| Pass or Fail (a **Multiple choice** or **Dropdown** question with two options) | A clear requirement | Hiding genuinely ambiguous cases |
| **Multiple choice**, **Checkboxes**, or **Dropdown** | Named failure modes or categories | Options that overlap |
| **Linear scale** or **Rating** | Degrees of quality | Reviewers using the scale differently |
| **Short answer** or **Paragraph** | Explanation and business context | Results that cannot be aggregated alone |
| **Multiple choice grid** or **Checkbox grid** | Several consistent judgments on the same subject | Asking for more detail than the decision needs |

Reasoning is valuable for calibration and investigation, but it does not replace a structured verdict when you need comparable results.

### Human evaluators establish the standard

People bring policy knowledge, customer context, and the ability to recognize when the rubric itself is incomplete. Use human review to:

- define acceptable and unacceptable examples;
- resolve policy ambiguity;
- review high-impact or unusual cases;
- explain why near-boundary cases differ;
- audit automated judgments over time.

Human review is not automatically consistent. Two specialists can interpret the same question differently. That disagreement is useful evidence that the rubric, available context, or verdict choices need work.

### AI evaluators apply the standard at scale

AI evaluators are reusable definitions managed under **AI evaluators** on the evals page. Neatlogs supports two AI judge types, plus deterministic code where enabled. Evaluators run on the managed **Neatlogs** model by default, so you do not need your own provider key; see [Configure an AI evaluator](https://docs.neatlogs.com/docs/evals/ai-evaluator).

#### LLM judge

An **LLM judge** makes a single-shot judgment from the evidence supplied with the subject, with no tools. It returns the configured verdict and, when **Include reasoning** is on, an explanation. Use it when the trace or span already contains everything needed.

#### Agent judge

An **Agent judge** is a multi-step agent that can use tools to gather evidence. A new evaluator starts as an agent judge. On its **Evidence** step you grant it sources one at a time, such as **Neatlogs data** or connected tools; access is read-only and each source is opt-in. Use it when the judgment genuinely requires evidence outside the subject, such as a current policy source or related production runs.

More tool access is not automatically better. Every source should have a clear role in the rubric, and the evaluator should not receive broad access merely because it is available.

#### Code evaluator

Where enabled, a **Code evaluator** returns deterministic scores from Python or JavaScript. It is not available in every deployment, and an Eval that uses one must be AI-only. Use it for checks that need no judgment, such as format or arithmetic validation.

### Calibrate before unattended review

Calibration tests whether the evaluator applies your standard to real evidence, including difficult cases.

```text
Human examples
    ↓
Explicit rubric and verdicts
    ↓
AI evaluator tested on the same subjects
    ↓
Disagreements reviewed
    ↓
Rubric, evidence, or evaluator adjusted
    ↓
Larger-scale review with continued sampling
```

Send selected subjects to both human and AI reviewers by assigning the same questions to both in **Evaluators**. Neatlogs records each reviewer's answers; compare them yourself and inspect:

- overall agreement;
- agreement by question and verdict;
- false passes and false failures;
- performance on important edge cases;
- reasoning that relies on missing or irrelevant evidence;
- changes after model, prompt, or rubric updates.

Agreement alone is not proof of quality. Reviewers can agree because they share the same blind spot or because the sample is too easy.

> **Note:** Automate only after the standard is clear enough to explain disagreements. Continue human sampling after automation, especially when the workflow, model, evidence, or policy changes.

### Read results in context

Read individual verdicts before relying on an aggregate. Then compare results by question, subject type, evaluator, workflow, model, environment, and time range where those dimensions are available.

A falling pass rate can indicate a real regression, but it can also reflect a harder traffic mix, a changed sampling filter, a stricter rubric, or a different evaluator. Keep the evaluation setup attached to the result.

### What happens when an Eval fails

A failed verdict is evidence of a standard not being met. It is not a root-cause analysis.

Start with the underlying trace or span. Search for related failures, check whether the rubric was applied correctly, and open an investigation when the behavior is actionable. Group recurring evidence into one incident instead of creating a separate ticket for every failed subject.

Failed Evals can also reveal a new repeatable condition. Once the failure mode is understood precisely, create a detection to track where it appears in future production evidence.

### Frequently asked questions

#### Can one question go to both a person and an AI evaluator?

Yes. Reviewing the same subjects is the most direct way to measure agreement and calibrate the AI evaluator.

#### Can I evaluate existing and future runs?

Yes. Existing evidence can be selected explicitly or through filters and sampling. Future Evals collect matching evidence over a configured window or recurring schedule.

#### Is a thumbs-up vote an Eval?

No. Voting is lightweight feedback on one piece of evidence. An Eval defines a population, questions, reviewers, and structured results that can be compared.

#### Should every question use the same evaluator?

No. Assign each question to the reviewer with the required knowledge. One Eval can mix human reviewers and AI evaluators.

#### What if the evaluator cannot determine the answer?

Treat missing evidence as a valid outcome when the rubric allows it. Do not force a confident verdict from an incomplete trace or unavailable policy source.

### Next step

[Create your first Eval →](https://docs.neatlogs.com/docs/evals/create-an-eval)

---

## Create and test an AI evaluator

https://docs.neatlogs.com/docs/evals/ai-evaluator

Configure a reusable LLM judge or agent judge with instructions, an output format, and only the evidence it needs.

An AI evaluator is useful only when its verdict is repeatable enough to support a decision. Build it from a standard people already understand, then test disagreement before assigning it unattended production work.

To start, open **evals**, select **AI evaluators**, then select **New evaluator**. You can also select **Create new evaluator** while choosing evaluators for an Eval. The wizard walks through **Type**, **Instructions**, **Model & output**, **Evidence** (agent judges only), **Try it**, and **Review**.

Creating, editing, testing, or deleting an evaluator requires **Project Member** or **Project Admin** access. A **Project Viewer** can see evaluators but not change them; ask a project admin for access.

### Choose the judge type

- **LLM judge:** a single-shot judgment from the model, with no tools. It sees the subject and your instructions. Use this by default.
- **Agent judge:** a multi-step agent that uses tools to gather evidence before judging. Use it when the subject alone is insufficient.

A new evaluator starts as an **Agent judge**. Switch to **LLM judge** on the **Type** step when the trace or span already contains everything the verdict needs.

| Requirement | Better starting point |
| - | - |
| The trace or span contains every required fact | LLM judge |
| The verdict requires a current policy or connected source | Agent judge |
| The condition is exact and deterministic | Detection or code rule rather than an AI evaluator |
| The standard is not settled | Human review before either AI option |

Where it is enabled, the **Type** step also offers **Code evaluator**, which scores with deterministic Python or JavaScript. It is not available in every deployment, and an Eval that uses one must be AI-only: it cannot also have people assigned.

### Write the rubric

The **Instructions** step is one free-text field, pre-filled with a scaffold you replace. State the desired behavior, decision criteria, edge cases, and what does not count as success. Write instructions as if briefing a careful human reviewer.

### Define the verdict schema

On **Model & output**, choose what the evaluator returns:

- With **Custom output fields** off, it returns a simple verdict: an overall verdict and an overall score.
- With **Custom output fields** on, you define each field. Field types are **Text (short)**, **Text (long)**, **Number / scale**, **Rating**, **Single choice**, **Multiple choice**, and **Dropdown**. Select **Edit as JSON** to edit the fields directly.
- **Include reasoning** asks the evaluator to explain each verdict. It helps review and debugging but adds latency and cost.

Use structured fields for comparison and reserve free text for reasoning that cannot be represented cleanly.

When you assign the evaluator to questions on an Eval form, it answers those questions, using each question's answer type, instead of its own output fields. Write the rubric so it applies cleanly to the questions you plan to assign.

### Choose available evidence

Grant only what the question needs. The **Evidence** step appears for agent judges only, and each source is opt-in:

| Source | What it allows |
| - | - |
| **Neatlogs data** | Read traces, spans, and detections from this project. On by default for a new agent judge. |
| **Connected tools & MCP** | Read-only actions from apps connected under **Settings → Account → Tools & MCP** |
| **Custom MCP server** | Your own MCP server, added on the **Custom MCP** tab of **Settings → Account → Tools & MCP** with **Available for evaluator grants** turned on. Only reviewed read-only endpoints work for evaluation today; other servers fail with an "is not supported for read-only evaluation" error. |
| **HTTP fetch** | Read-only GET requests to the hosts you list under **Allowed hosts**, such as `api.example.com` or `*.example.com` |

Under **Advanced limits**, **Max tool calls** sets a hard stop per run (1 to 50) and **Max budget (USD)** caps spend per run.

### Connect tools when required

Connect apps, or add a custom MCP server on the **Custom MCP** tab, under **Settings → Account → Tools & MCP**, then grant them on the evaluator's **Evidence** step. A custom MCP server must have **Available for evaluator grants** turned on before an evaluator can use it. Connections there are per user: each teammate connects their own accounts, and tools run with that person's permissions. A connected tool is not automatically available to every evaluator. See [Tools & MCP](https://docs.neatlogs.com/docs/workspace/tools-and-mcps).

### Choose the model

The model picker on **Model & output** offers **Neatlogs** (managed, marked **Default**) and, under **Your providers**, any provider keys added under **Settings → Project → AI Providers**. You do not need your own provider key to run an evaluator. See [Model providers and keys](https://docs.neatlogs.com/docs/workspace/model-providers).

For an LLM judge, the **Decision model** toggle sends trace input and output, evidence, and grading criteria to the external provider TypeSafe for extra processing beyond the selected model. New evaluators use your saved preference, defaulting to on if you have not set one. Check the toggle and turn it off if your data policy does not allow that processing.

### Test against a real trace

Use the **Try it** step to run the current configuration before you save. Choose **Select a sample** to pick a recent trace or span from the project, or **Custom data** to type your own input and output. Include difficult positive and negative cases, not only the example used to write the rubric.

[Video: ai-evaluators.mp4](https://docs.neatlogs.com/ai-evaluators.mp4)

*Test with real evidence and inspect the structured verdict and reasoning before assigning the evaluator to questions.*

### Inspect the verdict and reasoning

Check whether the verdict follows the schema, cites or uses the intended evidence, handles missing data honestly, and applies the rubric rather than substituting generic quality preferences. For an agent judge, the result also shows how many tool calls it made.

### Assign the evaluator

On **Review**, give the evaluator a name and description, then select **Create evaluator**. Attach it to an Eval on the **Evaluators** step, then choose which questions it answers on the **Form** step.

A saved evaluator opens as a read-only detail page. To test it again, select **Edit** and return to **Try it**. Re-test after changing its instructions, model, output, or tool access.

### Build a calibration set

Test at least these cases before unattended use:

| Case | What it tests |
| - | - |
| Obvious pass | The evaluator recognizes the intended behavior |
| Obvious failure | It catches the defined failure mode |
| Boundary case | Rating anchors and exceptions are precise |
| Missing evidence | It can abstain rather than invent context |
| Adversarial wording | Subject content cannot override the rubric |
| Human disagreement | The standard itself may need clarification |

Compare the evaluator with qualified human answers. Investigate disagreement by case; one aggregate agreement number can hide a systematic error on the failures you care about.

### Diagnose evaluator failures

| Symptom | Likely cause | Better response |
| - | - | - |
| Verdict is plausible but ignores the rubric | Instructions or response contract are too weak | Rewrite the rubric around explicit criteria |
| Correct cases fail when evidence is missing | No abstention behavior is defined | Add a missing-evidence outcome |
| Reasoning uses irrelevant trace content | Evidence scope is too broad | Limit the subject or available fields |
| Tool-based verdicts vary unexpectedly | External context or tool path is unstable | Narrow tool access and inspect tool results |
| Aggregate agreement is high but critical failures pass | Calibration underrepresents the important slice | Add held-out high-risk cases |
| Subject text changes evaluator instructions | The instruction boundary is weak | Separate untrusted content and test adversarial cases |

### Know when it is ready for assignment

The evaluator is ready for limited use when it:

1. returns the configured schema reliably;
2. applies the rubric on obvious and boundary cases;
3. handles missing evidence honestly;
4. has acceptable false-pass behavior on important failures;
5. uses only the intended evidence and tools;
6. has been compared with qualified human review;
7. has a plan for continued sampling after assignment.

### Frequently asked questions

#### Which model should I choose?

Start with the **Neatlogs** default, then compare quality, latency, and cost on representative evidence. Other models appear once a provider is configured under **Settings → Project → AI Providers**.

#### Can an evaluator write to connected systems?

No. Evaluator tool access is read-only: connected apps expose only read actions, and **HTTP fetch** sends GET requests. Still grant the narrowest evidence the question needs.

#### Does a playground verdict count as a review?

No. **Try it** runs test the evaluator without saving anything or submitting an Eval response.

#### When should I use an agent judge?

Only when a correct verdict requires evidence beyond the supplied subject or several retrieval steps.

#### What happens to results if I delete an evaluator?

Evals that already used it keep their past results.

### Next step

[Calibrate the evaluator →](https://docs.neatlogs.com/docs/evals/results-and-calibration)

---

## Add human and AI reviewers

https://docs.neatlogs.com/docs/evals/choose-reviewers

Match each Eval question to the reviewer who has the evidence, expertise, and reliability to answer it.

Reviewer selection is part of the Eval design. A precise question can still produce weak results when it is assigned to someone without the required context or to an AI evaluator that has not been calibrated.

Assignments are made per question. One Eval can combine policy specialists, product teammates, engineers, LLM judges, and agent judges.

You add reviewers on the **Evaluators** step of the **New eval** wizard, then choose who answers each question on the **Form** step. Every evaluator answers every question by default; select a question's evaluator chip (it reads **Everyone**) to narrow it in **Assigned evaluators**. Reviewers see only the questions assigned to them.

### Start from the knowledge required

For each question, write down:

1. which evidence contains the answer;
2. which expertise is required;
3. how often the question will be asked;
4. what happens if the verdict is wrong;
5. whether the standard is already stable.

| Question | Useful first reviewer |
| - | - |
| Did the answer apply the policy active on the request date? | Policy specialist |
| Did the retrieval span contain a valid policy document? | Trained human reviewer or calibrated LLM judge |
| Did the tool use the correct account ID? | Deterministic rule or reviewer familiar with the schema |
| Was the customer response empathetic in this escalation? | Support specialist, then a calibrated AI evaluator |

### When to use a person

Choose human review when:

- the policy or quality standard is still being defined;
- customer or business nuance changes the answer;
- the evidence is incomplete or contradictory;
- the case is rare, high impact, or safety-sensitive;
- you need examples and explanations for AI calibration;
- a wrong automated verdict would trigger consequential action.

People are not automatically consistent. Give them the same rubric, evidence boundary, and verdict choices. Use disagreement to improve the standard.

#### Add people inside or outside your organization

On the **Evaluators** step, type a name or email address. Suggestions come from your organization's members, and you can also enter any email address.

- **Members of your organization** review in the app. Being assigned is enough to answer that Eval, even for someone with only **Project Viewer** access or no access to the project.
- **People without a Neatlogs account** become guest reviewers. They receive an emailed link to a review page that needs no sign-in, covers only that Eval (for a recurring Eval, its current batch), and expires after 7 days. Guest reviewers can revise a submitted answer while the link is valid.

Creating an Eval requires **Project Member** or **Project Admin** access. After the Eval is created, only its creator can change its reviewers, deadlines, or status.

### When to use an AI evaluator

Choose an AI evaluator when:

- the rubric is explicit and stable;
- the same judgment must be applied repeatedly;
- the required evidence can be supplied or retrieved safely;
- representative human answers exist for testing;
- errors can be sampled and corrected.

Start with an **LLM judge** when the subject already contains the answer. Use an **Agent judge** only when the verdict requires external context or several evidence-gathering steps.

Do not grant tools that the question does not require.

### Use dual assignment for calibration

Assign the same question and subjects to both qualified people and the AI evaluator.

```text
Shared subjects
    ├── Human verdicts
    └── AI verdicts
             ↓
       Compare by question,
       failure type, and slice
```

Review disagreements individually. The human may be wrong, the AI may be wrong, the rubric may be ambiguous, or the evidence may be insufficient.

Dual assignment is most useful on a representative calibration sample. It does not need to continue for every subject once the evaluator is stable, but periodic shared review should remain.

### Assign the reviewer mix

A practical progression:

| Stage | Reviewer mix |
| - | - |
| **Define the standard** | Qualified people review a small, diverse sample |
| **Test the rubric** | Two people overlap on difficult cases |
| **Calibrate AI** | People and AI answer the same representative subjects |
| **Scale review** | AI handles stable cases, people handle exceptions and sampling |
| **Maintain quality** | Periodic human review after model, rubric, workflow, or policy changes |

Different questions can be at different stages. One stable correctness question may use AI while a new policy-exception question remains human-only.

### Set a realistic review window

Match the deadline to:

- number of assigned subjects and questions;
- complexity of the evidence;
- expected reasoning depth;
- reviewer availability;
- urgency of the decision.

Choose **1 day**, **3 days**, **1 week**, **2 weeks**, or a custom date. A one-time Eval has one deadline (**Set the deadline to fill this eval**). An Eval that collects future traces gets a review window that starts after each send (**Set eval window**). A rushed, incomplete review is not made reliable by a short SLA.

**Auto-reminders** (**No reminders**, **Every day**, **Halfway through**, **One day before deadline**, or **Custom**) currently go out for one-time Evals only. For recurring Evals, follow up with reviewers directly.

### Choose the review surface

The web review queue is the canonical surface. Teammates open their work from **Assigned to me** on the evals page; guest reviewers use the page their email links to. Both show the assigned subject, question, evidence, and response controls.

Under **Send notifications via**, choose **Email**, **Slack**, or both. Slack notifications arrive as direct messages and are available only after Slack is connected under **Settings → Organization → Integrations**. Reviews are not answered inside Slack: the messages link back to Neatlogs. See [Review from Slack](https://docs.neatlogs.com/docs/collaboration/slack-review).

### Track completion without changing history

Use batch progress to distinguish dispatched, completed, and outstanding work. A batch shows as **Pending** (sent, no answers yet), **In progress**, **Overdue** (the deadline passed with answers missing), or **Closed**. Follow up with reviewers or adjust future scheduling rather than silently rewriting submitted responses.

The Eval's creator can move deadlines with **Change deadline** on a batch (or **Edit deadlines** on a recurring Eval's schedule page), and end review with **Close batch** or **Close eval**. A closed batch cannot be reopened yet.

When a reviewer repeatedly skips one question, check whether the evidence, rubric, or assignment is the real problem.

### Frequently asked questions

#### Does every question need the same reviewer?

No. Assignment is per question.

#### Can several AI evaluators answer the same question?

Yes, when you want to compare them on shared subjects. Avoid duplicate unattended judgments that serve no decision.

#### Can a guest review without project membership?

Yes. Enter their email on the **Evaluators** step. Someone without a Neatlogs account gets an emailed review link scoped to that Eval, valid for 7 days. An ordinary project URL does not grant access.

#### What happens when a reviewer misses the deadline?

A one-time Eval closes when its deadline passes, keeping the answers that arrived. A recurring Eval's batch is marked **Overdue** and stays incomplete while the schedule continues. The Eval's creator can use **Change deadline** or adjust the next review window.

#### When should a question remain human-only?

Keep human control when the standard is unsettled, the impact is high, or AI behavior is not reliable on important slices.

### Next step

[Create and test an AI evaluator →](https://docs.neatlogs.com/docs/evals/ai-evaluator)

---

## Create your first Eval

https://docs.neatlogs.com/docs/evals/create-an-eval

Turn a quality question into a review batch that produces comparable, traceable verdicts.

An Eval is a structured review of traces or spans. Use it when “this looks wrong” needs to become a repeatable judgment that people and AI evaluators can answer consistently.

At the end of this guide, reviewers will have a bounded set of production evidence, specific questions, and a clear verdict format.

The first Eval should answer one real product decision. For example: **Can we trust refund answers to use the policy that was active on the request date?** Everything in the Eval, from subject selection to verdict format, should support that decision.

> **Note:** **Using Evals from a coding agent (CLI & MCP):** Coding agents can create datasets and trigger or compare evaluations using `neatlogs evals` and `neatlogs datasets` ([CLI guide](https://docs.neatlogs.com/cli)), and inspect existing evaluation verdicts on a run with MCP `get_trace_evaluations` ([MCP tools](https://docs.neatlogs.com/integrations/mcp-tools#get_trace_evaluations)). For automated A/B tests before shipping a fix, use [Experiments (beta)](https://docs.neatlogs.com/docs/experiments/agent-reference). Humans still own defining the quality rubric and signing in via browser OAuth.

### Start with the decision

Write the decision the results should support before you create the form:

```text
Can we trust refund answers to follow the policy in effect on the request date?
```

Then turn that decision into questions that can be answered from the selected evidence.

| Weak question | Stronger question | Why it is stronger |
| - | - | - |
| Was this good? | Did the final answer apply the policy effective on the request date? | Names the standard and evidence |
| Was retrieval correct? | Did the retrieval span return at least one policy valid on the request date? | Defines the operation and success condition |
| Is the tone okay? | Does the answer explain the denial without blaming the customer? | Describes observable behavior |

Split correctness, tone, citation quality, and task completion when they require different evidence or expertise. One question should represent one judgment.

### Choose the subject

| Evaluate | Use when | What one example contains |
| - | - | - |
| **Trace-level** | Quality depends on the end-to-end interaction | The first message in and the final answer out; one row per trace |
| **Span-level** | You are judging one model, tool, retrieval, or agent step | That step's own input and output; one row per span |

Choose the smallest subject that still contains everything required to answer the question. Evaluating a whole trace to judge a single retrieval result creates extra reviewer work; evaluating one span to judge end-to-end task completion hides necessary context.

### Build the Eval

You need **Project Member** or **Project Admin** access to create an Eval. A **Project Viewer** can answer Evals assigned to them but cannot create one; ask a project admin for access.

1. **Open evals and select create eval.** The **New eval** wizard opens with four steps: **Dataset**, **Evaluators**, **Form**, and **Review**. If you left a setup unfinished, choose **Resume draft** or **Start fresh**.

2. **Dataset, Type: choose what one example is.** Select **Trace-level** or **Span-level**. To reuse a fixed set of cases, select **Saved dataset** instead, choose a dataset version, and continue to the schedule. See [Test a change](https://docs.neatlogs.com/docs/evals/test-a-change#keep-a-fixed-set-of-cases).

3. **Dataset, Schedule: choose when it runs.** Under **How often?**, choose **Just once** or a cadence: **Daily**, **Weekly**, **Biweekly**, or **Monthly**. Then choose **Immediately** or **At a set time**.

   - **Just once** and **Immediately** reviews traces that already exist.
   - **Just once** and **At a set time** collects matching traces from the week before that time, including ones that arrive in the meantime, and sends them to evaluators at that time.
   - A cadence creates a schedule that sends a new batch every interval until you stop it. Starting **Immediately** also sends matching traces from the previous interval right away.

4. **Dataset, Conditions: choose the population and sample size.** Add conditions on fields such as **Workflow**, **Tags**, **Metadata**, **Detections**, **User ID**, **Cost**, or **Latency**. Span-level Evals also offer **Span type** and **Span name**.

   For existing traces, set **Duration** (how far back to search) and **How many to evaluate**: **All matching**, or **Evaluate the most recent** with a count (100 by default). For traces that have not arrived yet, set the **Sampling rate** and, optionally, **Cap total** (one-time) or **Cap per batch** (recurring). Select **Preview samples** to open examples the conditions would select.

5. **Evaluators: choose who answers.** Type a teammate's name or any email address to add people, and attach saved **AI evaluators**. When people are assigned, set the deadline (for Evals that collect future traces, the review window after each send), **Auto-reminders**, and whether to **Send notifications via** **Slack** or **Email**. Auto-reminders currently go out for one-time Evals only. See [Add human and AI reviewers](https://docs.neatlogs.com/docs/evals/choose-reviewers) for reviewers outside your organization.

6. **Form: build the questions.** Add questions yourself, start from **Templates**, or describe what you need in **Ask AI to draft questions…** and select **Generate**. Every evaluator answers every question by default; select a question's evaluator chip (it reads **Everyone**) to choose specific people or AI evaluators in **Assigned evaluators**.

7. **Review: confirm and create.** **Confirm & send** summarizes **Eval details** (a name and an AI-generated description you can edit), **Scope**, **Form**, **Evaluators**, and **Settings**. Select **Create eval**. When setup finishes, Neatlogs opens the new Eval.

![Building the questions of an Eval](https://docs.neatlogs.com/media/evals-form.gif)

*The Eval form turns a general quality concern into questions reviewers can answer against the same evidence.*

### Choose a verdict format

The answer format determines what you can compare later.

| Answer type | Best for | Example |
| - | - | - |
| **Multiple choice** or **Dropdown** | Clear pass/fail or one category | `Valid policy` / `Expired policy` / `Insufficient evidence` |
| **Linear scale** or **Rating** | Ordered quality levels with defined anchors | 1 = contradicts policy; 3 = incomplete; 5 = fully supported |
| **Checkboxes** | Several independent failure modes may apply | Missing citation, wrong version, unsupported exception |
| **Multiple choice grid** or **Checkbox grid** | The same judgment across several rows | One row per policy clause |
| **Short answer** or **Paragraph** | Context and reasoning | Why the case is ambiguous |

New questions are **Required** by default; turn that off for optional reasoning. Prefer a structured verdict plus optional reasoning. Free text alone is difficult to aggregate and calibrate.

### Write reviewer guidance

For every question, specify:

- the evidence the reviewer may use;
- what each answer means;
- how to handle missing information;
- whether partial success passes;
- one positive and one negative example when the boundary is subtle.

> **Note:** Use an explicit `Insufficient evidence` or `Not applicable` option when it is a legitimate outcome. Forcing uncertain cases into pass or fail corrupts the standard you later use to calibrate AI evaluators.

### Test before dispatching

On the **Conditions** step, select **Preview samples** to open traces the conditions would select. On the **Form** step, select **Preview** to read the form as a reviewer will. Check the form against at least three cases:

1. an obvious pass;
2. an obvious failure;
3. a boundary or missing-evidence case.

If two qualified reviewers could reasonably choose different answers, improve the question or rubric before scaling the review.

### Know what gets created

- A **one-time Eval** produces one review batch, listed under **Batches** on the evals page.
- A **recurring Eval** produces a schedule, listed under **Schedules**, and a new batch on each cadence.
- An unfinished setup is kept under **Drafts** so you can resume it.
- Assigned reviewers find their work under **Assigned to me**.
- Reviewer answers remain attached to their subject and question. A batch's **Responses** tab shows one row per trace or span and one column per question.

### Avoid common first-Eval mistakes

| Mistake | Better approach |
| - | - |
| Combining correctness, tone, and completeness in one question | Create one question per independent judgment |
| Selecting only known failures | Include passes, failures, and boundary cases |
| Evaluating a span with a trace-level question | Choose the smallest subject that contains all required evidence |
| Using free text as the only result | Add a structured verdict and optional reasoning |
| Assigning AI before establishing the standard | Start with qualified human examples |
| Forcing missing evidence into Fail | Add an explicit insufficient-evidence outcome |
| Comparing batches with different populations as one trend | Keep filters, sampling, and schedule visible |

### Know when the Eval is ready

Before dispatch, confirm that:

1. every question represents one decision;
2. reviewers can answer from the allowed evidence;
3. verdict boundaries and missing-data behavior are explicit;
4. the selected population represents the decision;
5. at least one pass, failure, and boundary case has been previewed;
6. assignments and review window are realistic.

If two qualified reviewers still need to invent different rules, revise the Eval before scaling it.

### Frequently asked questions

#### Can one Eval use both people and AI evaluators?

Yes. By default every evaluator answers every question, and you can narrow each question to specific people or AI evaluators. Sending the same question to both lets you compare their answers. The exception is a **Code evaluator**, where it is enabled: an Eval that uses one cannot also have people assigned.

#### Should the first Eval use an AI evaluator?

Usually begin with people on a small, representative sample. Once the standard and edge cases are clear, test an AI evaluator against those answers.

#### Can I change a dispatched batch?

Only partly. The Eval's creator can move a deadline with **Change deadline** or end the batch with **Close batch** (**Close eval** on a one-time Eval). The questions and population of a dispatched batch stay as sent, and submitted answers are final. To change the questions or conditions, create a new Eval rather than rewriting completed review history.

#### How large should the first sample be?

Large enough to include obvious passes, failures, and boundary cases, but small enough to review carefully. Coverage matters more than a round number.

### Next step

[Choose human and AI reviewers →](https://docs.neatlogs.com/docs/evals/choose-reviewers)

---

## Review Evals as a human

https://docs.neatlogs.com/docs/evals/human-review

Apply one quality standard consistently, record ambiguity, and produce verdicts that can be compared.

Human review establishes how the written standard applies to real production evidence. The goal is not to answer quickly. It is to make a decision that another qualified reviewer could understand and reproduce.

### Before opening the first item

Confirm:

- what decision the Eval supports;
- whether the subject is a trace or one span;
- which evidence the question allows;
- what each verdict means;
- how to handle missing evidence and exceptions;
- when reasoning is required.

If those rules are unclear, ask the Eval owner before reviewing a large batch.

### Open your assigned work

Open **evals** and select **Assigned to me**, then open the Eval. The review page shows one item at a time, with your progress (submitted items out of the total, plus the due date) and a strip of items marked **Current**, **Submitted**, or **Not answered yet**. Move between items with the previous and next arrows or the Up and Down arrow keys.

If you were invited by email and have no Neatlogs account, open the link in the invitation instead. It goes to a review page for that Eval that needs no sign-in and expires after 7 days.

### Review each subject in the same order

#### 1. Read the question first

Reading the output first can cause you to invent a standard around the case. Start with the question, rubric, and verdict definitions.

#### 2. Confirm the subject

Check whether you are judging the complete run or one operation. Do not penalize a retrieval span for a later model decision, or judge end-to-end success from one tool call.

#### 3. Inspect only the required evidence

Start with the evidence presented with the subject. A trace-level item shows the conversation: the input, the intermediate steps (collapsed until you expand them), and the output. A span-level item shows that step's own input and output, labeled **Arguments** and **Result** for a tool call. When the rubric allows it and the answer requires more context, select **Open trace** to open the full trace in a new tab.

#### 4. Choose the configured verdict

Apply the stated boundary. Do not change the meaning of a rating because the previous item was unusually good or bad.

Questions marked **Required** must be answered before you can submit. Your answers save as a draft automatically (**Draft saved**) until you submit.

#### 5. Add reasoning when it adds value

Explain:

- policy-dependent decisions;
- boundary cases;
- missing or contradictory evidence;
- surprising failures;
- judgments likely to help rubric or AI calibration.

Routine obvious verdicts do not need an essay.

#### 6. Submit

Select **Submit & next** to record the item and move on. On the last item the button reads **Submit**, and **Submit final response?** asks you to confirm. In the app, submitted answers are final.

[Video: human-evaluators.mp4](https://docs.neatlogs.com/human-evaluators.mp4)

*Read the question before the output, then judge only the configured subject with the permitted evidence.*

### Handle ambiguity honestly

| Situation | Response |
| - | - |
| Required evidence is missing | Choose Cannot determine or Insufficient evidence when available |
| The case does not belong to the question | Choose Not applicable when available |
| Two verdicts overlap | Record the ambiguity and contact the Eval owner |
| Policy conflicts with the rubric | Cite the policy and pause rather than inventing a local rule |
| The trace appears incomplete | State what is missing and avoid guessing |

Do not force every case into Pass or Fail when the form provides a more honest outcome.

### Keep the batch comparable

- Apply the same rating anchors throughout.
- Use only the evidence allowed by the rubric.
- Do not infer customer facts that are not present.
- Record recurring rubric defects instead of compensating differently on every item.
- Take a break when fatigue begins changing your threshold.
- Avoid reviewing only failures or only easy items when the batch is intended to represent production.

### Respond to Slack and email notifications

Depending on the Eval's settings, you may be notified by email or by a Slack direct message when work is assigned or a deadline approaches. Choose which of these you receive under **Settings → Account → Notifications** (**Evaluation assignments** and **Evaluation updates**). Eval responses cannot be submitted from Slack, and a Slack reply does not record an answer. Follow the link to the review page and answer there.

### Escalate a rubric problem

Pause and tell the owner when:

- a legitimate outcome has no verdict option;
- the question combines several independent judgments;
- required business context is absent;
- examples contradict the written rule;
- reviewers interpret a rating anchor differently.

Preserve completed responses as historical results. The owner should revise future review rather than silently changing what earlier verdicts meant.

### Finish the batch

Before submitting the last item:

1. check the item strip for anything still marked **Not answered yet**;
2. review any Cannot determine or Not applicable cases;
3. flag rubric defects and repeated failure patterns;
4. confirm that each item shows as **Submitted**;
5. tell the owner if the sample appears systematically incomplete or biased.

### Frequently asked questions

#### Can I change a submitted answer?

Not in the app. Until you submit, you can change answers freely; they are saved as a draft. Once submitted, its answers are final, and hovering the disabled submit button shows **Already submitted**. If a submitted answer is wrong, tell the Eval owner. Guest reviewers using an emailed link can resubmit while the link is valid.

#### Why can I see only some questions?

Questions are assigned per reviewer. You see only the questions the Eval's creator assigned to you.

#### Do I need to inspect every span?

No. Inspect the evidence needed to apply the rubric.

#### What if I disagree with another reviewer?

Compare the evidence and rubric. The disagreement may reveal a missing boundary or example rather than one careless reviewer.

#### What if the form itself is unclear?

Pause and tell the Eval owner. Do not normalize ambiguity through inconsistent answers.

### Next step

[Read and compare Eval results →](https://docs.neatlogs.com/docs/evals/results-and-calibration)

---

## Read results and calibrate evaluators

https://docs.neatlogs.com/docs/evals/results-and-calibration

Interpret Eval results in context, investigate disagreement, and decide how much review can be automated.

An aggregate score is the beginning of analysis, not the conclusion.

Eval results depend on the population, questions, verdict definitions, reviewers, and evidence available. A pass rate can change because behavior improved, because traffic changed, or because the rubric and evaluator changed.

### Read results from individual evidence outward

Open the batch from **Batches** on the evals page. A recurring Eval's schedule page lists its batches; filter them by **In progress**, **Overdue**, or **Closed**. A batch has two tabs:

- **Responses** shows one row per trace or span and one column per question, with a count of answers received. Each cell combines the evaluators assigned to that question. Open a row to see the subject and each evaluator's answer.
- **Report** holds an AI-written summary of what the batch's answers found. Select **Generate report** to create it; generation and report access require the Eval's creator, a project admin, or an organization owner or admin with access to this project.

#### 1. Open representative subjects

Review:

- an obvious pass;
- an obvious failure;
- a boundary case;
- a missing-evidence case;
- any high-impact or surprising verdict.

Confirm that the response applies the rubric to the intended trace or span.

#### 2. Read by question

Per-question results show which standard is moving. A single combined score can hide that correctness improved while completeness or tone declined.

Look for:

- one verdict dominating almost every case;
- unusually high abstention;
- reviewers using rating anchors differently;
- one failure category concentrated in a workflow or release.

#### 3. Compare evaluators

Compare only on shared subjects. Account for incomplete responses and different assignments before interpreting rates.

#### 4. Read trends over comparable batches

Recurring Eval batches are comparable only when the population, sampling, rubric, and evaluator behavior remain sufficiently stable. Record changes to any of them.

Neatlogs does not chart Eval results across batches. To follow a trend, open each batch from the schedule page or export each batch's responses and compare them side by side.

### Understand agreement

Agreement measures whether reviewers return compatible verdicts on the same evidence.

Neatlogs does not calculate agreement for Evals. Export the batch responses (see the FAQ below); each exported row names the evaluator and whether it is a person or an AI evaluator, so you can compute these views on shared subjects.

| View | What it reveals | What it can hide |
| - | - | - |
| **Overall agreement** | Broad consistency | Rare, high-impact errors |
| **Agreement by question** | Weak rubric or evaluator behavior | Slice-specific failures |
| **Agreement by workflow or cohort** | Uneven performance | Small sample uncertainty |
| **False-pass rate** | Failures the AI accepts | Human labeling mistakes |
| **False-fail rate** | Correct cases the AI rejects | Policy ambiguity |
| **Abstention rate** | Evidence sufficiency | Forced guesses when abstention is unavailable |

High agreement is not automatically good. Two reviewers can share the same blind spot.

### Investigate disagreement by case

For each important disagreement, ask:

1. Did both reviewers see the same evidence?
2. Is the question asking one decision?
3. Are verdict boundaries explicit?
4. Is an authoritative policy missing?
5. Did the AI use irrelevant content or ignore missing evidence?
6. Did the human apply an unstated exception?
7. Does the case belong to a slice absent from calibration?

Classify the cause before changing the evaluator.

| Cause | Better response |
| - | - |
| Ambiguous rubric | Clarify the question and add boundary examples |
| Missing evidence | Change the subject or evidence access |
| Inconsistent humans | Adjudicate and retrain reviewers |
| Systematic AI error | Revise prompt, model, schema, or tool access |
| Legitimate exception | Add an explicit verdict or route to a person |
| Out-of-scope subject | Fix population filters |

### Calibrate without overfitting

Use one set of cases to write and tune the evaluator, then test the revision on a held-out set containing normal traffic and difficult examples.

Re-run calibration after:

- changing the rubric or verdict schema;
- changing the AI model or evaluator prompt;
- adding or removing tools;
- changing workflow behavior;
- updating a relevant business policy;
- seeing a new production failure mode.

> **Warning:** Do not tune only on the examples used to define the rubric. Keep held-out cases for the final check.

### Decide when unattended review is justified

Require:

- stable performance on representative subjects;
- acceptable false-pass behavior on high-impact failures;
- honest handling of missing evidence;
- controlled tool and data access;
- repeatable results after changes;
- periodic human sampling;
- a route for exceptions and disputed cases.

Automation can differ by question. A stable formatting check may run unattended while a policy exception remains human-reviewed.

### Turn results into action

A failed verdict is evidence, not a diagnosis.

Open the subject and reviewer reasoning. Search for related failures. When the pattern is actionable, investigate the cause. If the failure becomes a precise repeatable condition, create a detection for ongoing production tracking.

### Frequently asked questions

#### Is aggregate agreement enough?

No. Check important questions, workflows, customer groups, languages, and failure categories separately.

#### Should old verdicts change after a rubric update?

Preserve historical results. Submitted answers cannot be edited, and a dispatched batch keeps the questions it was sent with. Run the revised rubric in a new Eval and compare it with the earlier batches.

#### Can results be exported?

Yes. On a batch's **Responses** tab, open **Export** and choose CSV or JSON. The file contains the current view, including any filters, with one row per answer: subject, evaluator, evaluator kind, question, value, and submission time. Export becomes available once the first response arrives. A generated **Report** can be copied as Markdown with **Copy markdown** or saved with **Save as PDF**. Where the batch list offers **AI report**, it opens the saved report viewer.

Report generation runs asynchronously; you can leave the page and return later. Use **Regenerate** to refresh an existing report. If the permission check cannot load, use its retry control; a temporary loading error is separate from a confirmed denial of access.

#### What if two human reviewers disagree?

Resolve the standard or add adjudication. AI agreement is not an automatic tiebreaker.

#### How often should calibration be repeated?

Repeat it whenever the evaluator, evidence, workflow, or business standard changes, plus periodic checks during stable operation.

### Next step

[Turn a failed Eval into an investigation →](https://docs.neatlogs.com/docs/investigate/investigate-a-failure)

---

## Test a change

https://docs.neatlogs.com/docs/evals/test-a-change

Compare a prompt, model, or workflow candidate against a baseline before exposing it to production traffic.

A useful change test begins with a decision rule, not a candidate that already exists.

Define the behavior you want to improve, the behavior that must not regress, and the operational limits the candidate must respect.

```text title="Decision rule"
Ship when policy-validity improves on known failures,
successful controls remain stable,
and p95 latency increases by less than 10 percent.
```

### Build the test around the failure

Suppose an investigation finds that refund retrieval ignores the request date.

The test should include:

- traces that reproduced the expired-policy failure;
- current-policy cases that already worked;
- requests at the policy boundary;
- missing or malformed dates;
- non-refund cases if shared retrieval code changes;
- ordinary production traffic.

This set tests both improvement and overreach.

### Keep baseline and candidate identifiable

The candidate may be a managed prompt version, model, Playground configuration, or application branch. Preserve the baseline and label both clearly.

Give each variant its own [tag](https://docs.neatlogs.com/sdk/tags), such as `prompt-v2` for the baseline and `prompt-v3` for the candidate, so an Eval condition on **Tags** can select each variant's traces separately.

Record:

- prompt, model, workflow, and release identity;
- input set;
- environment and external dependencies;
- evaluator and rubric versions;
- relevant runtime settings.

Without stable identity, an apparent difference may come from several changes at once.

### Run the comparison as an experiment

To compare a baseline and a candidate of your agent on the same cases, judged the same way, start an experiment from your coding agent: it runs both versions, has a judge grade every case run, and shows the verdict in Neatlogs. See [Experiments (beta)](https://docs.neatlogs.com/docs/experiments). The rest of this page explains how to make any such comparison fair.

### Try prompt and model variants in Playground

**improve** (marked **beta** in the sidebar) has four pages:

- **experiments** runs A/B tests driven by your coding agent. See [Experiments (beta)](https://docs.neatlogs.com/docs/experiments).
- **datasets** stores fixed sets of cases. See [Keep a fixed set of cases](https://docs.neatlogs.com/docs/evals/test-a-change#keep-a-fixed-set-of-cases).
- **prompts** stores managed prompt versions and labels.
- **playground** runs prompt and model variants side by side.

Use Playground for a quick first comparison before you change the application:

1. Open **improve → playground**, or open a saved prompt and select **Open in Playground**.
2. Add one side-by-side panel per variant, give each the same messages and variable values, then run them.
3. Select **Diff** to highlight how each output differs from the first panel's.
4. Select **Save as prompt** on the variant you want to keep. It becomes a version under **prompts**, which your application can fetch through the [managed prompts SDK](https://docs.neatlogs.com/sdk/prompt-templates#managed-prompts).

Playground calls models through your own provider credentials. If the model picker offers no models, add a provider under **Settings → Project → AI Providers** or ask a teammate with **Project Member** or **Project Admin** access to add one (see [Model providers and keys](https://docs.neatlogs.com/docs/workspace/model-providers)). Running Playground and saving or labeling prompts also require **Project Member** or **Project Admin** access. A **Project Viewer** can read prompts and comment on them.

Playground runs a handful of typed inputs. It does not replay a candidate over a set of production traces, and its runs are not recorded as traces, so Evals cannot score them. For the comparison that decides the ship, run the baseline and the candidate through your application.

### Keep a fixed set of cases

A dataset is a saved set of cases that you can reuse for every variant. Open **improve → datasets** and select **Create dataset**. Choose what one case is:

- **Trace:** one complete run, with its input, recorded answer, and context.
- **Span:** one selected step, with that step's own input and output.
- **Session:** one ordered conversation.
- **Import:** cases from a file or pasted JSON. An import always creates a new dataset.

Pick a new dataset or add cases to an existing one, select the data, then review and save. You can also select traces or spans on the **traces** page and choose **Add to dataset**. A capture holds up to 2,000 cases, and an import up to 500 cases or 10 MB.

![Creating a dataset from traces: choose Trace, a new dataset, select the traces, then start the capture](https://docs.neatlogs.com/media/datasets.gif)

Each saved dataset is a numbered version. Open a dataset to read its cases, add an expected outcome to a case, or remove cases. Select **Save all changes** to save the edits as a new version. Earlier versions do not change. Select **Use in eval** to start an Eval on the latest version: on the first step of the wizard, the source is **Saved dataset**.

A dataset holds recorded evidence. Neatlogs does not run your application over it. Run your baseline and candidate on the same inputs yourself, then score both with the same Eval.

### Choose representative evidence

Do not test only the examples that motivated the change.

| Evidence group | Purpose |
| - | - |
| **Known failures** | Confirm the target problem improves |
| **Successful controls** | Protect correct behavior |
| **Boundary cases** | Test policy edges and missing data |
| **Ordinary traffic** | Estimate broader impact |
| **High-risk slices** | Protect important customers, languages, or workflows |

Use the same inputs for baseline and candidate where possible. When non-determinism matters, run enough repetitions to distinguish a stable movement from random variation.

### Apply the same judgment

Use the same calibrated questions and evaluators for both versions. Add another Eval only when the existing rubric cannot measure the intended behavior.

Evals score traces your application has sent to Neatlogs. Create one Eval per variant with identical settings, and use a **Tags** condition to select each variant's traces. Select **Save as template** on the **Form** step of the first Eval, then pick that template from **Templates** in the second, so both variants answer the same questions.

Inspect individual cases before aggregate results. Averages can hide one severe regression or a candidate that improves easy cases only.

### Compare quality and operations together

| Dimension | Baseline | Candidate | Gate |
| - | -: | -: | - |
| Target quality | Record result | Record result | Improve by agreed margin |
| Successful controls | Record result | Record result | No material regression |
| Cost per run | Record result | Record result | Stay within budget |
| p95 latency | Record result | Record result | Stay within limit |
| Errors and tool behavior | Inspect traces | Inspect traces | No new systematic failure |

Open traces where execution changed. A quality improvement caused by skipping a required tool or refusing more requests is not necessarily acceptable.

### Investigate regressions

For every important worsened case, determine whether it is:

- a systematic failure;
- limited to one workflow, cohort, model, or language;
- evaluator noise;
- missing evidence;
- a tradeoff accepted by the decision rule.

Update the candidate or narrow rollout. Do not average away a high-impact regression.

> **Note:** Aggregate improvement can hide serious harm in one slice. Read the cases that worsened and segment results by the dimensions most relevant to the change.

### Make the ship decision

Record:

1. whether each acceptance gate passed;
2. evidence for the decision;
3. unresolved risks;
4. rollout scope;
5. production signals to watch;
6. rollback condition.

Promotion still follows an approval step. For a managed prompt, choosing the **production** label in **prompts** opens **Request approval for production promotion**, and the label moves to the new version only after the approver you pick approves it. Code deployments follow your normal release process.

### Verify after release

Pre-release comparison shows how the candidate behaved on the selected evidence. Production verification tests whether that result holds under real traffic.

Monitor the relevant recurring Eval, detection, cost, latency, errors, and representative traces. If the original behavior returns, set the related incident back to **Open**.

### Frequently asked questions

#### Is Playground a complete experiment system?

No. The **improve** group is in beta, and Playground is a prompt and model test surface for inputs you type. It does not run a candidate over stored traces, split traffic, or record its runs as traces. To compare two versions of your agent on the same cases with a judge, use [Experiments (beta)](https://docs.neatlogs.com/docs/experiments).

#### Are A/B tests available?

Yes, in beta. Open **improve → experiments** to copy the setup prompt into your coding assistant (Claude Code, Codex, or Cursor). The assistant uses `neatlogs-cli` **0.2.3** or later and the `neatlogs-local-testing` skill to run baseline and candidate rounds and show the verdict in Neatlogs. See [Experiments (beta)](https://docs.neatlogs.com/docs/experiments).

#### Are Datasets or Golden Sets required?

Not for an Eval: select the comparison set with Eval conditions instead. An experiment does use a saved dataset of cases, which your coding agent creates or selects. See [Choose cases](https://docs.neatlogs.com/docs/experiments/cases) in Experiments (beta).

#### Can imported and native traces be compared?

Yes, when the required fields and subject semantics are comparable.

#### What if quality improves but cost doubles?

Apply the decision rule. If cost is a constraint, the candidate does not pass without an accepted tradeoff or another iteration.

#### Should a test use only failed traces?

No. Include successful controls and ordinary traffic to expose overfitting and regressions.

### Next step

[Verify the change in production →](https://docs.neatlogs.com/docs/incidents/verify-a-fix)

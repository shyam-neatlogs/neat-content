## Investigations, fix briefs, and verification

https://docs.neatlogs.com/docs/core-concepts/investigations-fixes-verification

Learn how Neatlogs turns a reported failure into a cited explanation, reviewed handoff, and measurable production check.

An investigation, a fix brief, and verification answer three different questions:

| Stage | Question |
| - | - |
| **Investigation** | What cause and action are supported by the available evidence? |
| **Fix brief** | What should an implementer change, preserve, and test? |
| **Verification** | Did the change improve the intended behavior without a nearby regression? |

Keeping these stages separate prevents a plausible explanation from silently becoming an approved code change. It also prevents a merged change from being mistaken for a verified improvement.

### Follow one failure from report to verification

Suppose a refund assistant cites an expired policy.

1. A teammate opens the affected trace and identifies the incorrect sentence.
2. They state the expected behavior: use the policy active on the date of the request.
3. An investigation reads the failed run and searches for useful comparison evidence.
4. It finds that successful runs include the request date in retrieval, while failed runs omit it.
5. The report cites that divergence and recommends passing the date into the retrieval filter.
6. A person checks the evidence and sends a focused brief through the team's normal implementation workflow, for example with **Fix in** or **Push to** on the incident.
7. The original failure and nearby valid cases are tested.
8. New production traces are monitored for the same detection or failed Eval.

Each stage narrows uncertainty, but no stage makes the next one automatic.

### What starts an investigation

An investigation always anchors on evidence Neatlogs can read: one or more traces, or an incident that groups them. You start one by:

- selecting **Investigate further** on an incident;
- asking Neat AI to investigate a run or an incident in **investigate**, or through **Ask neat AI** on a trace.

A detection match, a failed Eval, a customer or teammate report, or a production search result is a good reason to start. Point the investigation at the affected runs, or at the incident that groups them.

Start with the observed problem and expected behavior. “The answer used a policy that had expired before the request date” gives the investigation something testable. “The agent is bad at refunds” is too broad to support a focused cause.

Add business context that changes how evidence should be interpreted, such as the applicable policy, customer impact, known constraints, or a previous team decision.

### What an investigation can read

The investigation begins with scoped evidence available in Neatlogs:

- the anchor traces and their spans, including prompts, outputs, tool calls, and retrieval;
- similar runs, and the workflow's error, latency, and token metrics compared with the previous 7 days;
- detection matches and Eval results for those runs;
- user feedback signals and earlier incidents in the project;
- read-only data from apps you have connected, such as the repository file behind a failing step.

Project, environment, workflow, customer, and time-range boundaries affect what comparisons are valid. Broad access can add noise, while a scope that is too narrow can hide the useful contrast.

> **Note:** An investigation cannot recover evidence that was never captured or imported. Missing prompts, tool results, parent relationships, policies, or external context should reduce confidence or lead to a focused question.

### Compare failed and successful behavior

A failed run shows where the symptom occurred. A successful comparison helps distinguish a likely cause from a fact that appears in every run.

```text
Failed run
request date → retrieval without date filter → expired policy → wrong answer

Successful run
request date → retrieval with date filter → current policy → correct answer
                               ↑
                 earliest supported divergence
```

Useful comparison dimensions include:

- input and customer context;
- workflow, prompt, and model version;
- retrieved documents and ranking;
- tool arguments, results, retries, and errors;
- span order and missing steps;
- environment and deployment timing;
- final output and Eval verdicts.

The earliest meaningful divergence is often more useful than the last visible error. A wrong final answer may have started with missing context several spans earlier.

Correlation is not enough. If all successful and failed runs use the same prompt version, that version does not explain the difference on its own.

### When a person must supply context

An investigation runs in the background and does not stop to ask questions. It works from the evidence it can read and reports its confidence. In chat, Neat AI asks one short question first only when it cannot tell what to investigate.

Some facts only your team knows, and they can change the conclusion:

- Which policy applied on the request date?
- Was the tool allowed to retry in this workflow?
- Is this customer-specific behavior expected?
- Which of two conflicting outputs is authoritative?

Supply the narrowest useful context or a source. Include it when you ask for the investigation in chat, or after a report, select **Give feedback** on the incident to open the report chat, where you can correct the report or run the investigation again. Missing context should lower confidence, not invite a guess.

### Possible investigation outcomes

Not every investigation ends with a confident root cause.

| Outcome | Meaning | Appropriate next action |
| - | - | - |
| Reported cause | The evidence supports a cause and scoped recommendation, and the incident moves to the **Investigated** tab | Review the report and prepare a handoff |
| **No cause found** | The evidence was inspected but does not support one cause | Add evidence, narrow the problem, or monitor recurrence |
| **Investigation failed** | The investigation timed out, encountered an error, or completed only part of the work | Preserve completed evidence and rerun when the blocker is resolved |
| **Duplicate** | The evidence describes an incident that is already open, so the investigation is linked there instead of creating a new incident | Continue the work on the existing incident |

Each run appears on the incident's **Investigations** tab, numbered when there is more than one. **No cause found** is a valid result. It is different from an investigation that was never run and safer than an unsupported explanation.

### What the report should contain

A Neatlogs investigation report has these parts. You can edit the report on the incident, and edits are recorded on the **Activity** tab.

#### Root cause

A concise statement of the earliest supported cause, at the level where a change can be considered.

#### Evidence & reasoning

Citations to traces, spans, results, or connected sources, plus the reasoning that links those facts to the conclusion.

#### Confidence

A score with the factors behind it, such as evidence strength, pattern consistency, and detection alignment. Read it alongside what evidence is missing and which alternative explanations remain plausible.

#### Recommended action

A bounded direction that addresses the supported cause: ordered steps, how to verify the fix worked, what could go wrong, and how to roll back. It should identify relevant constraints and avoid expanding into unrelated cleanup.

A report should let a reviewer move from each claim to its evidence. A detailed paragraph without inspectable grounding is not a strong investigation.

### Review before handoff

The reviewer should:

1. Confirm that the reported problem and expected behavior are correct.
2. Open the strongest citations.
3. Check that comparisons use similar workflows, environments, and time periods.
4. Look for alternative explanations the report may have missed.
5. Confirm that the recommended action addresses the supported cause.
6. Check that the verification plan can fail, not merely confirm the recommendation.

Correct the context or reasoning when needed. Rerun the investigation if new evidence could materially change the conclusion.

### What belongs in a fix brief

A fix brief is the focused handoff from investigation to implementation. It should contain enough context to make the intended change unambiguous without copying the full investigation transcript.

| Include | Purpose |
| - | - |
| Problem and impact | Explain why the work matters |
| Expected behavior | Define the desired outcome |
| Supported root cause | Connect the task to evidence |
| Relevant source or workflow area | Bound where to investigate in code |
| Recommended action | State the intended direction without inventing implementation details |
| Constraints and non-goals | Protect behavior that should remain unchanged |
| Acceptance cases | Make completion testable |
| Evidence links | Let the implementer verify assumptions |

In the product, this material is the incident's **Recommended action** and the context Neatlogs sends with a handoff, rather than a separate object named “fix brief.”

### What happens before anything changes

An investigation does not edit code. Tracking or resolving an incident does not deploy a fix.

A person chooses whether to proceed and picks a destination on the incident:

- **Fix in** opens the work in a coding tool such as Cursor, Codex, or Claude Code, or sends it to a Cursor cloud agent.
- **Push to** creates a Linear or Jira ticket in a connected workspace.
- **Copy context** copies the incident's context to paste anywhere.

**Fix in** and **Push to** appear once an investigation has produced a report.

Repository permissions, branch protections, code review, CI, deployment approvals, and rollback remain part of the team's normal controls.

The destination confirms that a handoff was received. It does not prove the resulting implementation is correct.

### Verification starts before implementation

Write the verification plan while the failure is still understood. A plan created only after the change can easily be shaped to whatever the implementation already does.

Use three layers:

#### 1. Reproduce the known failure

Run the exact affected cases or the closest reproducible equivalents. The previously wrong behavior should now meet the expected standard.

#### 2. Protect nearby behavior

Test successful and boundary cases that should remain unchanged. For the refund example, check current policies, missing request dates, ineligible items, and tool failures.

#### 3. Watch production evidence

Apply the relevant Evals, monitor the original detection or failure pattern, and inspect new traces after release. Compare like periods and account for traffic changes. Neatlogs has no verified status: when the evidence is sufficient, mark the incident **Resolved**.

| Stage | Exit condition |
| - | - |
| Investigation | The conclusion and uncertainty are supported by inspectable evidence |
| Handoff | The action, constraints, and acceptance cases are clear |
| Pre-release check | Known failures pass and nearby controls remain stable |
| Production verification | New evidence supports the improvement over a meaningful period |

### When to reopen an incident

Reopen or continue the incident when:

- the same failure returns;
- the detection or failed Eval rises again;
- the implementation passed tests but production behavior did not improve;
- a nearby regression appears;
- new evidence invalidates the original root cause.

Do not rely on a resolved incident reopening on its own. Change its status back to **Open** from the **Status** menu. Recurrence is useful evidence: keep it on the original incident when it represents the same underlying problem, and track a separate incident when the cause or impact differs.

### Frequently asked questions

#### Is an investigation report a guarantee?

No. It is a cited analysis based on available evidence. Review it more carefully when evidence is sparse, contradictory, or high impact.

#### Does tracking or resolving an incident change code?

No. A handoff through **Fix in** or **Push to** is a separate action, followed by the team's normal implementation and review process.

#### Can I add evidence after an investigation completes?

Yes. Use **Give feedback** to add context in the report chat, or select **Investigate further** to run a new investigation. Each run is kept on the **Investigations** tab, so you can compare the revised conclusion with the earlier one.

#### What if no clear cause is found?

Preserve the evidence and uncertainty. Add the missing context, wait for recurrence, improve instrumentation, or narrow the question before trying again.

#### Is verification automatic?

No. Neatlogs can collect signals and run configured Evals, and each report includes verification steps, but nothing marks a fix as verified. Your team decides which cases, duration, and production evidence are sufficient, then resolves the incident.

### Next step

[Investigate a failure →](https://docs.neatlogs.com/docs/investigate/investigate-a-failure)

---

## Incidents

https://docs.neatlogs.com/docs/incidents

Turn repeated production agent failures into evidence-backed incidents, then resolve them with humans and coding agents.

**Incidents** are the front door to production reliability in neatlogs. Instead of scrolling through thousands of raw traces or noisy alerts, your team works from evidence-backed incidents that bundle the problem brief, affected runs, investigation history, connected detections, and next actions in one place.

- [Review and resolve incidents](https://docs.neatlogs.com/docs/incidents/review-incidents): Use board views, tabs, stacked detail sections, compact rail comments, and the sweep card.
- [Hand off a fix](https://docs.neatlogs.com/docs/incidents/hand-off-a-fix): Send full incident context to Cursor, Claude Code, Codex, Linear, or Jira.
- [Verify a fix](https://docs.neatlogs.com/docs/incidents/verify-a-fix): Test the change with Experiments before release, then confirm recovery in production.
- [Reference for coding agents](https://docs.neatlogs.com/docs/incidents/agent-reference): MCP triage\_\* tools, neatlogs CLI commands, auth scopes, and human approval boundaries.

### How Incidents work

1. **Detect and group.** Production traces, detections, alerts, and teammate flags surface a supported problem on the **Incidents** board.
2. **Read from evidence outward.** Open the incident to inspect the **Overview** (**What's happening**, **Example**, **Root cause**, **Suggested fix**, and the **Impact** chart), **Evidence**, **Investigations**, and **Activity** tabs alongside the compact side rail.
3. **Hand off the fix.** Use **Copy context** or **Fix in** to pass the full incident context into your coding agent (or push a tracking ticket to Linear or Jira).
4. **Prove before shipping, then close.** Compare the candidate fix against your baseline with [Experiments (beta)](https://docs.neatlogs.com/docs/experiments), ship it, watch production traces recover, and close the incident.

![Opening an incident from the Incidents board, inspecting failure impact and trace evidence, and opening coding-agent handoff options](https://docs.neatlogs.com/media/incidents-walkthrough.gif)

### Humans vs. coding agents: who owns what

Incidents are designed so humans make product and release decisions while coding agents handle evidence inspection and code fixes via MCP and CLI.

| Task | Human in neatlogs UI | Coding agent via MCP / CLI | Gap & handoff owner |
| - | - | - | - |
| **Discover & prioritize** | Reviews the **Review band** and **All / New / Changed** tabs; filters by workflow/status; sets priority and assigns an owner. | Lists incidents (`triage_list`) and reads full reports (`triage_get`, `triage_get_investigation`, `triage_list_steps`). | **Human** decides which incident deserves engineering work. |
| **Inspect underlying traces** | Opens cited traces and spans from the stacked evidence section. | Calls `search_traces` and `get_trace_context` (MCP) or `neatlogs traces get` (CLI) to inspect exact inputs, tool calls, and errors. | **Agent** pulls raw span evidence; **Human** validates expected business behavior when specs are ambiguous. |
| **Implement a fix** | Selects **Copy context**, **Fix in** (local IDE or Cursor Cloud Agent), or **Push to** Linear/Jira. | Reads the incident brief, reproduces the failing trace locally, implements the code or prompt change, and opens a PR. | **Human** reviews and merges the PR (and approves GitHub PR write permissions). |
| **Pre-release check** | Sets the decision rule and signs into `neatlogs-cli` for Experiments. | Runs an A/B comparison on the failing cases and controls using [Experiments (beta)](https://docs.neatlogs.com/docs/experiments). | **Human** reads the verdict (**B wins** vs **Keep A**) and decides to ship. |
| **Update status & close** | Closes the incident from the header once post-deploy production traces confirm recovery. | Can publish external incidents (`neatlogs incidents publish`) or update draft/status fields (`triage_update_status`, `triage_accept`, `triage_dismiss`) when permitted. | **Human** owns final incident closure after production verification. |

### Next step

- Working in the dashboard? Open [Review and resolve incidents](https://docs.neatlogs.com/docs/incidents/review-incidents).
- Driving from Claude Code, Codex, or Cursor? Open [Reference for coding agents](https://docs.neatlogs.com/docs/incidents/agent-reference).

---

## Reference for coding agents

https://docs.neatlogs.com/docs/incidents/agent-reference

Exact MCP tools, CLI commands, and human-agent handoff rules for working with neatlogs Incidents.

Coding agents (Claude Code, Codex, Cursor, and MCP-compatible assistants) can read incidents, inspect cited traces, propose fixes, and record updates using the [neatlogs MCP server](https://docs.neatlogs.com/integrations/mcp) and standalone [neatlogs CLI](https://docs.neatlogs.com/cli).

### Which interface to use

| Goal | Recommended interface | Auth required |
| - | - | - |
| Read open incidents, investigation steps, and cited traces from your editor | **MCP server** (`triage_*` and `search_traces` / `get_trace_context` tools) | User OAuth or project-scoped Bearer token ([MCP setup](https://docs.neatlogs.com/integrations/mcp)) |
| Publish an incident or review from CI, automation, or an external watcher | **CLI (`neatlogs-cli` 0.2.3+)** or Public API | Scoped OAuth profile or service-account token ([CLI guide](https://docs.neatlogs.com/cli)) |
| Test a proposed fix before opening or merging a PR | **Experiments (beta)** via `neatlogs experiments` + `neatlogs-local-testing` skill | Human OAuth sign-in with 7 scopes ([Experiments agent reference](https://docs.neatlogs.com/docs/experiments/agent-reference)) |

### MCP tools for Incidents

Connect the [neatlogs MCP server](https://docs.neatlogs.com/integrations/mcp) so your agent can inspect and update incidents directly. Tool names keep their stable `triage_*` identifiers; see [MCP tools reference](https://docs.neatlogs.com/integrations/mcp-tools#incident-fix-tools) for full parameter schemas.

| MCP tool | Purpose | Write / approval boundary |
| - | - | - |
| `triage_list` | List incidents in the project with status and filter options | Read-only |
| `triage_get` | Fetch one incident's brief, metadata, linked traces, and recommended fix | Read-only |
| `triage_get_investigation` | Read the full investigation report and reasoning for an incident | Read-only |
| `triage_list_steps` | Inspect individual investigation steps and evidence references | Read-only |
| `triage_list_versions` / `triage_get_version` | Compare earlier investigation or report versions | Read-only |
| `search_traces` / `get_trace_context` | Pull the underlying failing traces and span trees cited by the incident | Read-only |
| `triage_update` | Edit incident content or metadata when refining a fix brief | Requires write access; keep cited evidence intact |
| `triage_accept` / `triage_dismiss` | Accept a candidate incident onto the board or dismiss a false positive | Confirm with a human unless operating under an explicit triage policy |
| `triage_update_status` | Move an incident status (for example `open`, `in_progress`, `resolved`) | **Ask a human before marking `resolved`** until production traces verify the fix |
| `triage_restore_version` | Restore an earlier report version | Confirm with a human before reverting teammate edits |

### CLI commands for Incidents and trace evidence

Install `neatlogs-cli` **0.2.3** or later (`npm install --global neatlogs-cli`) and select your host, profile, and project ([CLI quickstart](https://docs.neatlogs.com/cli)):

```bash
# Inspect traces cited by an incident
neatlogs --host "$NEATLOGS_CLI_HOST" --profile "$NEATLOGS_CLI_PROFILE" \
  --credential-source profile --project "$NEATLOGS_CLI_PROJECT" \
  traces get '<trace-id>' --json

# Read spans for a failing run
neatlogs --host "$NEATLOGS_CLI_HOST" --profile "$NEATLOGS_CLI_PROFILE" \
  --credential-source profile --project "$NEATLOGS_CLI_PROJECT" \
  traces spans list '<trace-id>' --limit 25 --json

# Publish an external incident snapshot or review (automation / integrations)
neatlogs incidents publish --help
neatlogs incidents publish-review --help
```

See [incident commands](https://docs.neatlogs.com/cli/commands/incidents) and [trace commands](https://docs.neatlogs.com/cli/commands/traces) for full options and exit codes.

### Recommended agent workflow: incident to verified fix

1. **Read the incident first.** Call `triage_get` and `triage_get_investigation` (or ask the user to paste **Copy context** from the incident header). Never fix from a title alone.
2. **Verify the raw evidence.** Call `get_trace_context` on at least one cited trace to confirm the exact failing input, tool call, or model response.
3. **Check ambiguity before coding.** If the expected behavior is a product or policy call not stated in the codebase, stop and ask a human before editing code.
4. **Implement and test with Experiments.** Make the focused fix, then run an A/B comparison on the failing cases plus passing controls using [Experiments (beta)](https://docs.neatlogs.com/docs/experiments/agent-reference).
5. **Hand back for review and closure.** Share the PR diff, experiment verdict, and verification plan. Leave the incident open until a human confirms recovery in production.

### Human-agent gap checklist

Stop and hand control to a human whenever:

- **Credentials or OAuth consent are missing:** only an SDK `NEATLOGS_API_KEY` is present (it cannot read Public API or MCP incidents), or `neatlogs auth login` needs browser approval.
- **Business expectations are unclear:** traces show what happened, but only a human knows whether a policy, refusal, or tone change is desirable.
- **Production changes or closures are required:** merging PRs, promoting managed prompts to `production`, approving drafted detections, or closing an incident.

---

## Review and hand off a fix

https://docs.neatlogs.com/docs/incidents/hand-off-a-fix

Challenge an investigation, prepare a focused implementation brief, and send it through an approved destination.

The goal of review is not to approve a polished report. It is to decide whether the evidence supports a specific change and whether an implementer could verify that change without repeating the investigation.

You review and hand off from the incident's detail view: open **incidents** in the sidebar and select the incident row. **Overview** holds the impact chart, **What's happening**, **Example**, **Root cause**, and **Suggested fix**; **Evidence** holds the full cited traces and source records; **Investigations** lists every investigation run and report; **Activity** records edits, status changes, and handoffs; and the compact right rail keeps status, detections, and discussion comments beside the report.

For coding agents pulling incidents programmatically via MCP (`triage_get`, `triage_get_investigation`, `get_trace_context`) or CLI, see [Reference for coding agents](https://docs.neatlogs.com/docs/incidents/agent-reference).

### Follow one report through review

Suppose the investigation says:

> Refund answers cite expired policies because the retrieval call does not receive the request date.

Before handing off work, the reviewer opens the failed and successful trace citations, confirms the earliest divergence, checks that the recommendation addresses it, and verifies that nearby behavior is protected.

The review can end in three ways:

| Decision | Use when |
| - | - |
| **Ready to hand off** | Cause, scope, action, and verification are supported |
| **Needs revision** | The incident is real, but evidence or the proposed action is incomplete |
| **Do not proceed** | Evidence does not support the conclusion or the work is not actionable |

Record the decision and its reason in a comment on the incident. When the work is not actionable at all, close or archive the incident from the header action on the latest review snapshot (or under `?manage=1` status controls for standalone draft/archive routes). Closed incidents remain available under **Closed** (`/incidents/archive`) on the **Incidents** toolbar. Changing status can require the **Project Member** role; viewers should ask a project member or admin.

### Review the report in five passes

#### 1. Confirm the problem

Check that the report describes the same observed failure and expected behavior as the incident. A technically interesting explanation is irrelevant if it addresses a different symptom.

#### 2. Open the strongest evidence

Follow citations to traces, spans, detection matches, Eval responses, comments, and connected sources. Confirm:

- the evidence belongs to the intended project, workflow, and period;
- the quoted content appears in the cited object;
- failed and successful runs are comparable;
- missing or contradictory evidence is acknowledged.

#### 3. Challenge the root cause

Ask whether the cause explains the earliest meaningful divergence rather than restating the outcome.

| Weak conclusion | Stronger conclusion |
| - | - |
| The assistant gave the wrong refund answer | The retrieval step returned an expired policy because request date was missing from its filter |
| The model hallucinated | The prompt lacked the tool result containing the account status |
| The tool is unreliable | The workflow retried after a business-level failure encoded in a successful HTTP response |

Add counterexamples or authoritative business context when they could change the conclusion. Select overview sections or use **Comments** in the right rail to record feedback alongside the report. To ask the AI to revise sections or rerun analysis, open **Investigate** in the header or bottom action bar (or **Edit** / **Give feedback** inside full investigation runs). Report edits are recorded on the **Activity** tab.

#### 4. Check the recommended action

The action should:

- address the supported cause;
- state intended behavior;
- identify important constraints;
- avoid unrelated cleanup;
- leave implementation details open when the evidence does not determine them.

Reject a technically plausible recommendation when it does not solve the demonstrated failure.

#### 5. Test the verification plan

A plan is useful only if it could reveal that the fix failed.

Require:

- the original failing cases;
- successful controls that must remain unchanged;
- important boundary cases;
- relevant Eval questions or deterministic checks;
- cost, latency, and error limits when affected;
- a production signal and monitoring window;
- a condition for reopening the incident.

### Prepare the focused handoff

The handoff should contain the smallest complete implementation context. The report's **Root cause**, **Suggested fix**, impact summary, cited traces, connected detections, and discussion comments are packaged automatically by **Copy context** and **Fix in**.

```text title="Focused fix brief"
Problem: Refund answers can cite a retired policy.
Impact: Customers may receive an option support cannot honor.
Cause: request_date is omitted from the policy retrieval filter.
Evidence: Linked failed traces and successful control runs.
Intended change: Filter policy versions by request date.
Controls: Preserve current-policy and non-refund retrieval behavior.
Verify: Rerun linked failures and the policy-validity Eval.
Operational limits: No material latency increase.
```

Include evidence links rather than copying large payloads. Exclude secrets and irrelevant investigation transcript.

### Choose and confirm the destination

The hand-off controls sit at the bottom of the incident. **Fix in** and **Push to** appear once an investigation has written a report for the incident.

| Control | What it does | Setup |
| - | - | - |
| **Fix in** (with the coding agent's icon) | Opens your last-used coding agent, Cursor by default, with the fix prompt ready to submit | None; the agent must be installed or signed in |
| **Open in** (arrow next to **Fix in**) | Choose another agent: **Cursor**, **Codex**, **Claude Code**, **Windsurf**, **GitHub Copilot**, **Lovable**, **Replit**, **Conductor**, **Devin**, or **Warp**. **OpenCode** is marked **Coming soon** | Same as above |
| **Cloud Agent** → **Cursor** (arrow next to **Fix in**) | Opens **Send to Cursor Background Agent**, which runs the fix in Cursor's cloud and opens a pull request. **Claude Code** and **Codex** appear in the menu but are marked **Coming soon** | Connect your own Cursor API key under **Settings → Account → Coding agents** |
| **Push to** (Linear or Jira) | Creates a ticket with the root cause, evidence, recommended fix, linked traces, and a link back to Neatlogs | Connect your own Linear or Jira account under **Settings → Organization → Integrations**. See [Create tickets and close the loop](https://docs.neatlogs.com/docs/collaboration/tickets-and-resolution) |
| **Copy context** | Copies the incident's context to the clipboard for any other workflow | None |

An **Open in** agent receives the prompt prefilled; nothing runs until you submit it there. If the agent cannot accept a prompt through a link, neatlogs copies it to your clipboard instead.

To dispatch a cloud run:

1. Select the arrow next to **Fix in**, then **Cursor** under **Cloud Agent**.
2. In **Send to Cursor Background Agent**, choose the **Repository** explicitly. It is prefilled from the project's repository when one is set, and lists only repositories your Cursor account can access.
3. Optionally set a **Base ref** and a **Model**.
4. Review **Instructions**. They are prefilled from the report; edit them to match the focused brief.
5. Select **Dispatch**.

Dispatching and pushing are available to anyone with access to the incident who has connected their own account. For run details, see [Long-running agent sessions](https://docs.neatlogs.com/guides/long-running-sessions).

After sending:

1. confirm the task, agent run, or ticket exists;
2. verify the destination repository, team, or project is correct;
3. check that evidence and verification criteria survived;
4. check the incident's **Activity** tab, which records **Coding task requested** for a cloud run and **Sent to Linear** or **Sent to Jira** with the ticket identifier;
5. incidents have no assignee field, so add a comment on the incident that @mentions the person who owns the work and includes any external link.

[Video: triage-from-investigate.mp4](https://docs.neatlogs.com/triage-from-investigate.mp4)

*Move from investigation to tracked work without losing the evidence or expected behavior.*

> **Warning:** Dispatch is not approval to merge or deploy. Repository protections, review, tests, and release controls still apply.

Handing off work does not change the incident's status. Once the coding agent drafts a fix, test it with [Experiments (beta)](https://docs.neatlogs.com/docs/experiments) before merging, then keep the incident open until someone marks it closed or resolved after [verification](https://docs.neatlogs.com/docs/incidents/verify-a-fix).

### Frequently asked questions

#### Does tracking an investigation result as an incident dispatch it?

No. **Track as issue** adds the result to **Incidents**. Handing off the fix is a separate action.

#### Can neatlogs choose a repository automatically?

The cloud-agent dialog prefills the project's repository when one is set, but you confirm the **Repository** before dispatching. Do not rely on an inferred target.

#### What if no destination is configured?

Use **Copy context** and paste it into your normal workflow, or connect the destination yourself: Cursor under **Settings → Account → Coding agents**, Linear or Jira under **Settings → Organization → Integrations**. These connections belong to the person who connects them, so each teammate who hands off work connects their own account.

#### Can I edit the brief before sending it?

Yes. Edit **Instructions** in the Cursor dialog, or the title and description in the Linear or Jira dialog. To change the report itself, edit it from the **Investigations** tab or use **Give feedback**.

#### What if I disagree with the investigation?

Do not dispatch it. Add the contradictory evidence as a comment, then use **Give feedback** to revise the report or **Investigate further** to run again.

### Next step

[Verify the implemented change →](https://docs.neatlogs.com/docs/incidents/verify-a-fix)

---

## Review and resolve incidents

https://docs.neatlogs.com/docs/incidents/review-incidents

Triage evidence-backed problems, inspect investigations, and move verified work toward resolution.

Incidents bring together a production problem, the evidence behind it, investigation history, and the work needed to resolve it. Use them when a finding deserves an owner and a follow-up, not for every unusual trace or detection match.

For programmatic access from Claude Code, Codex, or Cursor via MCP (`triage_*`, `search_traces`, `get_trace_context`) or `neatlogs-cli`, see [Reference for coding agents](https://docs.neatlogs.com/docs/incidents/agent-reference).

### Start from the Incidents board

Open **incidents** in the sidebar to see the latest automated review sweep and your active incidents:

- **Review band:** Shows the status and timestamp of the latest review sweep, highlights what is **New** or **Changed**, opens the review details panel (recent activity entries across runs), and lets you switch to an earlier review snapshot.
- **Segmented tabs:** Switch between **All**, **New**, and **Changed** to focus on freshly surfaced or updated incidents from the latest sweep.
- **Filters & display:** Narrow the list with **Search**, filter chips for **Workflow** and **Status** (**Noticed**, **Confirmed**, **Investigated**), and **Display preferences**.
- **Toolbar actions:** Use **Refresh incidents** to load the latest review, **Open incident drafts** (`/incidents/drafts`) for unpublished drafts, and **Closed** (`/incidents/archive`) for resolved and archived incidents.

![Reviewing prioritized incidents, inspecting daily failure impact and cited trace evidence, and opening Fix in handoff options](https://docs.neatlogs.com/media/incidents-walkthrough.gif)

On a new project, the board can be empty while neatlogs waits for enough telemetry or a completed review to identify a supported problem. Confirm that traces are arriving before treating an empty board as proof that production is healthy.

### Read an incident from evidence outward

Select any row on the board to open the incident detail view alongside a compact right rail:

#### Overview, Evidence, Investigations, and Activity tabs

| Tab | What it shows |
| - | - |
| **Overview** | Stacked problem brief with the **Impact** chart (select any day bar to inspect failing runs), **What's happening**, **Example**, **Root cause**, **Suggested fix**, and **A question for you** when clarification is needed |
| **Evidence** | Cited failing traces, spans, detection matches, conversations, alerts, and coverage notes stacked in full |
| **Investigations** | Latest and earlier investigation runs (queued, running, completed, or failed) so you can compare versions as new evidence arrives |
| **Activity** | Timeline of report edits, coding tasks, ticket exports, and status changes |

Treat generated summaries as navigation: follow citations directly to the underlying traces and spans in **Evidence**. Missing or unavailable content reduces confidence rather than silently confirming a cause. If an automated incident publication or run fails (or runs out of AI credits), neatlogs surfaces an explicit error state so you can retry after resolving the cause.

#### Compact right rail and comments

The compact side rail keeps priority, stage, workflow, failing runs, connected detections, and discussion **Comments** visible while you scroll through the tabs. Use comments in the rail to record owners, verification windows, and decisions right beside the report, or comment inline on a specific section of the overview.

### Choose the next action

The **Incident actions** bar at the bottom of the detail view provides:

| Action | What it does |
| - | - |
| **Fix in** | Opens the selected coding agent (or dispatches **Cloud Agent → Cursor**) with the full incident context once a fix brief is ready |
| **Copy context** | Copies a structured, evidence-backed Markdown brief covering impact, root cause, recommended fix, detections, activity, and discussion comments |
| **Investigate** | Opens the shared investigate composer to ask follow-up questions, challenge a claim, rewrite sections, or run another investigation |
| **Push to** | Creates a ticket in Linear or Jira using your connected account |

Check the required integration, destination, and permissions before sending. Copying context is useful when no direct destination is configured, and preserves the incident link so teammates or agents can inspect the source evidence.

### Close, verify, or reopen an incident

When a candidate fix is ready, test it before release with [Experiments (beta)](https://docs.neatlogs.com/docs/experiments), deploy through your normal engineering workflow, and watch new production traces confirm recovery. On the latest review snapshot, close resolved incidents directly from the incident header; closed and archived incidents remain accessible under **Closed** (`/incidents/archive`) if the symptom returns and needs to be reopened.

### Follow monitoring connected to an incident

An investigation can propose or connect detections that watch for the same behavior in future traces. The incident's right rail shows connected detections and their current status.

Before relying on one:

1. open the detection and confirm its scope;
2. review representative matches and non-matches;
3. check whether it is active;
4. define the traffic or time window required to verify recovery.

The presence of a detection does not prove the incident is resolved. Resolution needs post-change evidence showing that the original behavior stopped or returned to an accepted baseline without introducing another regression.

### Keep incident and external issue roles clear

The neatlogs incident is the evidence and investigation record. A Linear or Jira ticket is the implementation and coordination record. Link them instead of copying an uncited summary and letting the two histories drift apart.

### Frequently asked questions

#### Does every detection match become an incident?

No. A match says that a rule fired. An incident says the team or automated incident workflow found a problem worth tracking.

#### Why did an incident appear automatically?

Eligible projects can be enrolled in automatic incident monitoring once enough finalized traces have arrived. Enrollment and evidence preparation run in the background; the setup state can still be collecting or enrolling before incidents appear. neatlogs evaluates supported production evidence and surfaces a candidate when it has enough signal. Review the cited evidence before accepting its conclusion.

#### Why can I not see an external handoff action?

Check the project integration, repository or workspace destination, and your permissions. A personal conversational tool connection is not necessarily the same connection used for incident dispatch.

#### When should I close or resolve an incident?

Close it from the incident header (on the latest review snapshot) after the change is deployed and the agreed verification window confirms recovery. If evidence is still accumulating, keep it open and record the verification window in a comment.

### Next step

[Review and hand off a fix →](https://docs.neatlogs.com/docs/incidents/hand-off-a-fix)

---

## Verify a fix

https://docs.neatlogs.com/docs/incidents/verify-a-fix

Reproduce the known failure, protect nearby behavior, and confirm the change in production.

A merged change is not yet a verified fix.

Verification tests the investigation's prediction: if the reported cause and implemented change were correct, the affected behavior should improve while important controls, cost, latency, and error behavior remain acceptable.

neatlogs supplies the evidence for that test (traces, [Experiments (beta)](https://docs.neatlogs.com/docs/experiments), Evals, detections, and analytics), but it does not mark a fix as verified for you. Your coding agent can run the pre-release A/B comparison via `neatlogs experiments` (see [Experiments guide](https://docs.neatlogs.com/docs/experiments)), while a human verifies recovery in production, records the decision on the incident, and closes it.

### Define the acceptance gate first

Write the decision rule before running the candidate. This prevents the result from being judged against whatever happened to improve. Start from the **Verification** steps in the report's **Recommended action**, then tighten them.

```text title="Verification gate"
Ship when:
1. all reproducible expired-policy failures pass;
2. current-policy and ineligible-item controls do not regress;
3. the policy-validity Eval improves;
4. p95 latency stays within the agreed limit;
5. the original production signal remains at baseline after rollout.
```

| Evidence set | What it protects |
| - | - |
| **Known failures** | The intended problem was actually addressed |
| **Successful controls** | Existing correct behavior was preserved |
| **Boundary cases** | The change applies the rule at its edges |
| **Operational guardrails** | Quality did not improve by unacceptable cost or latency |
| **New production runs** | The result survives real traffic |

### Verify in three stages

#### 1. Reproduce the known failure

Start with the exact traces cited by the investigation; they are on the incident's **Evidence** tab (and accessible to coding agents via `get_trace_context`). Before shipping, run an A/B comparison between your current baseline (**A**) and candidate fix (**B**) using [Experiments (beta)](https://docs.neatlogs.com/docs/experiments), or reuse a saved dataset batch via [Test a change](https://docs.neatlogs.com/docs/evals/test-a-change). When direct replay is unsafe or unavailable, create representative inputs that preserve the facts required by the failure.

For every case, record:

- baseline behavior;
- candidate behavior;
- applicable Eval or deterministic result;
- important execution differences;
- whether the expected behavior was met.

One passing example proves only that one example passed.

#### 2. Protect unchanged behavior

Add successful and edge cases that the fix could accidentally affect. For a policy-date change, include:

- a request under the current policy;
- a request at the policy boundary;
- a missing or malformed date;
- an ineligible item;
- a retrieval timeout;
- a non-refund workflow if shared code changed.

Compare outputs and execution paths, not only aggregate scores. An overly broad fix can satisfy the original failure by refusing every request or skipping the affected tool.

> **Warning:** A candidate that passes the original example by changing unrelated behavior has not been verified. Controls must be capable of exposing overfitting and broad regressions.

#### 3. Watch production evidence

After normal code review and deployment, scope neatlogs to the changed workflow and release. On **Traces**, filter by **Workflow** and by the **Tags** or **Metadata** your application records for the environment and release.

Watch:

- the original detection, or the production question you asked in **investigate**;
- the relevant recurring Eval;
- error, cost, token, latency, and tool-use changes;
- representative new traces;
- customer or team reports.

If the behavior returns, the incident's **Evidence** tab may show **Recurrence history** with the new occurrences.

Choose a monitoring window that covers meaningful traffic and relevant periodic behavior. Ten quiet minutes may be enough for a high-volume workflow and meaningless for a weekly process.

### Compare baseline and candidate fairly

Use equivalent inputs and conditions where possible.

| Dimension | Questions |
| - | - |
| **Quality** | Did the target verdict improve? Which cases worsened? |
| **Execution** | Did retrieval, tool order, retries, or model behavior change as intended? |
| **Cost** | Did token or tool usage rise? |
| **Latency** | Did the distribution or high percentiles regress? |
| **Errors** | Did the change introduce new technical or business-level failures? |
| **Coverage** | Were the same workflows, models, environments, and traffic slices compared? |

If the production population changed, segment the results before attributing movement to the fix.

### Record the verification decision

Add a comment on the incident that preserves:

- implementation or release identifier;
- cases and populations tested;
- baseline and candidate results;
- Eval, detection, and operational evidence;
- reviewer and decision;
- rollout scope;
- production monitoring period;
- remaining uncertainty.

This record makes future recurrence easier to understand and keeps “verified” from becoming an undocumented opinion.

### Close, continue, or reopen

To close an incident once recovery is confirmed in production, use the close action in the incident header on the latest review snapshot. Changing status can require the **Project Member** role; viewers should ask a project member or admin.

| Decision | Use when | In neatlogs |
| - | - | - |
| **Close** | Acceptance cases pass, Experiments confirm the fix, and production evidence holds | Select the close action in the header and confirm resolution |
| **Continue monitoring** | Pre-release checks pass but production volume is not yet meaningful | Leave the incident open and note the monitoring window in a comment |
| **Revise the change** | Known failures remain or controls regress | Leave the incident open, comment with the failing cases, and hand off again |
| **Reopen** | The behavior returns or new evidence contradicts the original cause | Open **Closed** (`/incidents/archive`) from the **Incidents** toolbar and select **Reopen** |

Reopen the original incident when the recurrence represents the same problem. When a similar symptom has a different cause or owner, keep it separate: investigate a representative trace and use **Track as issue** to track the new finding.

### Frequently asked questions

#### Does neatlogs deploy the change?

No. Deployment remains in the team's engineering workflow.

#### Does neatlogs verify the fix or reopen the incident automatically?

No incident shows an automatic verification result. Don't rely on neatlogs to reopen a resolved incident for you: watch the original signal after release and reopen it yourself if the behavior returns.

#### How many cases are enough?

Use enough diverse evidence to cover the known failure, boundaries, and likely regression paths. One case is rarely sufficient.

#### Can an Eval verify latency or cost?

Use Evals for quality judgment. Use trace and analytics signals for latency, cost, errors, and tool behavior.

#### What if pre-release tests pass but production does not improve?

Keep the incident open, or reopen it. Compare the test population with real traffic and continue the investigation.

#### When should I resolve the incident?

After the agreed checks pass and enough new production evidence supports the expected behavior.

### Next step

[Monitor quality and operations →](https://docs.neatlogs.com/docs/monitoring/quality-and-operations)

---

## Investigate a failure

https://docs.neatlogs.com/docs/investigate/investigate-a-failure

Compare production evidence, test possible causes, and produce a root-cause report a person can review.

Investigation is for failures that cannot be explained by reading one span. It starts from anchor traces, finds similar runs, compares them with recent baseline behavior, and turns its conclusion into an inspectable report on an incident.

Use it when you need to answer **why did this happen, how broadly does it apply, and what evidence would prove an improvement?**

An investigation is not a longer trace summary. It should test possible explanations against comparison evidence and state honestly when the available data cannot distinguish them.

### Choose a strong starting point

| Start from | How to start | Include |
| - | - | - |
| **Incident** | Open it from **Incidents** and select **Investigate further** | Symptom, severity, linked runs, expected behavior |
| **Trace** | Select **Ask neat AI** on the trace and ask it to investigate this run, or paste the trace link into **investigate** | Exact output or span and why it is wrong |
| **Failed Eval** | Start from the evaluated trace; there is no investigate control on an Eval result | Question, verdict, rubric, reviewer reasoning |
| **Detection or trend** | Start from a representative matched trace, or from the incident Neatlogs raised for it | Detector, time window, representative matches |
| **Search result** | In **investigate**, ask for an investigation of one confirmed trace | Search scope and confirmed examples |

The best anchor is the smallest set of evidence that clearly demonstrates the problem. More traces are not automatically better; irrelevant traces dilute the question. An investigation works within a small budget of analysis steps, so a tight anchor and a clear question matter.

An incident may already carry an investigation when you open it. Check its **Investigations** tab before starting another.

### Write the investigation brief

A useful brief contains four parts:

```text title="Investigation brief"
Observed: refund answers cite policy v2 after its retirement date.
Expected: choose the policy version effective when the request was made.
Impact: customers may receive an invalid refund option.
Scope: refund-assistant / production / last 7 days.
```

When you start from a chat, send the brief with your request. Do not include an untested implementation claim such as “the vector database is stale” as if it were fact. Put it under a hypothesis if it is worth checking.

### Run the investigation

1. **Start the run.** On an incident, review the linked traces on the **Evidence** tab, then select **Investigate further**. The control is unavailable while another investigation is running or until all of the incident's evidence has loaded. From a chat, the agent replies “Investigation started.” and opens the report as it develops.
2. **Watch how the evidence set develops.** In a chat, the report panel shows the investigation's phases (**Phase 1: Data Collection**, **Phase 2: Analysis**, **Phase 3: Synthesis**) and, under **Linked Traces**, the anchor traces and how many similar traces it found. On an incident, the run appears on the **Investigations** tab as **Running** until it finishes.
3. **Supply context that telemetry cannot contain.** Investigations do not stop to ask questions, so put authoritative policy or business context in your request. When the failure names a function, error, or file, the investigation also searches apps you connected under **Settings → Account → Tools & MCP**, such as a code repository, using your own account's access. Connect only the sources the question needs.
4. **Read the completed report.** Review **Root cause**, **Evidence & reasoning**, and **Recommended action**, including its **Steps**, **Verification**, **Risk assessment**, and **Rollback plan**. Open the cited traces instead of relying on the summary alone.
5. **Investigate again when the evidence changes.** Select **Give feedback** on the incident to open the report in a chat, where you can correct a section or ask for the investigation to run again with new context. You can also select **Investigate further** after new evidence arrives. Each run is listed on the **Investigations** tab; leave a comment explaining why the conclusion changed.

[Video: investigate.mp4](https://docs.neatlogs.com/investigate.mp4)

### Read the report critically

#### Root cause

The root cause should explain the mechanism that produced the failure. “The answer was incorrect” restates the symptom. “The retrieval filter selected policy v2 because the request date was not passed into the query” is causal and testable.

#### Evidence and reasoning

Every material claim should point to a trace, span, Eval, detection, or connected source. Check whether the cited evidence supports the claim and whether counterexamples were considered.

#### Recommended action

The action should address the root cause without prescribing unrelated cleanup. It may identify prompt, retrieval, tool, orchestration, or instrumentation work, but a person still decides what should change.

#### Verification plan

The report's plan appears under **Verification** in the recommended action. A good plan contains:

- the original failing cases;
- at least one nearby case that must remain unchanged;
- the Eval questions or deterministic checks to run;
- the production signal to monitor after deployment;
- a condition for reopening the incident.

If the plan is thin, add the missing cases before handing off the work.

### Handle uncertainty

> **Warning:** Confidence is not a substitute for evidence. When several explanations fit, keep them separate and request a discriminating test rather than selecting the most plausible story.

| Report problem | Best next move |
| - | - |
| Only one ambiguous trace supports the cause | Add successful and failed comparison runs |
| A business rule is assumed | Attach the authoritative rule through **Give feedback** or ask its owner |
| The needed field was never captured | Improve instrumentation and reproduce the case |
| Connected context is unavailable | Connect the source under **Settings → Account → Tools & MCP**, or continue with the limitation stated |
| Causes conflict across runs | Segment by workflow, version, model, customer, or time |

### Recognize the possible outcomes

| Outcome | How it appears | What to do |
| - | - | - |
| **Supported cause** | The run is **Completed**, and the report has a root cause and recommended action | Review the report and prepare a focused handoff |
| **No clear cause** | “An investigation ran and found no clear cause.” (in a chat: **No cause found**) | Add context, improve instrumentation, or wait for recurrence |
| **Did not complete** | The run is **Failed** or **Cancelled** on the **Investigations** tab, and the incident notes that the investigation did not complete | Resolve the blocker, then select **Investigate further** |
| **Already tracked** | The run is **Duplicate**; a chat shows **Already tracked** with **View issue**, and **Activity** records **Linked to an existing incident** | Continue on the existing incident instead of opening parallel work |

No clear cause is a valid result. It is different from a failed investigation and safer than selecting the most plausible story.

### Know when the report is ready for review

The completed report should let another person:

1. restate the observed failure and expected behavior;
2. open the evidence for every material claim;
3. understand which comparisons were used;
4. distinguish facts, inference, and missing evidence;
5. see why the recommended action addresses the cause;
6. run a verification plan that could disprove the fix.

If the report cannot meet those conditions, add evidence or narrow the investigation before dispatching work.

### Frequently asked questions

#### What can an investigation access?

Traces in the active project: the anchor traces, similar traces, recent metrics for comparison, user feedback signals, Eval results, and earlier fixes on the project. It can also search apps the person who started it connected under **Settings → Account → Tools & MCP**. Custom MCP servers are not used by investigations.

#### Can an investigation modify an external system?

An investigation gathers evidence and writes a report. It does not send work anywhere: handing a fix to a coding agent or creating a ticket is a separate action you take after review. Connected apps run with your own account's permissions, so connect accounts with the access you are comfortable delegating.

#### Who can start an investigation?

Anyone with access to the project.

#### Can I investigate a failed Eval?

There is no investigate control on an Eval result. Start from the evaluated trace and include the question, rubric, verdict, and reviewer reasoning in your request; the investigation also reads Eval results recorded on its traces.

#### What if no root cause is found?

Keep the incident open with the missing evidence documented in a comment. “No supported cause” is safer and more useful than a confident guess.

### Next step

[Review and hand off the result →](https://docs.neatlogs.com/docs/incidents/hand-off-a-fix)

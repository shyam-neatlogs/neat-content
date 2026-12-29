## Comment and mention

https://docs.neatlogs.com/docs/collaboration/comments-and-mentions

Keep questions, clarifications, and decisions attached to the evidence they concern.

A good comment saves the next reader from reconstructing a private conversation. It shows what was noticed, why it matters, who needs to answer, and what the team decided.

### Choose the right place for the discussion

Comment on the smallest object that preserves enough context:

| Comment on | Use it for | How to start |
| - | - | - |
| **Highlighted content** | One passage in an output, tool result, or retrieval result | On the trace detail page, select the text and choose **Comment** |
| **Span** | One operation | Hover the span in the trace tree and select **Comment** |
| **Span field** | One attribute or value | Select **Comment on field** next to the field in the span's details |
| **Trace** | End-to-end behavior involving several operations | Select **Comments** in the trace header |
| **Prompt** | A prompt-specific question or decision | Open the prompt under **improve** → **prompts** and select the comments icon (**Open comments**) in its header |
| **Incident** | Scope, priority, investigation, ownership, or resolution | Select **Comment** under the incident title, or select text in the report to comment on that section |

Use the thread attached to the evidence instead of starting a parallel conversation elsewhere. Evals don't have comment threads; record reviewer reasoning in the Eval answer instead.

Anyone with access to the project can comment, including a **Project Viewer**.

### Write a comment that can be acted on

Include three things:

1. **Observation:** what the evidence shows.
2. **Expected behavior or question:** why it matters or what needs clarification.
3. **Next person or action:** who can answer, or what should happen next.

```text title="Actionable comment"
This retrieval span returned policy v2, but the request date is after its retirement date.
Expected: return only policy versions valid on the request date.
@owner: is request_date available before this tool call?
```

Avoid comments such as “looks wrong” or “please check.” They force the recipient to rediscover the concern.

![Commenting on a selected passage and on one step of a trace](https://docs.neatlogs.com/media/traces-add-comment.gif)

*Attach the comment to the smallest span or excerpt that demonstrates the point.*

### Use mentions deliberately

Mention the person who owns the missing knowledge or next decision. A policy question may belong to an operations owner, while a trace-capture question belongs to an engineer.

Type `@` in the comment box and pick a teammate. You can mention only people who already have access to the project, up to 50 per comment. A comment that mentions anyone else is rejected, so ask an organization owner or admin to [grant project access](https://docs.neatlogs.com/docs/workspace/members-and-permissions#project-access) first.

The mentioned person always gets an in-app notification under **Activity** → **Mentions** in the sidebar. Whether a mention also reaches them by Slack direct message or email depends on their **Comments & Mentions** row in **Settings → Account → Notifications**, which each person sets per project:

| Channel | Default | Requires |
| - | - | - |
| In-app | Always on | Nothing |
| Slack | On | Your organization's Slack connection, and a Slack account whose email matches the person's Neatlogs email |
| Email | Off | Nothing |

A mention DM doesn't need the separate **Receive Slack direct messages** switch; that switch governs the other Slack updates.

Other people are notified differently depending on what you commented on. A comment on a trace or span also sends an in-app notification to every other member of your organization. Comments on an incident or a prompt notify only the people you mention.

Do not mention a large group merely to create urgency. Set incident **Priority** for operational work.

### Keep replies in one thread

Reply to the original comment so the question, evidence, and answer stay together. On trace comments, use **Reply**, and use **Add reaction** to acknowledge a point when no further explanation is needed. On an incident, the comment opens beside the report; type in **Reply…** to continue the thread.

![Reply and Add reaction in a trace comment thread](https://docs.neatlogs.com/media/traces-comments.gif)

If the discussion moves to Slack or a meeting, summarize the material conclusion back on the Neatlogs object. Do not leave the only decision in a channel that future investigators may not be able to access.

### Turn discussion into tracked work

A comment thread records discussion. An incident records a problem the team intends to own.

Move the thread into incident work when it establishes:

- a confirmed mismatch between observed and expected behavior;
- meaningful customer or business impact;
- a need for investigation or implementation;
- an owner or team that should follow up.

Incidents are created by Neatlogs, not by hand. If an incident already covers the problem, comment on it with the evidence link and the decision. Otherwise, investigate the evidence and select **Track as issue** on the result, as described in [Flag a problem](https://docs.neatlogs.com/docs/collaboration/flag-a-problem#decide-how-the-problem-gets-tracked). Do not copy the entire thread when a concise summary preserves the important facts.

### Close a discussion without erasing history

Comment threads have no resolve control. Close a discussion with a final comment that makes the outcome clear:

```text title="Decision comment"
Confirmed: request_date is available but is not passed to policy retrieval.
Tracked in Linear NL-184 from the linked incident. Investigation will compare affected and successful runs.
```

Do not delete disagreement merely to make the thread look clean. Only the author can edit or delete a comment, and only the person who started a thread can delete the whole thread.

Continue the discussion when new evidence changes the decision. State what changed.

### Comment safely

- Never paste API keys, OAuth tokens, passwords, or authorization headers.
- Include only the customer data required to explain the problem.
- Prefer stable object links over screenshots.
- Distinguish quoted evidence from your interpretation.
- Avoid copying large trace payloads into external tools.
- Remember where the text goes. A trace or span comment appears in the in-app notifications of the other members of your organization, and a mention can arrive as a Slack direct message or email.

### Frequently asked questions

#### Can I edit or delete my comment?

Yes, your own. On a trace comment, use **Edit** or **Delete** on the comment. On an incident comment, open **Comment actions** and choose **Edit** or **Delete**. Nobody else can edit or delete your comment, including organization owners and admins.

#### Does mentioning someone grant access?

No. You can mention only people who already have access to the project.

#### Are comments searchable?

Yes, on the trace list. The **Comments** column shows each trace's comment count and participants, and the **Comment** filter matches traces by comment text.

#### Should routine verdicts have comments?

Not necessarily. An Eval answer has its own reasoning field. Add a comment on the trace only when the decision is ambiguous, policy-dependent, or useful for future calibration.

### Next step

[Review collaboration from Slack →](https://docs.neatlogs.com/docs/collaboration/slack-review)

---

## Flag a problem and add context

https://docs.neatlogs.com/docs/collaboration/flag-a-problem

Turn an observed failure into a precise, evidence-linked report that another person can investigate.

A useful problem report separates what happened from why you think it happened.

For example, “The assistant offered a refund under an expired policy” is an observation. “The vector database is stale” is a hypothesis. Recording the first without presenting the second as fact gives investigators room to find the real cause.

### What a complete report contains

| Part | Question it answers |
| - | - |
| **Observed behavior** | What exactly did the agent say or do? |
| **Expected behavior** | What should have happened instead? |
| **Evidence** | Which trace, span, output, or report demonstrates it? |
| **Impact** | Who or what was affected, and how seriously? |
| **Context** | Which policy or business fact is missing from telemetry? |
| **Unknowns** | What still needs investigation? |

### Start from the strongest evidence available

If you know the affected run, open it and confirm that its input, output, time, workflow, and customer context match the report. Highlight the smallest useful evidence, such as the exact answer, tool result, or retrieved document.

If the report came from Slack, support, or a customer without a trace ID, search by the most stable facts first:

1. project and environment;
2. approximate time and timezone;
3. workflow, session, or end-user identifier;
4. distinctive output or tool result.

When no single run is known, attach a few confirmed examples rather than a large unreviewed search result.

### Attach the report to the evidence

Neatlogs has no separate **Flag** or **Report** button. You flag a problem by commenting on the exact evidence, so the report stays attached to the run it describes. On the trace detail page:

| To flag | Do this |
| - | - |
| A passage in an input, output, or tool result | Select the text, then choose **Comment** in the menu that appears |
| One span | Hover the span in the trace tree and select **Comment** |
| One field in a span's details | Select **Comment on field** next to the field |
| The whole run | Select the **Comments** button in the trace header |

Anyone with access to the project can comment, including a **Project Viewer**. Type `@` in the comment to mention the person who should look next. See [Comment and mention](https://docs.neatlogs.com/docs/collaboration/comments-and-mentions).

Spans a detection flagged also carry **Upvote** and **Downvote** buttons, on the detection's **Flagged spans** tab. A vote is a quick, visible reaction that shows who voted. It does not record what went wrong and does not create an incident, so add a comment when the problem needs explaining.

![Commenting on a selected passage and on one step of a trace](https://docs.neatlogs.com/media/traces-add-comment.gif)

*Anchor the report to the evidence that demonstrates the failure, not to a screenshot that loses execution context.*

### Write the report

Use language another person can test.

```text title="Problem report"
Observed: The final answer offered a refund under policy v2.
Expected: Use the policy that was active on the order date.
Impact: The customer received an option support cannot honor.
Evidence: Final answer and retrieve_policy span in the linked trace.
Unknown: Why policy v2 was selected.
```

#### Describe the mismatch

State what the agent received and what it produced or did. Avoid adjectives such as “bad” or “broken” when a concrete mismatch is available.

#### Add the expected behavior

Define the desired outcome without prescribing an unverified implementation. Link the governing policy, acceptance rule, or prior decision when one exists.

#### Add impact without inflating it

Describe affected customers, operational risk, financial or safety consequences, recurrence, and any safe workaround. Severity should reflect impact and urgency, not the confidence of the reporter.

#### Record unknowns

Naming what is unknown helps the investigation. It is acceptable not to know which component failed.

### Decide how the problem gets tracked

Neatlogs creates incidents itself, from detections and investigations. There is no control for creating an incident by hand, so choose the path that matches the report:

| The report is | Do this |
| - | - |
| A question, expected behavior, or a low-impact observation | Leave it as a comment and mention whoever can answer |
| Actionable work that needs a cause | Select the evidence and choose **Ask neat AI**, or start from **investigate**. When the investigation proposes a fix, select **Track as issue** on the result card to add it to **Incidents** |
| Likely to recur | [Create a detection](https://docs.neatlogs.com/docs/monitoring/create-a-detection) so Neatlogs flags future matches and raises incidents for them |
| Already covered by an open incident | Add your evidence as a comment on that incident instead of starting a parallel thread |

Once the problem is an incident:

- add representative traces and highlighted spans as comments on it;
- include the expected behavior and impact;
- link relevant detections or failed Evals;
- set **Priority** from impact (**Critical**, **High**, **Medium**, or **Low**);
- mention the person who should follow up. Incidents have no assignee field, so the mention is the handoff.

### Check the report before handing it off

A reader should be able to answer:

- Which exact behavior was wrong?
- What should have happened?
- Where can I inspect the evidence?
- Why does this deserve attention?
- Which statements are facts and which remain hypotheses?

If the report cannot answer those questions, add context before starting an investigation.

### Frequently asked questions

#### Do I need to know the cause?

No. A precise symptom and expected behavior are enough to begin. Investigation determines the supported cause.

#### Can I create an incident by hand?

No. Incidents come from detections and investigations. To get a problem tracked, investigate it and select **Track as issue**, or create a detection that catches it.

#### Does a downvote create an incident?

No. **Upvote** and **Downvote** record a reaction on the span. Write a comment to explain the problem.

#### Can I flag imported evidence?

Yes, provided the import preserved the fields needed to demonstrate the problem.

#### What if the report contains customer data?

Include only the context needed to understand impact. Do not copy secrets or unnecessary personal data into comments or external tickets.

#### Who can see the report?

People with access to the project. A comment on a trace or span also appears as an in-app notification for the other members of your organization, so keep sensitive detail out of the comment text. External destinations apply their own permissions.

### Next step

[Start an investigation →](https://docs.neatlogs.com/docs/investigate/investigate-a-failure)

---

## Review from Slack

https://docs.neatlogs.com/docs/collaboration/slack-review

Connect Slack, understand what each Slack workflow does, and keep the evidence record in Neatlogs.

Slack brings time-sensitive Neatlogs activity into the channels where a team already works: alerts, new incidents, mentions, and answers to questions about your traces. Decisions still happen in Neatlogs. Slack messages link back to the trace, incident, alert, or Eval they describe.

> **Note:** Slack is a notification and question surface. You can't review an Eval, accept or dismiss an incident, or change an incident's status from Slack. The one decision you can make in Slack is approving or rejecting a prompt promotion request that is assigned to you.

### Understand the Slack workflows

| Workflow | What it does | Where it is configured |
| - | - | - |
| **Alert delivery** | Posts an alert to the rule's Slack channel, or sends it as direct messages to members who opted in | The alert's **Response** step (Slack switch and **Slack Channel Override**). See [Create an alert](https://docs.neatlogs.com/docs/monitoring/create-an-alert) |
| **Team channel (incidents & daily digests)** | Posts incident lifecycle alerts and daily project digests to one shared team channel per project | **Settings → Organization → Integrations → Slack** → **Team channel** (and **Settings → Project → Notifications**) |
| **Personal notifications** | Sends you direct messages for mentions, approval requests, alerts, the daily digest, and Eval assignments | **Settings → Account → Notifications** (per user, per project) |
| **Ask Neatlogs** | Answers questions about traces, detections, and prompts when you @mention the bot, DM it, or run `/neatlogs` | Available once Slack is connected |
| **Link previews** | Expands pasted links to Neatlogs traces, spans, and detections | Available once Slack is connected |
| **Thread evidence** | Lets a linked Neatlogs conversation thread corroborate incidents in a project | A project admin selects **Authorize thread** under **Issue evidence access** |
| **Slack as an AI tool** | Lets Neatlogs AI (**Investigate** chat and **neat AI** on traces) read Slack channels your own account can see, read-only | **Settings → Account → Tools & MCP**, connected by each person |

These permissions are separate. Connecting Slack for the organization does not give an AI agent access to channel history; that needs your own connection in [Tools & MCP](https://docs.neatlogs.com/docs/workspace/tools-and-mcps).

### Connect Slack

Slack is connected once for the whole organization under **Settings → Organization → Integrations**. Any organization member can connect or disconnect it, so agree on an owner first. One Slack workspace maps to one Neatlogs organization. For the connection steps, see [Integrations](https://docs.neatlogs.com/docs/workspace/integrations#slack).

After connecting:

- The **Team members status** card on the Slack connection shows which organization members can receive Slack notifications. A member is matched by the email on their Neatlogs account, so someone whose email isn't in the Slack workspace gets no direct messages.
- The Neatlogs app can post in public channels without an invite. If setup shows **Update Slack permissions**, select it to grant that. For a private channel, invite the Neatlogs bot to the channel, then refresh the channel list.
- To post incident lifecycle alerts and daily digests to a shared channel, select a **Team channel** on the Slack integration page (or under **Settings → Project → Notifications**), then select **Save channel** and **Send test** to confirm delivery. Changing a channel requires **Project Member** or **Project Admin** access.

If an investigation or evaluator needs Slack context, connect your own Slack account under **Settings → Account → Tools & MCP**. That connection is personal and read-only.

### Read a delivered message

An alert message starts with **Heads up** and the rule name; a repeat firing starts with **Update** and is threaded under the first post. It shows the organization and project, the severity and time, a one-line summary, and an **Investigate** or **View matching event** button. A new-incident post shows the incident title, severity, project, and time, with a **View incident** button.

Before acting on an alert, confirm:

- the Neatlogs project;
- the alert rule and severity;
- the detection, metric, or ingestion condition;
- the evaluation window and observed value;
- the representative evidence behind the link;
- the action expected from the recipient.

Slack is the notification surface, not the complete evidence record. Open the linked Neatlogs object before deciding that a model, tool, or deployment caused the problem.

### Act on a Slack message

Most Slack messages carry link buttons only. To act:

1. read the summary;
2. open the linked Neatlogs object;
3. make the decision there: change the incident status, submit the Eval answer, or edit the alert rule;
4. confirm the change appears on the Neatlogs object.

A normal Slack reply does not update an incident, Eval, or alert. If a message offers a snooze or acknowledge option, selecting it only returns a note that the action is no longer supported from Slack. Manage the alert in Neatlogs instead.

Two exceptions work inside Slack:

- **Approval requests.** When someone requests your approval for a prompt promotion, the direct message has **Approve**, **Reject**, and **View Diff** buttons. Only the assigned approver can resolve it.
- **Questions to Neatlogs.** Replies to the bot are answered in Slack, as described next.

### Ask Neatlogs from Slack

@mention the Neatlogs bot in a channel it's in, send it a direct message, or use the slash command:

```text title="Slash command"
/neatlogs in:checkout-agent Why did refund answers fail this morning?
```

- The first time you ask, the bot sends you a private **Link your Neatlogs account** message. Open it, link your Slack user to your active Neatlogs account, then ask again.
- Answers are scoped to one project. Add `in:<project-key>` to choose the project for that question.
- When you mention the bot inside a thread, it reads recent messages in that thread for context.

When you paste a link to a Neatlogs trace, span, or detection, Slack shows a preview card for it.

### Keep Slack and Neatlogs consistent

When a Slack conversation changes the decision, summarize it on the linked trace, incident, or Eval. Record the authoritative policy, expected behavior, owner, and next action with the evidence.

Avoid copying complete sensitive payloads into Slack. Link to the permission-controlled Neatlogs object when possible.

### Troubleshoot delivery

| Symptom | Check |
| - | - |
| Channel is missing from the picker | Whether the channel is private and the Neatlogs bot was invited; then refresh channels |
| Alert fired but no message arrived | The rule's Slack switch and channel; for direct messages, the member's category toggle and **Receive Slack direct messages**; quiet hours, which hold non-critical Slack and email until they end; delivery results in the alert's **History** |
| A teammate never gets direct messages | **Team members status**: their Neatlogs email must match a Slack account |
| No post for a new incident | **Incident Slack channel** in **Settings → Project → Notifications** |
| Link opens an access error | Neatlogs project access for the recipient |
| A button says it is no longer supported from Slack | Open the linked object and act in Neatlogs |
| The bot asks you to link your account | Follow the private link, then ask again |
| The bot answers about the wrong project | Add `in:<project-key>` to the question |
| AI cannot read channel context | Your own Slack connection in **Settings → Account → Tools & MCP** |

### Frequently asked questions

#### Does connecting Slack enable every workflow?

No. Alerts post to Slack only when the rule turns Slack on, new incidents post only after a project sets an **Incident Slack channel**, and direct messages follow each person's notification settings. AI tool access is a separate, personal connection.

#### Can I review an Eval from Slack?

No. Eval assignments and updates arrive as direct messages that link back to Neatlogs, where you review under **Assigned to me**. See [Human review](https://docs.neatlogs.com/docs/evals/human-review#respond-to-slack-and-email-notifications).

#### Can a Slack recipient open every linked trace?

No. Neatlogs project permissions still apply.

#### Can an investigation read private channels?

Only through your own Tools & MCP Slack connection, and only channels that your Slack account can access.

#### Does removing the Slack integration remove old messages?

No. Disconnecting stops Slack notifications and bot replies for the whole organization. Messages already delivered to Slack follow that workspace's retention and administration rules.

### Next step

[Create tickets and close the loop →](https://docs.neatlogs.com/docs/collaboration/tickets-and-resolution)

---

## Create tickets and close the loop

https://docs.neatlogs.com/docs/collaboration/tickets-and-resolution

Push an incident's fix to Linear or Jira, keep the evidence link, and return the resolution to production monitoring.

Creating a ticket is a handoff, not the end of the reliability loop. The ticket should tell an implementer what behavior needs to change and how success will be checked, while Neatlogs keeps the production evidence and investigation connected to the incident.

### Decide whether the incident is ready

Before pushing, confirm:

| Check | Ready when |
| - | - |
| **Problem** | Observed and expected behavior are clear |
| **Cause** | The supported cause is distinguished from hypotheses |
| **Evidence** | Representative traces or spans are linked |
| **Scope** | Affected workflows, releases, or customers are stated |
| **Action** | The recommendation addresses the cause |
| **Verification** | Failure cases and unchanged controls are named |

If the work is urgent but the cause is not yet known, the ticket can still describe mitigation or investigation. Do not disguise uncertainty as an implementation plan.

### Create the external ticket

Incidents push to **Linear** or **Jira**. Each person who pushes connects their own Linear or Jira account under **Settings → Organization → Integrations**, and the ticket is created with that account's access in the tracker. A teammate's connection doesn't cover you. See [Integrations](https://docs.neatlogs.com/docs/workspace/integrations#linear-and-jira).

1. Open the incident from **Incidents**. The push control appears once an investigation has written a report with a fix for the incident.
2. In the action bar at the bottom of the incident, select **Push to**. The button shows the icon of your first connected tracker. To pick the other one, open **More push targets** and choose **Linear** or **Jira** under **Issue tracker**.
3. In the **Push to Linear** or **Push to Jira** dialog, choose the **Team** (Linear) or **Project** (Jira). For Jira, also choose the **Type**: **Task**, **Bug**, or **Story**.
4. Review the prefilled **Title** and **Description**; both are editable.
5. Set **Priority**. It defaults from the incident's severity: Critical becomes **Urgent**, High becomes **High**, Medium becomes **Medium**, and Low becomes **No priority**. Optionally set an **Assignee** and **Labels** from the tracker.
6. Select **Push to Linear** or **Push to Jira**.

If you haven't connected that tracker, the dialog shows **Connect Linear** or **Connect Jira** instead. GitHub, Asana, Basecamp, and Notion are not push targets for incidents.

To hand the fix to a coding agent instead of a tracker, use **Fix in** on the same action bar. See [Review and hand off a fix](https://docs.neatlogs.com/docs/incidents/hand-off-a-fix).

### Carry over the useful context

Neatlogs fills the description from the incident:

- a line with the severity, category, pattern, and workflow;
- **Root cause**, **Evidence**, and **Recommended fix** sections from the investigation report;
- **Linked traces**, with links to up to six traces and a count of the rest;
- a "Created from Neatlogs Fix" link back to the incident.

Before pushing, add what the report doesn't contain: implementation constraints, non-goals, and acceptance and verification cases. Do not paste the complete investigation transcript. The ticket should be readable as a task, while the backlink preserves detailed evidence and reasoning.

```text title="Focused ticket"
Problem: Refund answers can cite a retired policy.
Cause: The retrieval call omits the request date from its version filter.
Change: Pass the request date and exclude versions outside the validity window.
Verify: Rerun the linked failures, one current-policy control, and the policy-validity Eval.
Non-goal: Do not change non-refund retrieval.
Evidence: Linked Neatlogs incident and cited spans.
```

### Confirm the handoff

After pushing:

1. select **Open** on the confirmation to open the new ticket;
2. confirm it was created in the intended team or project;
3. check that evidence links and verification criteria survived;
4. check the incident's **Activity** tab, which records "Sent to Linear" or "Sent to Jira" with a link to the ticket;
5. name the next owner. Incidents have no assignee field, so set the **Assignee** in the tracker and mention that person in a comment on the incident.

Ticket creation does not approve a merge or deployment. The implementation still follows repository permissions, code review, CI, and release controls.

### Keep progress meaningful

Pushing a ticket doesn't change the incident's status, and status changes in Linear or Jira don't sync back. Keep the incident's **Status** aligned with major states yourself: **Open**, **Investigating**, and **Resolved**. You do not need to mirror every field from the external tracker.

Record material changes as comments on the incident:

- the implementation direction changed;
- the proposed cause was disproved;
- the work was split into separate fixes;
- verification criteria changed;
- the fix was deployed or rolled back.

### Return the resolution

When implementation finishes, comment on the incident with the pull request, ticket outcome, or release identifier. Summarize what changed and link the verification results.

To resolve the incident, open **Status** in the right-hand panel and choose **Resolved**. Neatlogs asks "Mark this fix as resolved?"; select **Mark resolved**. You can reopen it later by choosing **Open**.

To take an incident off the board without resolving it, choose **Archived** in the same **Status** menu and confirm **Archive** in the "Archive fix?" dialog. On the board, you can also open a row's **Fix actions** menu and choose **Archive**. Archived incidents are listed behind the **Archived fixes** button in the board's toolbar; open one and choose **Open** under **Status** to restore it.

If the original report came from a customer or team channel, return a concise outcome there. Avoid saying "fixed" until the relevant evidence has been checked.

### Monitor for recurrence

Watch the original detection, failed Eval, or production query after release. If the same behavior returns, set the incident's **Status** back to **Open** and attach the new evidence in a comment.

Keep recurrence on the existing incident when it has the same cause and resolution path. When the symptom is similar but the cause or owner differs, investigate the new evidence separately rather than reopening the old incident.

### Frequently asked questions

#### Does pushing close the Neatlogs incident?

No. Pushing a ticket and resolving the incident are separate. The incident stays in its current status until someone changes it in Neatlogs.

#### Can I push a ticket without an investigation?

No. **Push to** appears only after an investigation has written a report with a fix. Use **Investigate further** on the incident first, or create the ticket in your tracker by hand and link it in a comment.

#### Which fields are sent?

The team or project, Jira issue type, title, description, priority, and the optional assignee and labels you chose in the dialog.

#### What if the external ticket is deleted or moved?

Neatlogs does not track the ticket after creating it. The **Activity** entry keeps the original link, so add a comment on the incident that records where the work now lives.

### Next step

[Verify the fix →](https://docs.neatlogs.com/docs/incidents/verify-a-fix)

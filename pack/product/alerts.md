# Alerts
"Tell the right people when this happens, so nobody has to watch a dashboard."

## Who uses it and why
- Teams who already know what matters (a detection, a cost, a delay) and want a message in time.
- A detection marks a run. An alert decides that it is time to tell someone.

## How it works for the user
**Create one**
1. On "alerts", click "New alert". Or open a detection, then its "Alerts" tab, then "Create alert".
2. "Type":
   - "Per event": each time a detection fires.
   - "Threshold": a detection fires N times within some minutes (default 10 in 10 minutes).
   - "Compound": several detections together, with AND / OR.
   - "Metric threshold": a number crosses a line: cost, latency, error rate, tokens, trace count, tool failure rate, detection rate.
   - "Ingestion health": no data has arrived for some time.
3. "Condition": the numbers and the time window.
4. "Details": "Rule name" and "Severity" ("Critical", "Warning", "Info").
5. "Response": where it goes (below).
6. "Confirm": check, then "Create alert". It is on at once.

**Where alerts go**
- "In-app": always on.
- "Email": to project members.
- "Slack": to one channel ("Slack Channel Override"), or a direct message to each member who turned that on. Slack must be connected.
- "Webhooks": one webhook, for any other system. A project admin adds it in settings.
- Each person's own notification settings count. "Critical" comes through even in quiet hours. "Warning" and "Info" wait until quiet hours end.

**After it fires**
- "History" lists every firing: "Fired at", "Severity", "Alert", "Type", "Source", "Condition", "Matches". Open one to see the runs behind it and whether each message was delivered.
- A pause between messages ("Cooldown") stops the same problem from sending many. The page counts them as "Repeats bundled".
- The "Alerts" tab lists the rules, each with an on/off switch. One alert has the tabs "Overview", "Fire history", "Update history", "Configuration". "Send test" is under "Configuration".

New incidents tell people without any alert rule. That is a personal setting, "Incident alerts", and a project can also have an "Incident Slack channel".

## How it works behind the scenes
Internal: for answering the team only, never in public content.
- Detection-based rules are checked when detection results arrive for finished runs. Metric and ingestion rules are checked on a schedule, about once a minute.
- Metric rules mostly read one summary row per finished trace in ClickHouse. The cooldown is held in Redis. Firings are saved in Postgres and sent through a notification queue.
- Compound and ingestion rules have no cooldown field and use 15 minutes.

## Where it is
- /alerts, sidebar "alerts". It opens on "History". The rules are at /alerts?tab=config. One rule: /alerts/<id>.
- Empty history: "No alerts have fired". No rules: "No alerts created" with a button "Create monitor". No match: "No matching alerts". Error: "Unable to load alerts".
- "Project Viewer" can look but not create, change or test. Slack and webhooks need to be connected first. Plan limits: Not confirmed.
- In the older code "New alert" can first ask "What do you want to be alerted about?" with "or set it up manually →". The docs go straight to "Type". Which one dev shows: Not confirmed.

## What is worth showing in a video
1. The five types: one event, a burst, a number, a mix, or silence.
2. "Severity" and the channel list: the right people, in the place where they already work.
3. "Ingestion health": it also tells you when nothing arrives, the failure that nobody sees.
4. "History" and one firing: each alert leads back to the runs behind it.
5. The Slack message itself. Use a real screenshot from our own test project. The robot cannot record Slack.

## Record it
Never click a switch on an alert card, "Send test", "Delete" or the last "Create alert": they change or send something.

```json
[
 {"name": "alert-history", "shows": "Every alert that fired, when, how serious, and from what", "steps": [{"open": "/alerts"}, {"wait": "Fired at", "unsure": true}, {"pause": 2.5}, {"scroll": 300}, {"pause": 1.5}]},
 {"name": "alert-rules", "shows": "The list of alert rules, then one rule", "steps": [{"open": "/alerts?tab=config"}, {"wait": "New alert"}, {"pause": 2}, {"click": "QA core bug 1"}, {"wait": "Fire history"}, {"pause": 2}, {"click": "Fire history"}, {"pause": 2}]},
 {"name": "create-an-alert", "shows": "The kinds of alert, and picking a metric. Stops at the condition, not saved.", "steps": [{"open": "/alerts?tab=config"}, {"wait": "New alert"}, {"click": "New alert"}, {"wait": "or set it up manually", "unsure": true}, {"click": "or set it up manually", "unsure": true}, {"wait": "What kind of monitor?", "unsure": true}, {"pause": 1.5}, {"click": "Metric threshold"}, {"pause": 1}, {"click": "Continue"}, {"pause": 3}]}
]
```
Notes: the rules are cards, not table rows: click the rule's name. Checked on 30 December: no approved project has an alert that fired, so the history shows "No alerts have fired". Say that to the person, and show the rules or how to make one. The two rules in designbot are switched off. If the type step opens at once, drop the two "or set it up manually" steps.

## Never claim
- No Discord, Microsoft Teams or PagerDuty as a place to send alerts. Other systems need a webhook.
- No mute and no snooze. You can only disable the rule.
- An alert has no environment or workflow setting. Narrow the detection, or use "Optional Filters".
- An alert does not find the cause and does not fix anything.
- Do not say "instantly" or "in real time": rules run on finished runs, or about once a minute.
- "Ingestion health" never fires for a project that has not yet received any data.
- A message can be held back by a person's own settings or quiet hours.

## Sources
- Docs: alerts.md, detections.md (When an alert should fire).
- Code: src/app/(app)/alerts/page.tsx, alerts/[id]/page.tsx, _components/alerts-page-shell.tsx, alert-history-consolidated.tsx, alerts-config-tab.tsx, fire-detail-sheet.tsx; src/app/(app)/detections/_components/alert-wizard/alert-wizard-sheet.tsx, wizard-type-step.tsx; detections/_components/create-alert-modal/shared-fields.tsx; backend/src/workers/metric-threshold-evaluator.ts.
- No saved recording of alerts exists, so the layout was not checked on a real screen.

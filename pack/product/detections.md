# Detections
"Watch every run for this problem and mark the ones where it happens."

## Who uses it and why
- Engineers and domain experts who already know a bad pattern: the same tool called again and again, an error, personal data in an answer, a refusal.
- A detection is a rule. Each time it fits, that is a **match**, attached to the exact step or run. You can filter by it, count it, see its trend, and alert on it.
- Detection or eval? A detection says "this happened, here". An eval judges "was this good?".

## How it works for the user
**Create one**
1. On "detections", click "Create detection". The page may ask "What do you want to detect?", so you can describe it in words and AI drafts it. Or click "or set it up manually →".
2. "At what level should this run?": "Session-level" (a whole conversation), "Trace-level" (one run) or "Span-level" (one step).
3. "What kind of detection is this?" The cards depend on the level:

| Kind | Use it for | Level |
| - | - | - |
| "Regex" | a fixed text pattern, like a secret key | step |
| "Conditions" | fields: status is error AND it took more than 5 seconds | step |
| "PII" | email, phone number, credit card, IP address, URL | step |
| "Classifier" | meaning, scored by a built-in classifier: refusal, jailbreak | step, some for a run |
| "Decision Model" | a sentence that a model checks, no training | step, run, session |
| "Trace Rules" | counts, repeats, order, something that never happened | run |
| "Code" | your own Python or JavaScript `detect()` function | step, run, session |

4. Set the rule. Most kinds show a live preview of recent runs that would match. PII has none.
5. Give it a name and click "Create detection". It is active at once and also checks the last 14 days ("Backfilling historical data").

**Use one**
- The list shows a "Trend" for each detection, filters "Active", "Paused", "Disabled", "All", and tabs "Drafts" and "Suggested" (Neatlogs proposes detections; you accept or dismiss).
- Click a detection for the tabs "Overview", "Flagged spans" or "Flagged traces", "Alerts", "Update history", "Configuration".
- "Pause" keeps old results and stops checking. "Disable" also hides old results.
- In "traces", matches show in the "Detections" column. Click one to open the run at that match.

**Classifiers**: a classifier recognises meaning, not exact words. The docs describe only built-in ones. A product update of 7 Sep 2026 also says you can train one on your own labelled steps. See "Never claim".

## How it works behind the scenes
Internal: for answering the team only, never in public content.
- When a run is finished and processed, a request with the trace ID goes onto a Kafka queue, and detections run in the background. The agent never waits for them.
- Changing a rule or its scope clears its old matches and checks the last 14 days again.
- A detection match alone does not make an incident. A model judges which matches are a real problem and groups them (docs).
- Own classifiers: pages under /detections/classifiers are behind the setting NEXT_PUBLIC_CUSTOM_CLASSIFIERS_ENABLED, off by default. When off, they send you to /detections.

## Where it is
- /detections, sidebar "detections". New: /detections/new. One: /detections/<id>.
- Empty: "No detections here yet". Search without result: "No matching detections". Error: "Something went wrong loading detections. Try again." with "Retry". No suggestions: "No suggestions right now".
- The describe-it-in-words start shows only when AI is on for the workspace. If not, the page opens at the level step.
- "Project Viewer" can look but not create or change. Plan limits: Not confirmed.

## What is worth showing in a video
1. "What do you want to detect?" with one plain sentence typed: you do not need to write a rule.
2. Three level cards: one step, one run or a whole conversation.
3. The rule and its preview, going from many matches to one: you test it on real runs before you save.
4. A flagged run with its label on the exact step: evidence, not a feeling.
5. The "Trend" column: is it getting worse?
6. "Suggested": Neatlogs proposes what to watch.

## Record it
All create recipes stop before "Create detection" on the last step, so nothing is saved.

```json
[
 {"name": "detections-list", "shows": "The list of detections with how much each one flagged, then the suggested ones", "steps": [{"open": "/detections"}, {"wait": "Create detection"}, {"pause": 2}, {"look": "FLAGGED", "unsure": true}, {"pause": 1.5}, {"click": "Suggested"}, {"pause": 2.5}]},
 {"name": "open-a-detection", "shows": "One detection, its chart, and the steps or runs it flagged", "steps": [{"open": "/detections"}, {"wait": "Create detection"}, {"click_row": 1}, {"wait": "Update history"}, {"pause": 2}, {"click": "Flagged", "unsure": true}, {"pause": 2.5}]},
 {"name": "create-a-detection", "shows": "Choose level and kind by hand, up to the rule. Not saved.", "steps": [{"open": "/detections/new"}, {"wait": "or set it up manually", "unsure": true}, {"click": "or set it up manually", "unsure": true}, {"wait": "At what level should this run?"}, {"click": "Trace-level"}, {"pause": 1}, {"click": "Continue"}, {"wait": "What kind of detection is this?"}, {"click": "Trace Rules"}, {"pause": 1}, {"click": "Continue"}, {"pause": 3}]},
 {"name": "describe-a-detection", "shows": "Describe the problem in plain words. Not sent to the AI, not saved.", "steps": [{"open": "/detections/new"}, {"wait": "What do you want to detect?", "unsure": true}, {"type": "The agent promises a refund without checking the order", "into": "e.g. Flag PII in model outputs", "unsure": true}, {"pause": 2.5}]}
]
```
Notes: the columns today are NAME, STATUS, SENTIMENT, TYPE, SCOPE, ORIGIN, FLAGGED, CREATED, ALERTS. "Flagged" stands for "Flagged spans" or "Flagged traces". AI drafting is off in our projects: the button says "Draft with AI (off)", so show the words box but never promise that a click makes a rule there.

## Never claim
- It never blocks, stops or changes the agent. It looks at finished runs.
- PII detection does not hide or delete personal data. Hiding is a separate feature (redaction).
- A match is not proof of a bug or a cause. A classifier score is not proof either.
- Not every match becomes an incident or an alert.
- It does not check all history: only new runs and the last 14 days.
- Level and kind cannot be changed later.
- Do not promise "train your own classifier" without asking the team: the site announced it, the docs list only built-in ones, and the code keeps it behind a setting.
- The page's banner says "100% of your traffic" and "low-cost checks". Do not turn that into a number or a price.

## Sources
- Docs: detections.md (both pages), site.md (Write detections in code; Catch issues before your users do; Traces you don't have to read).
- Screens: screens/detection-create.mp4 (newer than the code; source of "Create detection", "Drafts", "Session-level").
- Code: src/app/(app)/detections/page.tsx, [detectionId]/page.tsx, _libs/detections-toolbar.ts, _components/detections-table-states.tsx, classifiers/layout.tsx; src/app/(app)/_wizard/detection-wizard.tsx, _wizard/config/detection.config.ts; src/app/(app)/create-detector/_components/wizard/; src/components/flow/wizard-ai-entry.tsx; src/config/custom-classifiers.ts; backend/src/workers/detection-notifier.ts.

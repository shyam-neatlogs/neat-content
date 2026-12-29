# Evals
"Was this answer actually good? Let people or AI grade my agent's runs, in the same way every time."

## Who uses it and why
- Teams who need a judgement, not just "no error": helpful, correct, safe, on brand.
- Experts without an engineering job (support lead, doctor, lawyer) who can read an answer and grade it.
- Engineers who want AI to grade many runs on a schedule.

## How it works for the user
**Create an eval.** Click "create eval". The wizard "New eval" has four parts:
1. Dataset: "What should one example be?" Choose "Trace-level", "Span-level" or "Saved dataset". Then how often ("Just once", daily, weekly, every two weeks, monthly), which runs, and how many. Preview the samples.
2. Evaluators: people (by name or email), AI evaluators, or both. Set a deadline, reminders and where people get the message.
3. Form: the questions. Write them, use a template, or describe them in "Ask AI to draft questions…". Answer types include multiple choice, checkboxes, scale, rating and text.
4. Review: check everything, then "Create eval". This sends it.

**Review as a person.** Tab "Assigned to me" shows what waits for you. You see one run at a time with its form. "Open trace" shows the whole run. Drafts are saved. "Submit & next" moves on. Guests without an account answer from a link in an email, without signing in.

**Read the result.** Open a batch (one round of grading). "Responses" shows every answer. "Report" writes a summary after "Generate report"; you can copy it or save a PDF. "Export" gives CSV or JSON.

**AI evaluators.** The button "AI evaluators" opens your graders. "New evaluator" asks "What kind of evaluator is this?":
- Agent judge: can look things up before it decides.
- LLM judge: one model, one set of instructions.
- Code evaluator: only where it is enabled.
You write instructions, choose the model and output, and try it on a sample before you save.

## How it works behind the scenes
Internal: for answering the team only, never in public content.
- A schedule makes one new batch each time it is due. Each batch has its own list of runs and answers.
- AI evaluators run in a background worker. Reports are also prepared in the background, so you can leave the page.
- In the code the folder is still called feedback. /evals is the address people see; old /feedback links go there.
- The optional decision model sends the graded data to an outside provider. The page says so.

## Where it is
- /evals: sidebar, group "improve", "evals". Tabs: "Batches", "Schedules", "Drafts", "Assigned to me".
- Wizard: /evals/human/new. AI evaluators: /evals/evaluators. New one: /evals/evaluators/new. A batch: /evals/batches/<id>. A schedule: /evals/schedules/<id>.
- First use: an intro with a small moving picture and "create eval". No graders: "No evaluators yet". Error: "Couldn’t load evaluators" with "Try again". An unfinished setup asks "Resume draft" or "Start fresh".
- Batch states: Pending, In progress, Overdue, Closed. A closed batch cannot be opened again.
- Members and admins create. Viewers can answer what is assigned to them. The Free plan limits AI grading: check billing before you quote a number.

## What is worth showing in a video
1. "What should one example be?" with the cards: you decide what gets graded, the whole run or one step.
2. People and AI evaluators side by side: experts and AI judge with the same form.
3. Typing a question in plain words: no code to say what good means.
4. A reviewer grading one run: the real answer on one side, simple questions beside it.
5. The "Report" tab: many answers become one page you can share.
6. "Try it before you save": test the judge before you trust it.

## Record it
Never click "Create eval" (it sends messages to people), "Submit", "Submit & next", "Generate report", "Create evaluator" or "Regenerate". Avoid the people step: email addresses show. The wizard may keep an unfinished draft; tell the team if you leave one.

```json
[
 {"name": "evals-overview", "shows": "Batches of graded runs, then the schedules", "steps": [{"project": "sandbox experiments"}, {"open": "/evals"}, {"wait": "Batches"}, {"pause": 2.5}, {"click": "Schedules"}, {"pause": 2.5}]},
 {"name": "start-an-eval", "shows": "Choosing what one example is. Stops on the next step, nothing is sent", "steps": [{"project": "sandbox experiments"}, {"open": "/evals"}, {"wait": "create eval"}, {"click": "create eval"}, {"wait": "What should one example be?"}, {"pause": 1.5}, {"hover": "Span-level"}, {"pause": 1}, {"click": "Trace-level"}, {"pause": 1}, {"click": "Continue"}, {"pause": 3}]},
 {"name": "open-a-batch", "shows": "The answers of one batch and its report tab", "steps": [{"project": "sandbox experiments"}, {"open": "/evals"}, {"wait": "Batches"}, {"click_row": 1}, {"wait": "Responses"}, {"pause": 2.5}, {"click": "Report"}, {"pause": 3}]},
 {"name": "ai-evaluators", "shows": "The list of AI graders and the kinds you can make. Stops at the first step", "steps": [{"project": "sandbox experiments"}, {"open": "/evals/evaluators"}, {"wait": "New evaluator"}, {"pause": 2}, {"click": "New evaluator"}, {"wait": "Agent judge"}, {"pause": 2.5}]}
]
```
Notes: open-a-batch needs a batch in the project, and reviewer names or emails can show. "create eval" may first ask "Resume draft" or "Start fresh" when a draft exists. A saved recording exists: screens/eval-form.mp4 (use only the first 47 seconds).

## Never claim
- Neatlogs does not calculate how much reviewers agree.
- There is no chart of eval scores across batches.
- People do not answer inside Slack. Slack and email only carry the message and link.
- A failed eval does not tell the root cause. Incidents and investigations do that work.
- An AI judge can be wrong. Do not call it the truth.
- Do not say code evaluators are for everyone.

## Sources
- Docs: evals.md, site.md (Start an Eval report and come back later; Review traces with AI evaluators), company.md. Screens: screens/eval-form.mp4.
- Code (newer local copy, fx-ungraded): src/app/(app)/feedback/_components (evals-tab-toggle, evals-header, prepare-dataset-step, eval-unit-choice, eval-form-assign-step, build-from-scratch-step), feedback/evaluators/evaluators-page-view.tsx, feedback/_lib/evaluator-type-meta.ts, src/config/navigation.ts.
- Not checked on the live dev site.

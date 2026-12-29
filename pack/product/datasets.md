# Datasets
"I want to keep these real runs as test cases, so I can check my agent against them again."

## Who uses it and why
- Engineers who turn real traces (good or failed) into a fixed set of cases.
- Reviewers who write down what a good answer should be.
- Evals and experiments use datasets as their input.

## How it works for the user
1. On Datasets, click "Create dataset". It is a wizard with 4 steps.
2. "How would you like to build this dataset?" Choose "Trace", "Span", "Session" or "Import" (JSON, CSV or Excel). Then "Continue".
3. Where to save: "New dataset" or "Existing dataset".
4. "Select traces": tick the runs you want. Up to 2,000 cases in one go.
5. "Review this dataset": type the "Dataset name", then "Start capture".
6. The capture runs in the background: "Running", then "Completed" with the number of cases published. If some fail, use "Retry failed cases" or publish only the good ones.
7. Open the dataset to see its cases: "Case", "Type", "Input", "Recorded output", "Outcome". Search with "Search case inputs".
8. Open a case to write the "Outcome": what a good answer is. "Draft with AI" suggests one, and the page says it is not verified. You choose "Use draft" or "Discard draft".
9. Saving makes a new version. Old versions stay and are read only.
10. "Use in eval" takes the dataset to an eval. You can also use "Add to dataset" on any trace.

## How it works behind the scenes
Internal: for answering the team only, never in public content.
- Capturing copies what was recorded. It does not run your agent again.
- A background worker does the capture, so you can leave the page.
- Each version is fixed. An edit always creates the next version, so an old eval still points at the cases it used.
- Coding agents can do the same with the CLI: `neatlogs datasets list`, `create`, `from-traces`.

## Where it is
- /experiments/datasets: sidebar, group "improve", "datasets". Wizard: /experiments/datasets/new. One dataset: /experiments/datasets/<id>. A running capture: /experiments/datasets/captures/<id>.
- Empty: "No datasets yet". No match: "No datasets match these filters" with "Clear filters". Error: "Could not load datasets" with "Retry". No project: "Select a project".
- The list shows the 500 newest datasets.
- Members and admins can edit. Viewers can only read. Needs a plan: Not confirmed.

## What is worth showing in a video
1. Ticking real traces: your test cases come from what users really did, not from your imagination.
2. "Completed" with the number of cases: real runs are now a test set.
3. One case with input and recorded output: a case is a real moment, easy to read.
4. The "Outcome" field with text: a person says what good means.
5. The version number: change the cases without losing the old ones.

## Record it
Never click "Start capture", "Save case", "Save new version", "Remove case" or "Draft with AI" (these change data or start an AI run).

```json
[
 {"name": "datasets-list", "shows": "The list of saved case sets", "steps": [{"project": "sandbox experiments"}, {"open": "/experiments/datasets"}, {"wait": "Create dataset"}, {"pause": 2.5}, {"hover": "Create dataset"}, {"pause": 1}]},
 {"name": "open-a-dataset", "shows": "The cases inside one dataset, then a scroll", "steps": [{"project": "sandbox experiments"}, {"open": "/experiments/datasets"}, {"wait": "Create dataset"}, {"pause": 1}, {"click_row": 1}, {"wait": "Recorded output"}, {"pause": 2.5}, {"scroll": 400}, {"pause": 1.5}]},
 {"name": "open-a-case", "shows": "One real case: its input and the recorded output", "steps": [{"project": "sandbox experiments"}, {"open": "/experiments/datasets"}, {"wait": "Create dataset"}, {"click_row": 1}, {"wait": "Recorded output"}, {"click_row": 1}, {"wait": "Outcome", "unsure": true}, {"pause": 3}]},
 {"name": "start-a-dataset-from-traces", "shows": "The first wizard steps. Stops before Start capture, so nothing is saved", "steps": [{"project": "designbot"}, {"open": "/experiments/datasets/new"}, {"wait": "How would you like to build this dataset?"}, {"pause": 1.5}, {"click": "Trace"}, {"pause": 1}, {"click": "Continue"}, {"wait": "New dataset"}, {"pause": 1.5}, {"click": "New dataset"}, {"click": "Continue"}, {"wait": "Select traces"}, {"pause": 2}]}
]
```
Notes: open-a-dataset and open-a-case need at least one dataset in the project. In the wizard, a click on a row may open the trace instead of ticking it: Not confirmed. A saved recording of the whole flow exists: screens/dataset-create.mp4.

## Never claim
- A dataset does not test anything by itself. It holds cases; evals and experiments use them.
- It does not re-run the agent. The output is the recorded one.
- An AI draft of the outcome is a suggestion, not a verified answer.
- Do not say cases are picked for you automatically. A person or their coding agent chooses them.
- Do not say an edit changes the old version.

## Sources
- Docs: datasets.md. Screens: screens/dataset-create.mp4 (from our docs, demo data).
- Code (newer local copy, fx-ungraded; the older branch has only a "coming soon" page): src/app/(app)/experiments/datasets/_components (dataset-list-actions, dataset-list-body, dataset-create, dataset-create-choices, dataset-capture-progress, dataset-case-inventory, expected-result-editor, criteria-ai-draft), datasets/_libs/use-case-inventory.ts.
- Not checked on the live dev site.

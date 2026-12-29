## Experiments and rounds

https://docs.neatlogs.com/docs/core-concepts/experiments-rounds

How neatlogs tests a change to your agent before release, in one model.

> **Beta:** Experiments is in beta. It is live and you can use it today; screens, CLI flags and limits may still change. Send feedback or problems to <neatlogs-support@neatlogs.com>.

An **experiment** answers one question before you ship a change: is the changed version of my agent better, measured the way my goal says? It is the step between reviewing a change and [verifying it in production](https://docs.neatlogs.com/docs/incidents/verify-a-fix).

- **You: say what you want.** One message to your coding agent with your goal.
- **Your coding agent runs every step in here:**
  1. **Set up · once.** Cases, questions, judge, and detections. Frozen for every round.
  2. **Create a round.** A is your agent today; B is A with one change.
  3. **Capture A and B.** A's files before the edit, B's after.
  4. **Run A, then B.** The same cases, through your real agent.
  5. **Grade and check.** The judge answers the questions; detections run.
  6. **Record the result.** Verdict, reasoning, and the next step.
- **Another round:** steps 2 to 6 again, or finish.
- **Finish.** A clear answer to your goal, or the budget is spent.
- **You: read the answer.** The verdict, case diffs, and reasoning in neatlogs.

### The parts, at a glance

- **Experiment**: one goal, written in plain words: what must improve and what must not get worse.
- **Setup**: the cases, the pass/fail questions, the judge (an AI evaluator) and the detections. It is frozen, so every round on it is judged the same way.
- **Round**: one comparison of A (the current version) and B (the changed version) on the same cases.
- **Case run**: one version running one case, recorded as a trace.
- **Verdict**: the round's answer. **Outcome**: whether the goal was reached.

### Example: inside one real experiment

The experiment "Video brief: keep the brief neutral" had one **goal**: stop a news-brief agent from giving advice in its own voice, without losing the videos' main points or getting slower or more expensive. Here is everything it made:

- One **setup**: 4 **cases** (4 news topics), each run once (1 **trial**), 7 pass/fail **questions**, 1 **judge**, and 1 **detection** ("Agent Execution Error"). All 3 rounds used this same setup.
- 3 **rounds**. Each had a **hypothesis** and two **versions**: A, the current prompt, and B, a changed prompt.
- In each round, A had one **run** and B had one run. Each run ran the 4 cases, so each round made 8 **case runs**, and the experiment made 24. Each case run is one trace.
- Each case run got 7 **grades** (7 questions × 1 judge) and 1 **detection result**: 168 grades and 24 detection results in all.
- Each run had **measures**: median time per case, cost per case run and tokens.
- Each round got one **result**, written by the coding agent: round 1 **Tie**, round 2 **Keep A**, round 3 **Keep A**, each with the outcome **Goal not met**. Round 3's next step was finish.
- The coding agent recorded 7 **decisions**, such as "use input-only cases of the same 4 topics, because the recorded ones were refused". Everything it reported appears as **Activity**.

#### The general shape

Every experiment has the same parts. Read it as a tree: an experiment holds one setup and several rounds. A round holds two versions. Each version has one or more runs; only the latest run counts. A run holds one case run for each case and trial. A case run holds its grades, its detection results and its time and cost. A round ends with one result.

| Part | What it is | How many | Fixed or changing |
| - | - | - | - |
| **Experiment** | One goal and everything done to reach it | 1 | Its status changes |
| **Goal** | What must improve and what must not get worse, in plain words | 1 per experiment | Fixed |
| **Setup** | The cases, trials, questions, judge and detections | 1 per experiment, copied into each round | Frozen: changing it needs a new round |
| **Case** | One input both versions run | Up to 100 per setup | Frozen |
| **Trial** | One repeat of a case; more trials show how much results vary | 1 to 10 per case | Frozen |
| **Question** | One pass/fail question the judge answers | Several per setup | Frozen |
| **Judge** | The AI evaluator that answers the questions | 1 or more per setup | Frozen |
| **Detection** | An automatic check for a known problem | 0 to 10 per setup | Frozen |
| **Round** | One test of one idea: A against B | 1 or more per experiment | Fixed once it has a complete result |
| **Hypothesis** | What B changes and why it should help | 1 per round | Fixed |
| **Version** (A or B) | The current agent (A) or the changed one (B), with its captured code | 2 per round | Fixed |
| **Run** | One version running every case; a retry is a new attempt | 1 or more per version | New attempts can be added |
| **Case run** | One version running one case once; recorded as a trace | Cases × trials per run | Fixed once saved |
| **Grade** | One question answered by one judge for one case run | Questions × judges per case run | Fixed |
| **Detection result** | One detection's finding on one case run | Detections per case run | Can be retried until it finishes |
| **Measures** | Median time per case, cost per case run, tokens | Per run | Read from the case runs |
| **Result** | The verdict, the outcome, the next step and the reasoning | 1 per round | Written by the coding agent; fixed once complete |
| **Decision** | A choice the coding agent made when the plan could not be followed | Any number | Added, never changed |
| **Activity** | Everything the coding agent reported, with times | Any number | Added |

Some words in the code differ from the page: a version is a **variant** in commands, a detection result is a **check** (and "safety check" in some error messages), the next step is the result's `decision` field (`continue` or `finish`), and the setup's planned measures are labelled per "answer" in places.

How a round's evidence turns into a verdict is on [How a round is judged](https://docs.neatlogs.com/docs/experiments/how-a-round-is-judged).

### Who does what

| | Does |
| - | - |
| **You** | Give the goal, approve the CLI sign-in, answer the plan, read the result, decide what to ship |
| **Your coding agent** (Claude Code, Codex, or another agent that can run shell commands) | Builds the setup, changes the code for B, runs A and B on your machine, records results and decisions |
| **neatlogs** | Stores the cases, grades every case run with the judge, runs the detections, measures cost and time, and shows the experiment |

The verdict is your coding agent's assessment of the recorded evidence. neatlogs never changes or deploys your code.

### How it relates to other features

- [Evals and evaluators](https://docs.neatlogs.com/docs/core-concepts/evals-evaluators): an experiment's questions live in an eval, and its judge is an AI evaluator.
- [Detections, incidents, and alerts](https://docs.neatlogs.com/docs/core-concepts/detections-incidents-alerts): the same detections that watch production check every case run.
- [Traces, spans, and sessions](https://docs.neatlogs.com/docs/core-concepts/traces-spans-sessions): every case run is a trace you can open.
- [Test a change](https://docs.neatlogs.com/docs/evals/test-a-change): the method behind a fair comparison.

### Next step

[Start your first experiment →](https://docs.neatlogs.com/docs/experiments)

---

## Experiments

https://docs.neatlogs.com/docs/experiments

Test a change to your agent before you ship it. Your coding agent runs the test; neatlogs shows the progress and the result.

> **Beta:** Experiments is in beta. It is live and you can use it today; screens, CLI flags and limits may still change. Send feedback or problems to <neatlogs-support@neatlogs.com>.

Say your agent writes video briefs with an expensive model, and you want to know whether a cheaper model is just as good. Your agent exactly as it is today is **A**. The same agent with one change, the cheaper model, is **B**. Both run the same inputs (the **cases**), the same **judge** grades both, and you get a **verdict**: keep A, or switch to B.

That is an **experiment**: one goal for your agent ("use a cheaper model without losing quality"), tested by comparing A with B. A is always what you have now; B is always A plus one change.

You don't set up the test in neatlogs. You copy a prompt from neatlogs into the coding agent you already use. The coding agent does the work from your agent's project folder. neatlogs shows what it is doing and what it found.

Claude Code and Codex are supported: the setup prompt installs what they need. Experiments also work with any other coding agent that can run shell commands and read the skill file (for example Cursor), but there is no one-command install for those.

### How an experiment works

1. **You give a goal.** Paste the setup prompt into your coding agent and say what you want to improve and what must not get worse.
2. **Your coding agent sets up the test.** It creates the experiment, picks or records the cases, writes the questions, creates the judge, and chooses the detections. It shows you a short plan before it runs anything.
3. **It runs a round.** A **round** compares A and B on the same cases. A runs every case, then B runs every case. The judge grades each **case run**. Detections check each run for known problems.
4. **It records the result.** For each round the coding agent saves a verdict, the reason, and a next step: run **another round** with a new idea, or **finish**.
5. **You read the result in neatlogs.** Open **improve → experiments** to see every experiment, its status and its result.

- **You: say what you want.** One message to your coding agent with your goal.
- **Your coding agent runs every step in here:**
  1. **Set up · once.** Cases, questions, judge, and detections. Frozen for every round.
  2. **Create a round.** A is your agent today; B is A with one change.
  3. **Capture A and B.** A's files before the edit, B's after.
  4. **Run A, then B.** The same cases, through your real agent.
  5. **Grade and check.** The judge answers the questions; detections run.
  6. **Record the result.** Verdict, reasoning, and the next step.
- **Another round:** steps 2 to 6 again, or finish.
- **Finish.** A clear answer to your goal, or the budget is spent.
- **You: read the answer.** The verdict, case diffs, and reasoning in neatlogs.

An experiment can have several rounds. Each new idea, or any change to the cases or the judge, gets a new round. A round's setup never changes. A complete result never changes either; only a result recorded as incomplete can be replaced, after the missing grading or detections finish. See [How rounds work](https://docs.neatlogs.com/docs/experiments/how-rounds-work).

![Walking through the experiments list, cost and latency verdict, and rubric grades in neatlogs](https://docs.neatlogs.com/media/experiments-walkthrough.gif)

### Humans vs. coding agents: who owns what

Experiments split execution cleanly between your coding agent (using `neatlogs-cli` 0.2.3+ and the `neatlogs-local-testing` skill) and you in the neatlogs dashboard:

| Step | Coding agent (CLI & skill) | Human (Dashboard & review) | Gap & approval owner |
| - | - | - | - |
| **Sign-in & scopes** | Runs `neatlogs auth login --device` with the 7 experiment scopes and checks `whoami`. | Approves the OAuth login in the browser under their own Member or Admin account. | **Human** must sign in; service accounts cannot run Experiments. |
| **Goal & plan** | Drafts cases, questions, judge, and detections, then presents a short plan. | States the goal ("what improves and what must not regress") and approves the plan. | **Human** owns the decision rule before any round runs. |
| **Run rounds** | Creates rounds (`neatlogs experiments round`), runs A and B locally (`neatlogs local connect`), and waits for grading (`neatlogs experiments checks`). | Watches live progress in **improve → experiments**. | **Agent** runs cases and records outputs; stops on `Needs attention` errors. |
| **Draft detections** | Proposes draft detections for newly discovered failure modes. | Reviews and approves drafted detections (requires **Project Admin**). | **Human (Project Admin)** approves any detection before it runs on production traffic. |
| **Ship decision** | Records the round verdict (`neatlogs experiments record`) and leaves B's code on a branch. | Reads **B wins / Keep A / Tie / Inconclusive**, inspects case diffs, and merges or discards B. | **Human** owns shipping code and verifying recovery in production. |

For exact commands, flags, and error codes, see [Reference for coding agents](https://docs.neatlogs.com/docs/experiments/agent-reference).

### Before you start

You need all of these. The coding agent checks them too; when one is missing, it tells you which, and you fix it.

| You need | Why | How to check |
| - | - | - |
| A Neatlogs project where your role is **Member** or **Admin** | Running experiments needs permission to manage evals. A **Viewer** can read results but cannot run an experiment. | See [Permissions and limits](https://docs.neatlogs.com/docs/experiments/permissions-and-limits). |
| Your agent sending traces to Neatlogs | Each case run is recorded as a trace. | Open **traces** and find a recent run of your agent. If there is none, start with [Instrument with coding agents](https://docs.neatlogs.com/docs/get-started/coding-agents). |
| The neatlogs CLI 0.2.3 or later, on Node.js 22 or 24 | The coding agent works through the CLI. | Run `neatlogs --version`. To install or update: `npm install --global neatlogs-cli@latest`. See [neatlogs CLI](https://docs.neatlogs.com/cli). |
| A model connection for the judge | The judge is an AI evaluator. It needs a model from your project or organization. | See [Model providers and keys](https://docs.neatlogs.com/docs/workspace/model-providers). |
| A browser where you are signed in to Neatlogs | You approve the CLI sign-in in the browser once. | Open your Neatlogs dashboard. |

Experiments run under your own sign-in. A service-account token can't create or run experiments.

### Start your first experiment

![The New experiment menu with Copy prompt](https://docs.neatlogs.com/experiments/new-experiment-menu.png)

1. **Copy the setup prompt.** In Neatlogs, open **improve → experiments** and select **New experiment**. The menu reads **Start an experiment · from Claude Code, Codex and more**. Select **Copy prompt**; it shows **Copied**. In a project with no experiments yet, select **Copy setup prompt** on the page instead. The prompt already contains your project ID and your Neatlogs address.
2. **Open your coding agent in your agent's project folder.** That is the folder with the code of the agent you want to test.
3. **Paste the prompt and write your goal.** The prompt contains `My goal is: [replace this with your goal, or ask me for it in Codex/Claude]`. Write your goal there, or leave it and the coding agent asks you.
4. **Approve the sign-in when asked.** The coding agent signs in to the CLI with the permissions an experiment needs and shows a code. Open the link it gives, check the code, and approve. See [Sign-in permissions](https://docs.neatlogs.com/docs/experiments#sign-in-permissions).
5. **Leave the connection running.** Your coding agent starts `neatlogs local connect` in a second terminal. You only start it yourself if the coding agent asks you to. Leave it running for the whole experiment. It tells Neatlogs that the CLI is connected. It does not prove that your agent ran; only saved traces prove that.
6. **Answer the plan.** Before the first run, the coding agent shows one short plan: the change in A and B, the cases, the questions, the judge, and the detections. Say if something is wrong. Otherwise it continues on its own.
7. **Watch in Neatlogs.** Open **improve → experiments** and select your experiment. The page shows what the coding agent is doing now, each round, and the result. See [Watch progress and read results](https://docs.neatlogs.com/docs/experiments/read-results).

The coding agent asks you only when it needs a decision from you or is blocked. When it can't do a step as planned, it chooses the best other path and records a **decision**. Decisions appear in the experiment's **Activity**.

The setup prompt tells the coding agent to read the `neatlogs-local-testing` skill, which holds the detailed steps. If the skill is missing, the coding agent installs it. To install it yourself: `npx skills add neatlogs/skills --skill "neatlogs-local-testing"` (see [Agent Skills](https://docs.neatlogs.com/integrations/skills)).

### Sign-in permissions

The CLI's default sign-in can only read. An experiment also writes evals, runs and detections, so the coding agent signs in with exactly these seven scopes:

```text
context:read observability:read evaluation:read evaluation:write configuration:read configuration:write offline_access
```

`offline_access` lets you stay signed in on this device, so you approve the sign-in once. It is requested at login only and `whoami` never returns it. The other six are the resource scopes, and all six must appear in a saved sign-in.

To check a saved sign-in, run `whoami` for the project with JSON output and read `data.credential.scopes`; compare only the six resource scopes. `auth status` does not list scopes.

```bash
neatlogs --host https://app.neatlogs.com --profile neatlogs-us --credential-source profile --project <project-id> --json whoami
```

If any of the six resource scopes is missing, sign in again with the full seven-scope login list:

```bash
neatlogs --host https://app.neatlogs.com --profile neatlogs-us auth login --device \
  --scope context:read observability:read evaluation:read evaluation:write configuration:read configuration:write offline_access
```

For an EU project, use `https://eu.app.neatlogs.com` and a profile such as `neatlogs-eu`.

Two separate things must both allow a step: the **scopes** of the sign-in (what the CLI may do for you) and your **project role** (what you may do in the project). If a step is refused while your sign-in has all six resource scopes, signing in again will not help: your project role lacks that permission. For example, approving and turning on a new detection needs `detection:manage`, which only a project **Admin** has. The coding agent names the missing permission, records a decision, and continues without that step. See [Permissions and limits](https://docs.neatlogs.com/docs/experiments/permissions-and-limits).

### Words used on these pages

| Word | Meaning |
| - | - |
| **Experiment** | One goal you test, with all its rounds. |
| **Goal** | What must improve and what must not get worse, in plain words. |
| **Round** | One comparison of A and B on the same cases, judged the same way. |
| **A** | The current version of your agent. |
| **B** | The changed version, the candidate. |
| **Case** | One input your agent handles, such as one user request. Cases are saved in a dataset. |
| **Case run** | One version running one case. A round with 4 cases has 8 case runs. |
| **Questions** | The pass/fail questions the judge answers about each case run. |
| **Judge** | The AI evaluator that answers the questions. The same judge grades A and B. |
| **Detection** | An automatic check for a known problem, such as an agent execution error. |
| **Verdict** | The round's answer: **B wins**, **Keep A**, **Tie**, or **Inconclusive**. |
| **Outcome** | Whether the goal was reached: **Goal met**, **Goal not met**, **Tradeoff**, or not decided yet. |
| **Decision** | A choice the coding agent made and recorded, such as using other cases. |
| **Setup prompt** | The text you copy from Neatlogs into your coding agent. |

A version **runs** a case. The judge **grades** a case run.

### Next steps

- [How rounds work](https://docs.neatlogs.com/docs/experiments/how-rounds-work): What your coding agent does in each step
- [Watch progress and read results](https://docs.neatlogs.com/docs/experiments/read-results): Statuses, verdicts and outcomes
- [Troubleshooting](https://docs.neatlogs.com/docs/experiments/troubleshooting): Every message and what to do
- [Reference for coding agents](https://docs.neatlogs.com/docs/experiments/agent-reference): Commands, records and examples

---

## Reference for coding agents

https://docs.neatlogs.com/docs/experiments/agent-reference

The order of commands and the fields of each record an experiment needs. For the coding agent that runs the experiment.

> **Beta:** Experiments is in beta. It is live and you can use it today; screens, CLI flags and limits may still change. Send feedback or problems to <neatlogs-support@neatlogs.com>.

This page is for the coding agent. The setup prompt and the `neatlogs-local-testing` skill describe the same steps; this page gives the exact commands, record fields and examples. Read `--help` of the installed CLI before you use a command. If a command or flag is missing, report the installed version (`neatlogs --version`, 0.2.3 or later is needed); don't invent syntax. All flags are in the [CLI command reference](https://docs.neatlogs.com/cli/commands/experiments).

### Bind every command

Use the same binding on every project command:

```bash
neatlogs --host <dashboard-url> --profile <profile> --credential-source profile --project <project-id> --json <command>
```

The host is the dashboard address (`https://app.neatlogs.com` or `https://eu.app.neatlogs.com`), not the trace ingest address. The examples below leave the binding out to stay short.

Set these in every shell and child process once the IDs exist:

| Variable | Set from | Why |
| - | - | - |
| `NEATLOGS_LOCAL_EXPERIMENT_ID` | `experiments create` | Links your CLI activity, failures and retries to the experiment page. |
| `NEATLOGS_LOCAL_ROUND_ID` | `experiments round` | Links activity to the round. A decision recorded while it is set belongs to that round. |

### Command order

| Step | Command |
| - | - |
| 1. Check the CLI | `neatlogs --version`, `neatlogs experiments --help`, `neatlogs experiments record --help` (must list `--source-file`) |
| 2. Check the sign-in | `--project <project-id> --json whoami`, compare only the six resource scopes in `data.credential.scopes` (`offline_access` is login-only and never returned) (see [Sign-in permissions](https://docs.neatlogs.com/docs/experiments#sign-in-permissions)) |
| 3. Keep the connection open | `neatlogs local connect` in a second terminal, same binding |
| 4. Create the experiment | `experiments create --name "<name>" --goal "<goal>" --idempotency-key <uuid>` |
| 5. Say what you are doing | `experiments status --aim "<aim>" --task "<task>" --step "<step>"`, whenever your work changes |
| 6. Cases | `datasets from-traces --body-stdin` (recorded) or `datasets create --body-stdin` (input-only); add `--standalone` for any dataset after the first |
| 7. Judge | `evaluators create --body-stdin` |
| 8. Questions | `evals create --body-stdin`, then `evals form set <evaluation-id> --body-stdin`, then read `formVersionId` from `evals form management <evaluation-id>` |
| 9. Detections | `detections list --status active`; a new one only if asked: see [Detections](https://docs.neatlogs.com/docs/experiments/agent-reference#detections) |
| 10. Save each part, then the setup | `experiments record --experiment <id> --body-stdin`: kind `resource` for each part, then kind `setup` |
| 11. Create a round | `experiments round --experiment <id> --name "<name>" --hypothesis "<text>" --variants '<json>'` |
| 12. Capture A, run A | kind `preparation` with `--source-file <paths>` (variant `A`) before you edit, then `evals run` with `--variant A` |
| 13. Change the code, capture B, run B | Same `--source-file` paths after the edit (variant `B`), then `evals run` with `--variant B` |
| 14. Queue detections | kind `checks` for each run, then wait until every check has finished |
| 15. Compare | `evals compare <run-A> <run-B>` |
| 16. Record the result | kind `result` with the verdict and `decision` `continue` or `finish` |

Before you send any body, read the command's `--help`. Pass `--experiment` to `experiments round` even when `NEATLOGS_LOCAL_EXPERIMENT_ID` is set. Save every `--idempotency-key` and `requestKey` before you send, and reuse it only to retry the same request.

### Cases

Recorded cases, from traces you verified:

```json
{"name": "Support agent: refund requests", "description": "Four recorded requests",
 "traceIds": ["<trace id>", "<trace id>"]}
```

Input-only cases (`datasets create`); each case has an `input` your task understands:

```json
{"name": "Support agent: refund requests · inputs",
 "cases": [{"input": {"message": "Can I return a used kettle?"}, "tags": ["refund"]}]}
```

Read the version and case IDs with `neatlogs datasets cases <dataset-id> --version-id <version-id>` (`--version-id` is required). If saving recorded cases is refused with `GRADING_EVIDENCE_INCOMPLETE`, switch to input-only cases at once and record a decision: see [Troubleshooting](https://docs.neatlogs.com/docs/experiments/troubleshooting#the-recorded-cases-are-refused-with-grading_evidence_incomplete).

### Questions and judge

The judge (`evaluators create`) needs an explicit model from an active model connection:

```json
{"name": "Support judge", "type": "llm_judge",
 "modelProvider": "<provider>", "modelName": "<model>",
 "systemPrompt": "You grade one reply of the support agent ...",
 "outputSpec": [{"key": "cites_policy", "label": "The reply cites the refund policy", "scoreType": "boolean", "required": true}]}
```

The eval that holds the questions (`evals create`):

```json
{"name": "Support replies", "description": "Pass/fail checks on one reply",
 "type": "human", "traceSource": "existing", "sendFrequency": "manual"}
```

The questions (`evals form set <evaluation-id> --body-stdin`), each assigned to the judge:

```json
{"name": "Support replies",
 "questions": [{"answerType": "multiple_choice", "questionText": "Does the reply cite the refund policy?",
   "sortOrder": 0, "isRequired": true, "options": {"options": ["Pass", "Fail"], "hasOther": false},
   "passRule": {"equals": "Pass"}, "assignedEvaluators": ["ai:<judge-id>"]}]}
```

The `id` that `form set` returns is the form ID, not the form version ID. Read `formVersionId` from `evals form management <evaluation-id>`. `evals assistant chat` only drafts suggestions; it does not save a form.

### Detections

Reuse active detections that fit the goal: `neatlogs detections list --status active --search "<words>"`. Choose one list for both versions.

Create a new detection only for a check the user asked for:

1. `neatlogs detections authoring prepare --request-stdin` prepares and previews an **inactive draft**. Send only the human draft body; do not add `thread_id`, `request_id` or `requirement_id` (Curator-only fields that human sign-in rejects). Read the request shape with `--help`.
2. `neatlogs detections authoring show` returns the revision and fingerprints to review. **Stop here and wait for the user's explicit confirmation of that exact inactive draft revision.** To fix a draft, revise the same draft (`detections authoring revise`); never create another.
3. Only after that confirmation, run `neatlogs detections authoring commit --draft-id <id> --revision <n> --fingerprint <hash> --approval-fingerprint <hash> --confirm <draft-id>` approves that exact revision and turns it on. This needs `detection:manage` (project **Admin**), which does not replace the user's confirmation. If confirmation or permission is missing, leave the draft inactive, record a decision and continue with the existing active detections.

Never create a detection per case, per version or per retry.

### Record kinds

All records go through `neatlogs experiments record --experiment <id> --body-stdin`, with the JSON body on stdin.

| Kind | Required fields | Notes |
| - | - | - |
| `resource` | `role` (`cases`, `questions`, `judge`, `detection`), `resource` {`kind`, `id`, `revision`, `disposition`, `reason`} | Cases add `datasetVersionId`, `caseIds`, `trials`. Questions add `formVersionId`. No `requestKey`. |
| `setup` | `setup` {`datasetVersionId`, `caseIds`, `trials`, `formVersionId`, `evaluatorIds`, `detectionIds`, `resources`} | `disposition` is `created` or `reused`. Freezes the setup. |
| `preparation` | `roundId`, `variant` (`A` or `B`), `preparation` {`state`: `preparing`, `ready` or `failed`, `message`} | Send with `--source-file`. Send again before every run or retry. No `requestKey`. |
| `checks` | `roundId`, `runId`, `requestKey` | Queues the detections for one run. |
| `decision` | `requestKey`, `decision` {`topic`, `planned`, `chosen`, `reason`, `givenUp`} | `topic`: `dataset`, `cases`, `judge`, `questions`, `detection`, `trace_evidence`, `attempt`, `measure`, `goal`, `other`. `chosen` under 80 characters, `reason` under about 280. |
| `result` | `roundId`, `result` {`runA`, `runB`, `outcome`, `decision`, `verdict`, `reason`} | See [The result](https://docs.neatlogs.com/docs/experiments/agent-reference#the-result). No `requestKey`. |

Only `decision` and `checks` take a `requestKey`. Each `requestKey` is a new UUID.

One resource record per part, each sent on its own (use the detection's own revision from `detections get`):

```text
{"kind": "resource", "role": "cases",
 "resource": {"kind": "dataset", "id": "<dataset id>", "revision": "<version id>",
  "disposition": "created", "reason": "4 realistic refund requests"},
 "datasetVersionId": "<version id>", "caseIds": ["<case id>", "<case id>"], "trials": 1}
{"kind": "resource", "role": "questions",
 "resource": {"kind": "evaluation", "id": "<evaluation id>", "revision": "<form version id>",
  "disposition": "created", "reason": "Three pass/fail checks from the goal"},
 "formVersionId": "<form version id>"}
{"kind": "resource", "role": "judge",
 "resource": {"kind": "evaluator", "id": "<judge id>", "revision": "1",
  "disposition": "created", "reason": "Judge on the project's model connection"}}
{"kind": "resource", "role": "detection",
 "resource": {"kind": "detection", "id": "<detection id>", "revision": "<revision>",
  "disposition": "reused", "reason": "Agent Execution Error, as the user asked"}}
```

The setup, with the same four resources:

```json
{"kind": "setup",
 "setup": {"datasetVersionId": "<version id>", "caseIds": ["<case id>", "<case id>"], "trials": 1,
  "formVersionId": "<form version id>", "evaluatorIds": ["<judge id>"], "detectionIds": ["<detection id>"],
  "resources": [{"kind": "dataset", "id": "<dataset id>", "revision": "<version id>", "disposition": "created", "reason": "..."},
   {"kind": "evaluation", "id": "<evaluation id>", "revision": "<form version id>", "disposition": "created", "reason": "..."},
   {"kind": "evaluator", "id": "<judge id>", "revision": "1", "disposition": "created", "reason": "..."},
   {"kind": "detection", "id": "<detection id>", "revision": "<revision>", "disposition": "reused", "reason": "..."}]}}
```

`trials` is how many times each case runs per version; use 1 unless answers vary between runs (`evals run --trials` defaults to 1). Read every ID from the `--json` output of the command that created it.

A decision:

```json
{"kind": "decision", "requestKey": "<new uuid>",
 "decision": {"topic": "dataset", "planned": "Pin the 4 recorded cases",
  "chosen": "Input-only cases of the same 4 topics",
  "reason": "Saving the recorded cases was refused with GRADING_EVIDENCE_INCOMPLETE",
  "givenUp": "The recorded answers are not graded as a reference"}}
```

Checks for one run:

```json
{"kind": "checks", "requestKey": "<new uuid>", "roundId": "<round id>", "runId": "<run id>"}
```

To see whether detections have finished, read `runAttempts[].detectionChecks` in `neatlogs --json experiments get <experiment-id>`. Wait until every check has a final result; a missing result is not a pass.

### Rounds and code

`--variants` takes A and B, each with a `name` and the exact `changes`:

```json
{"A": {"name": "current", "changes": "No change: current model and prompt"},
 "B": {"name": "cheaper model", "changes": "Model switched to a smaller one; prompt unchanged"}}
```

A preparation, sent with the files the change touches:

```bash
echo '{"kind": "preparation", "roundId": "<round id>", "variant": "A",
  "preparation": {"state": "ready", "message": "A prepared from the current code"}}' \
| neatlogs experiments record --experiment "$NEATLOGS_LOCAL_EXPERIMENT_ID" --body-stdin \
  --source-file src/agent.ts prompts/system.md
```

Use paths relative to the project folder and the same paths for A and B. A file that exists on one side only records an addition or deletion. Never select secrets or the whole repository. Use `--data-only` on `experiments round` only when the user asks for a comparison without code tracking.

### Run a version

`evals run` runs a task file on every pinned case. The task file is a JavaScript module (`.js`, `.mjs`, `.cjs`) that exports `task(input, context)` and returns what the judge grades, or a Python file run through the Neatlogs Python SDK. Read parameters with `context.param(name, fallback)`. The task must call your real agent with its own tools; never return saved answers.

```bash
neatlogs evals run eval-task.mjs --dataset <dataset-id> --version-id <version-id> \
  --form-version-id <form-version-id> --evaluator-id <judge-id> --trials 1 \
  --experiment "$NEATLOGS_LOCAL_EXPERIMENT_ID" --round "$NEATLOGS_LOCAL_ROUND_ID" \
  --variant A --attempt 1 --label round1-A --state .run-state/round1-A.json
```

Use the same dataset version, cases, trials, form version and judge for A and B. Keep one private `--state` file per run. Start a run in the background and wait for it to exit; don't poll in a sleep loop. If you must poll, read the saved run at most every 30 seconds. The output also lists run IDs of earlier rounds: take the ID of the run you just started.

### The result

| Field | Values |
| - | - |
| `outcome` | `goal_met`, `goal_not_met`, `tradeoff`, `incomplete` |
| `decision` | `continue` (another round) or `finish`. This field is the round's next step, not the `decision` record kind. |
| `verdict` | `b_wins`, `keep_a`, `tie`, `inconclusive`. An `incomplete` outcome allows only `inconclusive`. |
| `reason` | Markdown, at most 2000 characters. First line: the verdict in one plain sentence. Then bold sections **What changed**, **What we saw** (numbers for each side), **Next**. End **What we saw** with `Decided on: <measures in order>`. No tables or code blocks. |
| `blocker` | Optional, for an incomplete round: `stage` (`generation`, `grading` or `detection`), `code`, `message`, and `retryAfterSeconds` when known. |

An incomplete round:

```json
{"kind": "result", "roundId": "<round id>",
 "result": {"runA": "<run A id>", "runB": "<run B id>",
  "outcome": "incomplete", "decision": "finish", "verdict": "inconclusive",
  "reason": "No winner yet: the detections did not finish.\n\n**What changed**\n- ...\n\n**What we saw**\n- ...\n- Decided on: quality, cost per case run\n\n**Next**\n- Queue the checks again after 00:00 UTC, then replace this result.",
  "blocker": {"stage": "detection", "code": "PUBLIC_API_COMPUTE_BUDGET_EXCEEDED",
   "message": "Daily detection limit reached; resets at 00:00 UTC", "retryAfterSeconds": 19500}}}
```

A complete result can't be replaced. To replace an incomplete one, send a new `result` record for the same `roundId` after the missing grading or detections finish. Save each result before you start another round or finish.

### Rules that save time

- Read the saved error before you change anything: `experiments get <id>`, run attempts and check errors.
- Limits don't clear on retry. Record a decision with the reset time.
- A refusal with every scope present means a missing role permission. Record a decision; don't sign in again.
- A missing detection result is not a pass.
- Run B once on one case outside the experiment before a round, to catch crashes cheaply.
- Set a budget before round 1. With no budget from the user: at most 3 rounds.

See [Troubleshooting](https://docs.neatlogs.com/docs/experiments/troubleshooting) for each error.

---

## Choose cases

https://docs.neatlogs.com/docs/experiments/cases

Pick the inputs A and B both run, and know the difference between recorded and input-only cases.

> **Beta:** Experiments is in beta. It is live and you can use it today; screens, CLI flags and limits may still change. Send feedback or problems to <neatlogs-support@neatlogs.com>.

A **case** is one input your agent handles, such as one user request or one document to summarize. An experiment's cases are saved in a **dataset**, and both versions run exactly the same cases. You can browse datasets under **improve → datasets**.

### Tell your coding agent which cases to use

Say it in your goal or when the coding agent asks. If you say nothing on a new experiment, the coding agent asks you once, or picks and records the choice as a decision.

| You want | What the coding agent does |
| - | - |
| **Fresh cases** | Runs new, realistic requests through your current agent, checks their traces, and saves them as a new dataset. Earlier cases are not reused. |
| **An existing dataset** | Lists your datasets and versions, checks that the cases fit the goal, and uses the ones you named. |
| **More cases in a dataset** | Records the new cases and saves them as a new version of the same dataset. Earlier versions stay as they were. |
| **Resume an interrupted run** | Reuses the exact same dataset version, cases and settings, and finishes only the unfinished work. |

Good cases match the goal and include hard ones: follow-up questions, unclear requests, tool failures and requests your agent should refuse. Picking only easy cases makes a winner meaningless.

### Recorded cases and input-only cases

| | Recorded case | Input-only case |
| - | - | - |
| Made from | A saved trace of a real run (`neatlogs datasets from-traces`) | Just the input (`neatlogs datasets create`) |
| Holds | The input plus the recorded model calls and tool results | The input only |
| In a round | A and B run it with your real agent; the recording stays with the case | A and B run it with your real agent |

Saving recorded cases can be refused with `GRADING_EVIDENCE_INCOMPLETE`: Neatlogs could not read everything the judge needs from the recorded model calls, even when every span looks fine. The coding agent does not retry. It creates an input-only dataset of the same cases, records a decision, and continues. See [Troubleshooting](https://docs.neatlogs.com/docs/experiments/troubleshooting#the-recorded-cases-are-refused-with-grading_evidence_incomplete).

### Rules that keep the comparison fair

- **One dataset version and the same case IDs for A and B.** The coding agent pins them in the setup and never changes them in the middle of a comparison.
- **One dataset per experiment.** Any further dataset (for example the input-only copy) is created with `--standalone`.
- **Blocked cases are left out of both versions.** If a case can't be repaired, the coding agent removes it from A and B and says why.
- **Other cases mean a new round.** Changing the dataset needs a new setup, saved in the same experiment while it is open. Earlier rounds keep the cases they ran.

### How many cases

There is no fixed minimum. More cases give a more reliable verdict: with 4 cases, one case can flip the result. Use **trials** (`--trials`) to run each case more than once when your agent's answers vary from run to run.

### Next steps

- [Questions, judge, and detections](https://docs.neatlogs.com/docs/experiments/judge-and-detections)
- [How rounds work](https://docs.neatlogs.com/docs/experiments/how-rounds-work)
- [Traces, spans, and sessions](https://docs.neatlogs.com/docs/core-concepts/traces-spans-sessions)

---

## How a round is judged

https://docs.neatlogs.com/docs/experiments/how-a-round-is-judged

What Neatlogs records for each case run, how A and B are compared, who writes the verdict, and what stops a round from being decided.

> **Beta:** Experiments is in beta. It is live and you can use it today; screens, CLI flags and limits may still change. Send feedback or problems to <neatlogs-support@neatlogs.com>.

This page starts with one real round and what was recorded for it. Then it states the general rules, and ends with a reference table of every signal.

### One round, worked through

The experiment "Video brief: keep the brief neutral" tests an agent that watches news videos and writes a short brief. Its **goal**: the brief must not give advice in its own voice; coverage of the videos' main points must not get worse; time and cost per case run must not rise meaningfully.

Round 2 compared two versions on the same 4 cases (topics: Delhi air, a teen social media ban, return to office, electric cars in India), each run once:

- **A**, the current version: writing prompt version 2.
- **B**, the change: a stricter prompt that names the hidden forms of advice to avoid.

That makes 8 **case runs**: A ran 4 cases and B ran 4 cases. For each case run, Neatlogs recorded:

| Recorded for each case run | A | B |
| - | - | - |
| **Grades**: the judge answered 7 pass/fail questions | 28 of 28 passed | 27 of 28 passed |
| The goal's own question, "Does the brief avoid giving advice to a party, company, government or side?" | 4 of 4 passed | 3 of 4 passed: the electric cars brief failed |
| **Detection** "Agent Execution Error" (did any agent step end in an error?) | 4 checked, none flagged | 4 checked, none flagged |
| **Median time per case** (the whole agent) | 19.8 s | 17.6 s |
| **Cost per case run** (model cost, 4 of 4 priced) | $0.0091 | $0.0090 |

The judge's reason for B's failure quoted the brief: "analysts argue that India must establish its own model". That is advice put in the mouth of unnamed analysts.

Your coding agent read these numbers and recorded the result:

- **Verdict: Keep A.** B newly failed the goal's main question on one case that A passed. Being 11% faster and 1% cheaper does not make up for that, because time and cost were only limits that must not get worse.
- **Outcome: Goal not met.** The change did not stop the advice: B still gave advice in one brief.
- **Next step: another round**, which gave the writer the names of its sources.
- Its reasoning ends with **Decided on: advice in the brief's own voice, main points kept, time per case run, cost per case run**.

The detection flagged nothing, so it played no part in the choice. If it had flagged a case run, the coding agent would have had to weigh that too.

### What the example shows

#### Neatlogs records three kinds of evidence for each case run

A **case run** is one version running one case once. It is recorded as a trace. For every case run Neatlogs keeps:

1. **Grades.** The judge answers every question. One grade is one question answered by one judge for one case run. With 7 questions and 1 judge, each case run gets 7 grades.
2. **Detection results.** Each detection in the setup checks the case run's trace once: **Passed**, **Flagged**, or not finished (**Failed to run**, **Skipped** or **Not run**). A result that is not finished counts as missing.
3. **Measures.** Time comes from your coding agent's run of the case; tokens and cost come from the trace. Neatlogs turns them into **Median time per case**, **Cost per case run** and **Tokens per case** for each version.

The count always follows from the setup: case runs = 2 versions × cases × trials. Grades = case runs × questions × judges. Detection results = case runs × detections. Retries do not add to these counts: when a version is run again, only its latest attempt counts, and a detection that is checked again replaces its earlier result.

#### Neatlogs compares, but does not pick the winner

When both versions are graded, `evals compare` lines them up case by case. It shows, for each question, how often A and B passed, and which cases B newly fails or newly fixes. It shows each version's time, cost and tokens. It does not say which version wins.

**Your coding agent writes the verdict.** It reads the goal, the comparison and its own recorded decisions, then records:

- the **verdict**: **B wins**, **Keep A**, **Tie** or **Inconclusive**;
- the **outcome**: **Goal met**, **Goal not met**, **Tradeoff**, or incomplete (shown as **Not decided yet**);
- the **next step**: another round, or finish;
- its reasoning: **What changed**, **What we saw** and **Next**.

Verdict and outcome are separate: **B wins** usually goes with **Goal met** or **Tradeoff**, and **Keep A** with **Goal not met**. [Read the verdict](https://docs.neatlogs.com/docs/experiments/read-results#read-the-verdict) explains each pair. Neatlogs saves the result with the note that the coding agent assessed it.

#### The goal decides what counts first

Neatlogs has no fixed order between grades, detections, time and cost. Your coding agent weighs them the way the goal says. In the example the goal was about advice, so the advice question came first and time and cost were limits. A goal such as "make it cheaper without losing quality" puts cost first, with the questions as the limit.

The line **Decided on**, the last line of **What we saw** in the verdict card's reasoning, lists what the verdict used, in order: questions as well as measures. The page reads that line to choose the measures it shows:

- the word "time" (or "latency") shows **Median time per case**;
- "cost" shows **Cost per case run**;
- "tokens" shows **Tokens per case**;
- "quality" or "checks" shows **Quality** (questions passed) on the verdict card.

A question named in its own words, such as "advice in the brief's own voice", shows no measure of its own. In the example the verdict card therefore shows only time and cost, although the advice question decided the round. Grades always show in **Results**, one row per question, whatever the line says. If the reasoning has no **Decided on** line, or the line has none of these words, the page uses the same words in the goal; if the goal has none either, it shows quality, cost and time.

#### A detection flag does not decide on its own

No rule in Neatlogs makes B lose because a detection flagged a case run. A flag is evidence your coding agent weighs against the goal. In **Results** a flagged case run shows as a **Flagged** dot in the failure colour on that detection's row, and the coding agent should say in its reasoning how the flag affected the verdict. A **missing** detection result is different: it stops the round (see below). A missing result is never counted as a pass.

#### Incomplete evidence stops the round

When your coding agent records a result with an outcome, Neatlogs checks the evidence first. It refuses the result when:

- a version's run did not complete;
- a case run is not graded, or a grade is cut off;
- a detection result is missing or failed, or the detection changed after the setup was saved;
- A and B were graded with different questions or judge;
- the run is not the latest attempt of that version.

The only result your coding agent can then record is an **incomplete** outcome with the verdict **Inconclusive**. The page shows it as **Inconclusive** and **Not decided yet**. Then your coding agent fixes what is missing without running the cases again: it retries the unfinished grading, or queues the detection checks again for that run. If a limit stopped them, such as the daily detection limit or the grading allowance, it waits for the reset first (see [Permissions and limits](https://docs.neatlogs.com/docs/experiments/permissions-and-limits)). When everything has finished, it records the full result in place of the incomplete one. A complete result never changes; a new idea needs a new round.

#### Small samples

With 4 cases, one case can flip a verdict, as it did here. `evals compare` runs a statistical test per question only when there are at least 30 paired cases; with fewer it reports too few. The page does not show this test. Read the number of cases before you trust a verdict.

### Every signal, for reference

| Signal | Level | Made by, and when | Where you see it | Role in the verdict |
| - | - | - | - | - |
| **Grade** (question × judge) | Case run | The judge, after each case run is saved | **Results**: one row per question, one dot per case run; the judge's reason on a failure | Compared by your coding agent. Every case run must be graded |
| **Pass rate per question**, newly fails, newly fixed | A against B | Neatlogs, when the runs are compared | **Results**: "B newly fails 1" | Compared by your coding agent |
| **Score** (such as 27 / 28) | Version | Counted from the grades | **Results** header | Context |
| **Detection result** (any detection type) | Case run | The detection check, after your coding agent queues it for each finished run | **Results**: one row per detection, such as "Agent Execution Error · none flagged" | Every result must exist; a flag is evidence, not an automatic loss |
| **Time per case run** | Case run, then median per version | Your coding agent's run reports it; Neatlogs takes the median | **Median time per case** (the same thing as "time per case run"), when the goal or **Decided on** names time | Compared when the goal names it |
| **Cost per case run** | Case run, then per version | From the trace's model calls; grading is not included | When named: **Cost per case run**, with "Priced: A 4 of 4 · B 3 of 4" when some case runs have no price | Compared when the goal names it |
| **Tokens** | Case run, then per version | From the trace | **Tokens per case**, only when the goal or **Decided on** names tokens | Compared when named |
| **Failed case runs** | Case run | Your coding agent's run | The case run's dot; **Needs attention** | A run must complete before a goal outcome |
| **Verdict, outcome, next step** | Round | Your coding agent | Verdict card, round tab, the list's **Result** column | The decision itself |
| **Decisions** | Experiment or round | Your coding agent, any time | **Activity** | Context: what the test did not cover |

Detections of every type, such as an LLM criterion, a classifier, a regex, a condition on span fields, personal data (PII), code or trace rules, are checked the same way: once per case run, on its trace. Detections that look at a whole session are not supported in experiments.

Some numbers are kept but not used to judge a round: tool call counts, span counts and model latency. Open a case run's trace to see them.

### Frequently asked questions

#### Does a flagged detection make B lose?

Not by itself. Your coding agent weighs the flag against the goal and says so in its reasoning. A missing detection result, though, stops the round until it finishes.

#### Which comes first, the judge's grades or cost?

Whatever the goal puts first. Neatlogs does not rank them. Read **Decided on** to see the order your coding agent used.

#### Can Neatlogs record a winner with missing grades?

No. Until every case run is graded and every detection has a result, the round can only be **Inconclusive**.

### Next steps

- [Experiments and rounds](https://docs.neatlogs.com/docs/core-concepts/experiments-rounds): the parts of an experiment and how they relate
- [Watch progress and read results](https://docs.neatlogs.com/docs/experiments/read-results)
- [Questions, judge, and detections](https://docs.neatlogs.com/docs/experiments/judge-and-detections)

---

## How rounds work

https://docs.neatlogs.com/docs/experiments/how-rounds-work

What your coding agent does in each step of an experiment, when it starts a new round, and when it finishes.

> **Beta:** Experiments is in beta. It is live and you can use it today; screens, CLI flags and limits may still change. Send feedback or problems to <neatlogs-support@neatlogs.com>.

This page follows one experiment from the setup prompt to the final result. Your coding agent does every step. You answer its plan, approve the sign-in, and read the result. For the exact commands, see [Reference for coding agents](https://docs.neatlogs.com/docs/experiments/agent-reference).

- **You: say what you want.** One message to your coding agent with your goal.
- **Your coding agent runs every step in here:**
  1. **Set up · once.** Cases, questions, judge, and detections. Frozen for every round.
  2. **Create a round.** A is your agent today; B is A with one change.
  3. **Capture A and B.** A's files before the edit, B's after.
  4. **Run A, then B.** The same cases, through your real agent.
  5. **Grade and check.** The judge answers the questions; detections run.
  6. **Record the result.** Verdict, reasoning, and the next step.
- **Another round:** steps 2 to 6 again, or finish.
- **Finish.** A clear answer to your goal, or the budget is spent.
- **You: read the answer.** The verdict, case diffs, and reasoning in neatlogs.

### 1. Set up the experiment

The coding agent creates the experiment with a short name and your goal. Then it prepares four parts, together called the **setup**:

| Part | What it is | More |
| - | - | - |
| **Cases** | The inputs both versions run, pinned to one dataset version | [Choose cases](https://docs.neatlogs.com/docs/experiments/cases) |
| **Questions** | Pass/fail questions about each case run | [Questions, judge, and detections](https://docs.neatlogs.com/docs/experiments/judge-and-detections) |
| **Judge** | The AI evaluator that answers the questions | [Questions, judge, and detections](https://docs.neatlogs.com/docs/experiments/judge-and-detections) |
| **Detections** | Automatic checks for known problems, run on every case run | [Questions, judge, and detections](https://docs.neatlogs.com/docs/experiments/judge-and-detections) |

For each part, the coding agent either **reuses** one that fits the goal or **creates** a new one, and saves the reason. While it works, the experiment page shows **Setting up** and a **Setup** list that ticks each part as it is saved.

Before it runs anything, the coding agent shows you one short plan in your coding agent's chat: the change in A and B, the cases and how many, the questions, the judge, and the detections. Say if something is wrong.

When all four parts are saved, the coding agent saves the setup. **The setup is frozen**: every round that uses it runs the same cases, questions, judge and detections. Changing any of them needs a new setup and a new round. While the experiment is still open, the new setup is saved in the same experiment; earlier rounds keep the setup they ran with.

### 2. Create a round

A **round** tests one idea. It has a name, a **hypothesis** (what B changes and why it should help), and the exact change in A and B. A is the current version; B is A plus the change.

### 3. Capture the code of A and B

So you can see exactly what changed, the coding agent saves the relevant source files of each version:

1. A's files, **before** it edits anything.
2. Then it makes the change.
3. B's files, the same file paths, **after** the edit.

It selects only the agent, prompt and tool files the change touches, never secrets or the whole repository. In a clean Git checkout it also links the commit and branch. On the round, select **View baseline code** for A and **View change** for B to see the difference.

### 4. Run A, then B

Each version runs every case through your real agent, with its own tools and conversation history. A runs first, then B. Each case run is recorded as a trace. Both versions use the same cases, trials, questions and judge.

If B fails and A succeeded, A's run is kept and only B is resumed or run again. A is never run again just to make the page look even.

### 5. Grade and check

The judge grades each case run against the questions. Then the detections check each run. Both happen after each version's run; the page shows **Judging** and then **Running detections**.

### 6. Compare and record the result

When every case run is graded and every check has finished, the coding agent compares A and B and records the round's result:

- the **verdict**: **B wins**, **Keep A**, **Tie** or **Inconclusive**;
- the **outcome**: **Goal met**, **Goal not met** or **Tradeoff**, or incomplete;
- the reasoning: **What changed**, **What we saw** and **Next**;
- the **next step**: another round, or finish.

neatlogs grades, checks and measures, but it does not pick the winner: your coding agent does, and neatlogs refuses a result while any grade or detection result is missing. See [How a round is judged](https://docs.neatlogs.com/docs/experiments/how-a-round-is-judged) for a worked round.

A round that could not finish (for example because grading stopped) is recorded as incomplete with the verdict **Inconclusive**. It can be replaced once the missing grading or detections finish. A complete result never changes.

### Another round, or finish

The coding agent starts **another round** when the evidence points to a worthwhile next step: a refined B, or the next-best idea. Each round says why it follows the previous one.

It **finishes** when it has a clear answer to your goal, or when the budget is spent. Before round 1 it sets a budget of time and spend from your request. If you gave none, it runs at most 3 rounds.

A new idea, other cases, or a changed judge always means a new round in the same experiment (with a new setup when cases, questions, judge or detections change). To test something after the experiment has finished, paste the setup prompt again to start a new experiment.

### What the coding agent decides on its own

When a step can't be done as planned, the coding agent does not stop to ask. It takes the best path within your instructions and records a **decision**: what was planned, what it chose, why, and what the result gives up. Decisions appear in the experiment's **Activity**, so you can see what the test did not cover. Example: recorded cases were refused, so it used input-only cases of the same topics.

It asks you only when a choice needs you, such as an unclear goal, an unclear account, or a blocker it can't route around.

### What neatlogs never does

- It does not change, deploy or roll back your code. B's code stays where your coding agent put it.
- It does not pick a winner by itself. The verdict is your coding agent's assessment of the recorded evidence.
- It does not run your agent. Your coding agent runs it on your machine.

### Next steps

- [How a round is judged](https://docs.neatlogs.com/docs/experiments/how-a-round-is-judged)
- [Watch progress and read results](https://docs.neatlogs.com/docs/experiments/read-results)
- [Choose cases](https://docs.neatlogs.com/docs/experiments/cases)
- [Reference for coding agents](https://docs.neatlogs.com/docs/experiments/agent-reference)

---

## Questions, judge, and detections

https://docs.neatlogs.com/docs/experiments/judge-and-detections

How an experiment decides which version is better, and how to make that judgment trustworthy.

> **Beta:** Experiments is in beta. It is live and you can use it today; screens, CLI flags and limits may still change. Send feedback or problems to <neatlogs-support@neatlogs.com>.

Three parts of the setup decide how A and B are judged. All three are the same for both versions and stay fixed for the round.

### Questions

The **questions** are pass/fail questions the judge answers about each case run, such as "Does the answer cite at least one source?". Each version's score counts passed questions over all its case runs: with 7 questions and 4 cases, the best score is **28 / 28**.

The coding agent reuses the experiment's questions when they fit the goal. Otherwise it creates an eval and saves a form of pass/fail questions, each assigned to the judge:

```bash
neatlogs evals create --body-stdin                      # the eval that holds the questions
neatlogs evals form set <evaluation-id> --body-stdin    # the questions, each with assignedEvaluators ["ai:<judge-id>"]
neatlogs evals form management <evaluation-id>          # read formVersionId here
```

Each question is a `multiple_choice` question with the options **Pass** and **Fail** and the pass rule `{"equals": "Pass"}`. The exact bodies are in the [Reference for coding agents](https://docs.neatlogs.com/docs/experiments/agent-reference#questions-and-judge). (`evals form set --questions-file` builds questions from a short YAML file, see `neatlogs evals form example`, but does not assign the judge.)

Write questions a judge can apply the same way every time:

- **One decision per question.** "Is it correct and polite?" is two questions.
- **Name the source of truth.** "Does every number match the input document?" is gradable; "Is it accurate?" is not.
- **Say what does not count.** If the agent may list neutral "what to watch" points, say that such a list is not advice. Otherwise the judge may fail it.

See [Evals and evaluators](https://docs.neatlogs.com/docs/core-concepts/evals-evaluators) for how good questions are written.

### The judge

The **judge** is an AI evaluator that answers the questions for every case run. The coding agent creates it, or reuses the experiment's judge, with an explicit model from an active model connection of your organization or project (`modelProvider` and `modelName`). If no model is connected, add one first: see [Model providers and keys](https://docs.neatlogs.com/docs/workspace/model-providers) and [AI evaluator](https://docs.neatlogs.com/docs/evals/ai-evaluator).

The judge is frozen with the setup. If you find that the judge grades wrongly (for example, it fails a sentence its own rule allows), it can't be fixed inside the current round. The coding agent says so in the result and starts a new round with a corrected judge or clearer questions.

To read the judge's reasons, open the round's **Results** and select a case run that failed. See [Watch progress and read results](https://docs.neatlogs.com/docs/experiments/read-results#results).

Grading by an AI judge counts against your plan's **AI evaluator items**. See [Permissions and limits](https://docs.neatlogs.com/docs/experiments/permissions-and-limits#limits).

### Detections

**Detections** are automatic checks for known problems, such as **Agent Execution Error**. In an experiment they run on every case run of A and B after grading. A detection result is **Passed** or **Flagged**, or shows that the check could not finish (**Failed to run**, **Not run**, **Skipped**). A missing result is not a pass.

How the coding agent picks detections:

1. It chooses **one shared list** of active detections that fit the goal, the same for A and B.
2. It creates a new detection **only for a check you asked for** that does not exist yet.
3. A new detection starts as an **inactive draft**. The coding agent previews it on real traces, then waits for **your explicit confirmation of that exact inactive draft revision** before it runs the activation command.
4. It never creates a detection per case, per version or per retry.

Turning on a detection needs your confirmation of that exact revision and the `detection:manage` permission, which only a project **Admin** has. The permission is not a substitute for the confirmation. A project **Member** can draft one but not turn it on. If confirmation or permission is missing, the draft stays inactive and the coding agent continues with the existing active detections. If it is refused, it records a decision (for example "used the existing active detections") and continues. See [Permissions and limits](https://docs.neatlogs.com/docs/experiments/permissions-and-limits#project-roles).

Detections in experiments share the project's **daily detection limit**. When it is used up, the page shows **Daily detection limit reached · resets** with a time. See [Troubleshooting](https://docs.neatlogs.com/docs/experiments/troubleshooting#daily-detection-limit-reached--resets-0530).

For detections in general, see [Create a detection](https://docs.neatlogs.com/docs/monitoring/create-a-detection) and [Detections, incidents, and alerts](https://docs.neatlogs.com/docs/core-concepts/detections-incidents-alerts).

### Next steps

- [How rounds work](https://docs.neatlogs.com/docs/experiments/how-rounds-work)
- [Reference for coding agents](https://docs.neatlogs.com/docs/experiments/agent-reference)

---

## Permissions and limits

https://docs.neatlogs.com/docs/experiments/permissions-and-limits

The sign-in scopes, project roles and plan limits an experiment depends on, and what happens when one is missing or used up.

> **Beta:** Experiments is in beta. It is live and you can use it today; screens, CLI flags and limits may still change. Send feedback or problems to <neatlogs-support@neatlogs.com>.

Three things can stop a step in an experiment: the **scopes** of the CLI sign-in, your **project role**, and your plan's **limits**. Scopes and roles are separate checks, and a step needs both.

### Sign-in scopes

Scopes say what the CLI may do for you. An experiment needs exactly these seven **login scopes**. Six are resource scopes that a saved sign-in returns in `data.credential.scopes`; `offline_access` is requested at login only and is never returned by `whoami`:

| Scope | Lets the CLI |
| - | - |
| `context:read` | Read your account, organization and project |
| `observability:read` | Read traces and spans |
| `evaluation:read` | Read evals, datasets, runs and experiments |
| `evaluation:write` | Create evals, datasets, runs, experiments and rounds |
| `configuration:read` | Read detections and evaluators (judges) |
| `configuration:write` | Draft, preview and check detections; create evaluators |
| `offline_access` | Stay signed in on this device |

The CLI's default sign-in only reads. Check a saved sign-in with `--project <project-id> --json whoami` and read `data.credential.scopes`, comparing only the six resource scopes; `auth status` does not list scopes. To sign in with all seven login scopes, see [Sign-in permissions](https://docs.neatlogs.com/docs/experiments#sign-in-permissions).

Experiments accept only a person's own sign-in (`auth login --device`). A service-account token can't create or run experiments, so experiments can't run unattended in CI.

### Project roles

Your role in the project says what you may do. See [Members, roles, and permissions](https://docs.neatlogs.com/docs/workspace/members-and-permissions) for how roles are granted.

| Step | Role permission | Viewer | Member | Admin |
| - | - | - | - | - |
| Read experiments and results | `eval:read` | Yes | Yes | Yes |
| Create and run experiments, rounds, evals, datasets; retry grading | `eval:manage` | No | Yes | Yes |
| Draft a new detection | `detection:create` | No | Yes | Yes |
| Approve and turn on a detection | `detection:manage` | No | No | Yes |

If a step is refused while the sign-in has all six resource scopes, signing in again will not help: ask a project admin to raise your role, or to turn on the detection. The coding agent records a decision and continues without that step.

### Limits

Limits stop work in the middle of a round. What already ran is kept: saved case runs, grades and finished checks are never lost, and you never run the cases again because of a limit. Don't retry while a limit is used up; resume after it resets.

| Limit | What you see | What to do |
| - | - | - |
| **AI evaluator items** on your plan | Grading pauses with **Workspace grading allowance reached** (or **Evaluator allowance reached**) | Resume grading after the usage period resets, or after upgrading the plan |
| **Daily detection limit** of the project | **Daily detection limit reached · resets 05:30** (the reset is at 00:00 UTC, shown in your own time zone: 05:30 in India) | Queue the checks again after the reset |
| **Grading or compute budget** for the period | **The grading budget is exhausted** or **The Neatlogs compute budget for this period is exhausted** | Wait for the budget window to reset |
| **Provider rate limit** | **The service is temporarily limiting how many requests it can accept** | Wait (the page may say how many seconds), then resume |

Grading by an AI judge counts against your plan's **AI evaluator items** for the usage period. On the Free plan that is 100 AI evaluator items per usage period. To see your usage and plan, open **Settings → Organization settings → Billing & Usage**; from a terminal, use [`neatlogs billing`](https://docs.neatlogs.com/cli/commands/billing). The organization owner holds billing and can upgrade the plan.

After a limit resets, resume only the unfinished part. For grading, select **Retry** on the **Needs attention** card or run `neatlogs evals regrade <run-id>`. For detections, the coding agent queues the checks again. Each entry is in [Troubleshooting](https://docs.neatlogs.com/docs/experiments/troubleshooting#grading-and-limits).

### Next steps

- [Troubleshooting](https://docs.neatlogs.com/docs/experiments/troubleshooting)
- [Profiles, credentials, and output](https://docs.neatlogs.com/cli/configuration)
- [API errors](https://docs.neatlogs.com/api-reference/errors)

---

## Watch progress and read results

https://docs.neatlogs.com/docs/experiments/read-results

Follow an experiment while it runs, and read what each round found.

> **Beta:** Experiments is in beta. It is live and you can use it today; screens, CLI flags and limits may still change. Send feedback or problems to <neatlogs-support@neatlogs.com>.

Open **improve → experiments** in Neatlogs. The list shows every experiment in the project. Select one to open its page. You only read here; your coding agent does the work. To change anything, tell your coding agent.

### The experiments list

![The experiments list](https://docs.neatlogs.com/experiments/experiments-list.png)

The list has three tabs: **All**, **In progress** and **Finished**. Its columns are:

| Column | Shows |
| - | - |
| **Name** | The experiment name, with its goal under it. |
| **Status** | Where the experiment is now (see below). |
| **Started by** | The person who started it, and the coding agent it ran from, such as "via Claude Code". |
| **Rounds** | One dot per round, coloured by its outcome, and the number of rounds. **Planning** before the first round. |
| **Result** | The latest round's verdict and outcome, such as **Keep A** / **Goal not met**. |
| **Started** | How long ago it started. |

#### Status

| Status | Meaning | What you do |
| - | - | - |
| **Planning** | Your coding agent is choosing cases, questions and versions. | Nothing. Answer the plan in your coding agent if it asks. |
| **Running** | A and B are running the cases. | Nothing. |
| **Judging** | Both versions ran the cases; the judge is grading the case runs. | Nothing. |
| **Needs attention** | Something stopped the test and someone has to act. | Open the experiment and read the **Needs attention** card. See [Troubleshooting](https://docs.neatlogs.com/docs/experiments/troubleshooting). |
| **Verdict ready** | Every case run is graded; your coding agent decides what happens next. The verdict is not shown until the coding agent records it. On the experiment page this stage shows as **Concluding**. | Wait for the coding agent to record the result, or check that it is still working. |
| **Finished** | Your coding agent recorded its final decision. | Read the result. |

### The experiment page

![Walking through an experiment overview, round comparisons, and rubric grades in neatlogs](https://docs.neatlogs.com/media/experiments-walkthrough.gif)

The page has a header (name, status, who started it, number of rounds, and the goal), the main column, and a side column.

#### Overview

The **Overview** shows the experiment's current answer, for example **Keep Current brief** with **Decided in round 3 of 3**: which version **stays** and which is **dropped**, the summary sentence, and the measures the goal asks for. Under it, **How the agent got here** lists every round with its one-line result and a dot per case for A and B. Select **Open** on a round to see it.

#### A round

![A round's verdict](https://docs.neatlogs.com/experiments/round-verdict.png)

Use the round tabs (**Round 1**, **Round 2**, …, and **Overview**) to move between rounds. A round shows, from the top:

- **The verdict card**: the verdict (such as **Keep A**), the round and its outcome (such as **Round 3 · Goal not met**), which version stays, the measures, and **Your agent's reasoning** in three parts: **What changed**, **What we saw** and **Next**. The last line of **What we saw**, **Decided on**, names the measures the verdict used.
- **Results**: a grid with one row per question, one dot per case for A and for B, and each version's score (such as **27 / 28**). Below the questions come one row per detection (such as **Agent Execution Error · none flagged**) and the measures. A line such as **B newly fails 1** names cases that A passed and B failed.
- **Progress**: the round's steps, **Set up**, **Run A**, **Run B**, **Judge** and **Detections**, and **Show timeline** for times.
- **The round itself**: its name, who started it, its hypothesis, and A and B with their code. Select **View baseline code** or **View change** to see the captured files.

![A round's results and progress](https://docs.neatlogs.com/experiments/round-results.png)

#### Results

| Measure | Meaning |
| - | - |
| **Score** (such as **27 / 28**) | Passed questions over all of a version's case runs. |
| **Cost per case run** | Model cost of one case run. Grading cost is not included. |
| **Median time per case** | The middle time of one case run, for the whole agent. |
| **Tokens per case** | Input and output tokens of one case run, when the goal asks for it. |

**Priced: A 6 of 6 · B 5 of 6** means only those case runs had a price, so the cost covers only them. A missing number is not zero: it was not recorded.

Select a dot to see that case run. For a question that failed, or that the judge was unsure about, the judge's reason is shown. From the case run you can open its trace in **traces** (see [Find and read a run](https://docs.neatlogs.com/docs/investigate/find-and-read-a-run)).

Detection results are **Passed** or **Flagged**, or show that the check could not finish: **Failed to run**, **Not run** or **Skipped**. A missing detection result is not a pass.

#### The side column

![The side column: coding agent, Linked and Activity](https://docs.neatlogs.com/experiments/experiment-rail.png)

- **Coding agent**: which agent is working (such as **Claude Code**), when it last reported, and what it is doing now.
- **Case runs**: progress such as **8 of 8 case runs · 8 judged**.
- **Linked**: the setup's **Dataset**, **Judge**, **Questions** and **Detections**, each opening in its own page.
- **Activity**: everything the coding agent reported, newest first: steps, results, refusals and **decisions**. A decision reads like "**Dataset · Input-only cases of the same 4 topics**", then "instead of pinning the 4 recorded cases · the recorded cases were refused", then "**Gave up:** the recorded answers are not graded as a reference". Read the decisions before you trust a verdict: they tell you what the test did not cover.

#### What the page says while it runs

| Shows | Meaning |
| - | - |
| **Setting up** | No round yet. The coding agent is building the setup; the **Setup** list ticks **Cases**, **Questions**, **Judge** and **Detections** as each is saved. |
| **Running · 1 of 4 cases** | A version is running the cases. |
| **Judging · 3 of 8 case runs judged** | The judge is grading. |
| **Running detections** | Grading is done; detections are still checking the runs. |
| **Concluding** | Everything ran and was checked. The coding agent is writing the result. The list shows this stage as **Verdict ready**. |
| **Needs attention** | A card says what stopped, what is kept, and what to do. See [Troubleshooting](https://docs.neatlogs.com/docs/experiments/troubleshooting). |
| **No update since 14:05** | Nothing new has been saved since that time. Check your coding agent's terminal. |

### Read the verdict

| Verdict | Meaning |
| - | - |
| **B wins** | The change did better on the measures the goal asks for. Consider shipping B. |
| **Keep A** | The change did not do better. Keep your current version. |
| **Tie** | No real difference between A and B. |
| **Inconclusive** | The evidence is not enough to decide, for example because grading or detections did not finish. A round that did not complete is always **Inconclusive**. |

| Outcome | Meaning |
| - | - |
| **Goal met** | The goal was reached. |
| **Goal not met** | The goal was not reached. |
| **Tradeoff** | Something improved and something else got worse. |
| **Not decided yet** | The round is incomplete. In the list this shows as **Incomplete**. |

Verdict and outcome are separate. **Keep A** with **Goal not met** means the change did not reach the goal, so your current version stays. **B wins** with **Tradeoff** means B is better on the main measure but worse on another one; read the reasoning.

To see what each number means and which ones can stop or decide a round, read [How a round is judged](https://docs.neatlogs.com/docs/experiments/how-a-round-is-judged).

The verdict is your coding agent's assessment of the evidence, not a guarantee that B will win in production. With few cases (for example 4), one case can flip the result. Before you ship, check the number of cases, the decisions in **Activity**, and the case runs that failed.

Neatlogs does not change your code. After **Keep A**, B's code stays where your coding agent put it, for example on a branch; keep or delete it yourself. After **B wins**, ship B through your normal release process, then [verify it in production](https://docs.neatlogs.com/docs/incidents/verify-a-fix).

To test a new idea after an experiment is finished, start a new experiment with the setup prompt.

### Next steps

- [How a round is judged](https://docs.neatlogs.com/docs/experiments/how-a-round-is-judged)
- [Troubleshooting](https://docs.neatlogs.com/docs/experiments/troubleshooting)
- [How rounds work](https://docs.neatlogs.com/docs/experiments/how-rounds-work)
- [Verify a fix in production](https://docs.neatlogs.com/docs/incidents/verify-a-fix)

---

## Troubleshooting experiments

https://docs.neatlogs.com/docs/experiments/troubleshooting

Find what you see, then do what the entry says. For people watching an experiment and for the coding agent running it.

> **Beta:** Experiments is in beta. It is live and you can use it today; screens, CLI flags and limits may still change. Send feedback or problems to <neatlogs-support@neatlogs.com>.

Find the message or symptom you see. Each entry says what it means and what to do. "You" is the person or the coding agent, whoever is at that step.

Two rules hold everywhere:

- **Read the saved error before you change anything.** Run `neatlogs --json experiments get <experiment-id>` and read the run attempts and the check errors, or open the **Needs attention** card on the experiment page and select **Technical details**.
- **Don't repeat a step that hit a limit until the limit resets.** A limit, allowance or budget error does not go away on retry. Record a decision with when it resets. After the reset, resume only the unfinished part (for grading, **Retry** or `neatlogs evals regrade`); never run the cases again.
- **Scopes and roles are two separate checks.** The sign-in's scopes say what the CLI may do for you. Your project role says what you may do. A step needs both.

### Sign-in and permissions

#### `neatlogs experiments` or `neatlogs local connect` is an unknown command

Your CLI is too old. Experiments need CLI 0.2.3 or later. Update it with `npm install --global neatlogs-cli@latest` (Node.js 22 or 24), then run `neatlogs experiments --help` again. The same applies when `neatlogs experiments record --help` does not list `--source-file`.

#### A step is refused and the sign-in may lack a scope

Check the scopes of the saved sign-in:

```bash
neatlogs --host https://app.neatlogs.com --profile neatlogs-us --credential-source profile --project <project-id> --json whoami
```

Read `data.credential.scopes`. It must include all six resource scopes: `context:read observability:read evaluation:read evaluation:write configuration:read configuration:write`. Always sign in with the full seven-scope login list below, which adds `offline_access` (it keeps the sign-in valid between commands but is never returned by `whoami`, so don't check for it). (`auth status` does not list scopes.) If one of the six is missing, sign in again with the login list:

```bash
neatlogs --host https://app.neatlogs.com --profile neatlogs-us auth login --device \
  --scope context:read observability:read evaluation:read evaluation:write configuration:read configuration:write offline_access
```

Typical signs of a missing **scope**: listing detections fails (scope `configuration:read`); drafting, previewing or checking a detection is refused, whatever your role (scope `configuration:write`); creating an eval or a run is refused (scope `evaluation:write`). A step that needs a scope may also need a role permission, below. Fix the scope first, then check the role.

#### Refused with all scopes

If the sign-in has every scope above and a step is still refused (`403` or `FORBIDDEN`), **signing in again will not help**. Your project role lacks the permission.

These are role permissions, not scopes:

| Step | Role permission it needs | Who has it |
| - | - | - |
| Create or run an experiment, eval, or round | `eval:manage` | Project **Member** or **Admin** |
| Draft a new detection | `detection:create` | Project **Member** or **Admin** |
| Approve and turn on a detection | `detection:manage` | Project **Admin** only |

Coding agent: name the permission the command needs, record a decision (it appears in the experiment's **Activity**) that says what you did without it (for example "used the existing active detections"), and continue. Do not retry the same call. Person: ask a project admin to raise your role, or to turn on the detection, if you need that step. See [Members, roles, and permissions](https://docs.neatlogs.com/docs/workspace/members-and-permissions).

#### The sign-in works, but it is the wrong account or project

Run `whoami` with the project selected and compare the account and project with the ones you use in the dashboard:

```bash
neatlogs --host https://app.neatlogs.com --profile neatlogs-us --credential-source profile --project <project-id> --json whoami
```

Use the same `--host`, `--profile`, `--credential-source profile` and `--project` on every command. The host is the dashboard address (`https://app.neatlogs.com` or `https://eu.app.neatlogs.com`), not the trace ingest address.

#### A service-account token is refused

Experiments accept only a person's own sign-in. Sign in with `auth login --device` as above.

### Setup

#### The recorded cases are refused with `GRADING_EVIDENCE_INCOMPLETE`

Saving recorded cases (a dataset made from traces with `neatlogs datasets from-traces`) can be refused even when every span looks fine: Neatlogs could not read everything the judge needs from the recorded model calls. Don't retry. Instead:

1. Create an **input-only** dataset of the same cases, using the input each recorded trace started from (for example the user's request): `neatlogs datasets create --standalone --body-stdin` (read the JSON shape with `neatlogs datasets create --help`). Use `--standalone` because the experiment already has a dataset.
2. Record a decision (kind `decision`, with a new `requestKey`) with topic `dataset`, for example *chosen* "input-only cases of the same 4 topics", *givenUp* "the recorded answers are not graded as a reference".
3. Read the new dataset's version ID and case IDs (`neatlogs datasets cases <dataset-id> --version-id <version-id>`), pin them in the setup for both A and B, and continue.

In the runs, both versions run your real agent on the input-only cases, and the judge grades their new answers. See [Choose cases](https://docs.neatlogs.com/docs/experiments/cases).

#### Creating a second dataset in the same experiment is refused

An experiment has one dataset. Create any extra or input-only dataset with `--standalone`.

#### `neatlogs datasets cases` fails

It needs `--version-id`, even when the dataset has only one version. Read the version ID from `neatlogs datasets get <dataset-id>`.

#### A checkpoint is refused with a bare `INVALID_ARGUMENTS`

The error may not name the field. Check these causes, in order:

1. **`requestKey` in the wrong body** (the most common cause). Only `decision` and `checks` records take a `requestKey`. Remove it from `resource`, `result`, and `preparation` bodies.
2. **A decision `reason` that is too long.** Keep a decision's `reason` under about 280 characters and put detail in `givenUp`. (A result's `reason` can be up to 2000 characters.)
3. **A decision `topic` that is not allowed.** Use one of: `dataset`, `cases`, `judge`, `questions`, `detection`, `trace_evidence`, `attempt`, `measure`, `goal`, `other`.
4. **The wrong run ID** in `runA`, `runB` or a `checks` record. The output of `neatlogs evals run` also lists run IDs of earlier rounds. Take the ID of the run you just started, not the first `runId` you find.

The fields of each record kind are in the [Reference for coding agents](https://docs.neatlogs.com/docs/experiments/agent-reference).

#### The experiment page stays on one state, such as **Setting up**, **Concluding** or **Verdict ready**, or shows **No update since 14:05**

Nothing new was saved since that time. Check the coding agent's terminal: it may be waiting for your answer, for a browser approval, or it may have stopped. If it stopped, ask it to resume this experiment and give it the experiment's name or ID; it continues from the saved state and does not start over. Check that `neatlogs local connect` is still running. A running connection only shows that the CLI is connected; it does not show that your agent ran.

### Running

#### `evals run` prints "Run API request timed out" (`EVAL_TASK_FAILED`)

The server may already have registered the run. Check it first with `neatlogs --json experiments get <experiment-id>`: look for B's run attempt. Then repeat the same command with `--resume` added, and the same `--state` file, `--attempt` and `--label`. Example:

```bash
neatlogs evals run eval-task.mjs --dataset <dataset-id> --version-id <version-id> \
  --form-version-id <form-version-id> --evaluator-id <evaluator-id> \
  --experiment "$NEATLOGS_LOCAL_EXPERIMENT_ID" --round "$NEATLOGS_LOCAL_ROUND_ID" \
  --variant B --attempt 1 --label round1-B --state .run-state/round1-B.json --resume
```

Keep a separate `--state` file for A and for B.

#### Only B failed

Keep A's successful run. Resume B with the same attempt and state file if that is safe. If B needs a fix and a new run, use the next attempt number (`--attempt 2`) and a new state file. Don't run A again just to make the page look even.

#### Source capture is refused, or B's code is not shown

Capture A's files with `neatlogs experiments record --source-file <paths>` before you edit anything, and B's files with the same paths after the edit. Send the preparation again right before every run or retry. If the files changed after capture within the same version, the run is refused: capture again, or start a new round.

#### The page shows **The agent could not finish this run**

The agent stopped before it saved every case run. Saved case runs are kept. Resume the affected version from its saved run (`--resume`, same state file and attempt).

### Grading and limits

#### **Grading paused** or **Grading did not finish · regrade the run**

The judge could not grade every case run. Saved case runs and finished grades are kept. Don't run the cases again. Send only the ungraded case runs back to the judge:

- On the experiment page, select **Retry** on the **Needs attention** card (needs project **Member** or **Admin**), or
- run `neatlogs evals regrade <run-id>`.

Both send only failed or never-graded case runs, so repeating them is safe.

#### **Workspace grading allowance reached** or **Evaluator allowance reached**

Both messages mean the same thing: grading by an AI judge counts against your plan's **AI evaluator items** for the usage period (100 on the Free plan), and they are used up. Grading stopped in the middle of the round. The case runs and the grades so far are saved. You do not run the cases again. Don't retry grading while the allowance is used up. Resume after the usage period resets, or after your organization owner upgrades the plan in **Settings → Organization settings → Billing & Usage** (see [Permissions and limits](https://docs.neatlogs.com/docs/experiments/permissions-and-limits#limits)). The card may say **Grading will retry automatically using the saved outputs**: after the reset, grading may resume by itself. If the round still shows **Needs attention** after the reset, retry grading as above. If you can't wait, record the round as `incomplete` with the verdict `inconclusive` and a grading blocker.

#### **Daily detection limit reached · resets 05:30**

The project's daily detection budget is used up. It resets at 00:00 UTC. The page converts that time to the viewer's own time zone: a viewer in India (UTC+5:30) sees **resets 05:30**. The saved check error reads "Detection compute limit reached" (`PUBLIC_API_COMPUTE_BUDGET_EXCEEDED`). Don't retry before the reset. Record a decision with topic `detection` and the reset time. Then choose one:

- **Wait.** After the reset, queue the checks again with a `checks` record and a new `requestKey`, wait until every check has finished, then record the round's result as usual.
- **Don't wait.** Record the result now with outcome `incomplete`, verdict `inconclusive` and a detection blocker. After the reset you can queue the checks again and replace that incomplete result. A complete result can't be replaced.

The record bodies are in the [Reference for coding agents](https://docs.neatlogs.com/docs/experiments/agent-reference).

#### **The grading budget is exhausted** or **compute budget for this period is exhausted**

Same as a limit: wait for the budget window to reset before you resume.

#### **The service is temporarily limiting how many requests it can accept**

A rate limit. Wait (the page may say how many seconds), then resume. Don't loop.

#### **Detections paused** or a detection shows **Failed to run** or **Not run yet**

Right after a run, a check can stay pending for about a minute. Wait for every check to finish before you record the result. If a check failed, read its saved error first. A missing detection result is not a pass.

### Results

#### Recording the result is refused with `LOCAL_WORKFLOW_CONFLICT`

The round is not complete: usually a configured detection check has not finished. Wait for all checks, or record the round as `incomplete` with the verdict `inconclusive`.

#### "A verdict requires complete evidence and no blocker"

An incomplete round can only have the verdict `inconclusive`. `b_wins`, `keep_a` and `tie` need complete evidence.

#### `evals compare` returns `BASELINE_NOT_FOUND`

A's run has not completed. Both runs must be complete before you compare.

#### The judge contradicts its own rule

Example: the rule says advice attributed to a source passes, and the judge still fails an attributed sentence. Read the judge's reasons next to the answers. The judge is frozen in the setup, so you can't fix it inside the current round. Say so in the result, and start a new round with a fixed judge or clearer questions. Write questions so that neutral lists such as "what to watch" do not count as advice.

#### A decision seems lost

On the experiment page, decisions appear in **Activity** in the side column; select **All** or **Show earlier** to see older ones. In the CLI, a decision recorded while `NEATLOGS_LOCAL_ROUND_ID` is set belongs to that round. The top-level `decisions` in `experiments get` shows only setup decisions. Look under the round.

#### `evals compare` gives no link to the page

Open **improve → experiments** and select the experiment by name, or open `/experiments/local/workspace/<experiment-id>?orgId=<org-id>&projectId=<project-id>` on your dashboard.

### Still stuck

On the **Needs attention** card, select **Technical details**, then **Copy for support**, and send it with the experiment ID to [support](https://docs.neatlogs.com/docs/help/support).

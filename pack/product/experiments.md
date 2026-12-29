# Experiments
"I have an idea to make my agent better. Is the new version really better, or does it only look better?"

There are TWO kinds. Do not mix them up in one sentence.
- **Local experiment** (in the public docs, beta): your coding agent runs both versions on your own machine. Neatlogs keeps the evidence.
- **Sandbox experiment** (NOT in the public docs, behind a switch): Neatlogs runs your agent in its own sandbox, tries ideas and proves the best one on hidden cases. Public status: Not confirmed. Ask the team before you announce it.

## Who uses it and why
- Engineers who want to change a prompt, a model or code and need proof first.
- Teams who fixed a bug and want to know that nothing else broke.

## How it works for the user
**Local (public)**
1. On Experiments, click "New experiment". A small panel "Start an experiment" has "Copy prompt". Paste it into Claude Code, Codex or another coding agent, in the agent's project folder.
2. The coding agent picks cases, writes the questions to judge by and freezes them. A is the agent today, B is A plus one change.
3. It runs A, then B. A judge grades each answer. Detections look for known problems.
4. The coding agent writes the verdict: "B wins", "Keep A", "Tie" or "Inconclusive". The goal reads "Goal met", "Goal not met" or "Tradeoff".
5. Another round, or stop. The default is at most 3 rounds.

**Sandbox (ask before public use)**
1. Connect the code: a GitHub repository or an uploaded folder. This makes an "environment". It reads "Ready" when it can run.
2. Write the goal in the box "What should your agent get better at?". You can add what must not get worse, a budget, a time limit, and who writes the ideas ("Neatlogs" or "Your coding agent"). Then "Start experiment".
3. A tree grows from left to right: "Baseline", then rounds of ideas. Each idea is a card with a score on the *practice cases*, for example 6 of 7. The best is "kept"; others can be "crashed" or "same as another".
4. The best idea meets the *hidden cases*: cases it has never seen. The "Proof" card shows it beside "Your agent today".
5. The right side shows the "Result": "Proven", "Better, not proven", "No better", or that the agent couldn't run. Below it: "Money", "Time", "Setup", "Activity".
6. "Open pull request" sends the fix to GitHub for review. For an uploaded folder you download the fix.

## How it works behind the scenes
Internal: for answering the team only, never in public content.
- Sandbox: each version runs alone in an isolated sandbox. The part that writes ideas never sees the hidden cases. The tests are frozen before the first idea.
- An idea is kept only if it does better on the practice cases. The hidden proof uses a sign test: it counts cases fixed and cases broken. Part of the budget is held back for this proof.
- The switch is SANDBOX_TESTING_ENABLED on the server. When it is off, "environments" is not in the sidebar.
- Local: needs the Neatlogs CLI (0.2.3 or newer, Node 22 or 24) and a person's own sign-in. Up to 100 cases for a setup.

## Where it is
- /experiments: sidebar, group "improve", "experiments" with a "beta" badge. Tabs "All", "In progress", "Finished". Search box "Search loaded experiments".
- /experiments/sandbox/<id> is one sandbox experiment. /experiments/local/workspace/<id> is a local one. /experiments/new writes a sandbox goal.
- /environments lists the connected agents (only when sandbox testing is on).
- Old pages: /experiments/ab-tests and /experiments/runs. In newer code they are old addresses for this same feature; in the older code they only say "coming soon". Never record them.
- Empty: "No experiments yet", "No experiments in progress", "No finished experiments yet". Trouble: "Needs attention" with "Retry". Viewers can look but not start.

## What is worth showing in a video
1. The tree growing from one baseline to several ideas: many tries, not one guess.
2. A crashed or weaker idea beside the kept one: bad ideas are dropped with evidence.
3. The Proof card, today against the winner on hidden cases: it did not just learn the test.
4. The green word "Proven" with "fixed" and "broke": a clear answer, and nothing else got worse.
5. The pull request line: the result is a change a person can review.
6. "Money" and "Time": it stays inside the limits you set.

## Record it
Rows depend on the project. Choose a finished sandbox experiment first and, better, open its own address. Never click "Start experiment", "Open pull request", "Stop experiment", "Connect GitHub" or "Start".

```json
[
 {"name": "experiments-list", "shows": "All experiments with status and result", "steps": [{"project": "sandbox experiments"}, {"open": "/experiments"}, {"wait": "Finished"}, {"pause": 2}, {"click": "Finished"}, {"pause": 2.5}]},
 {"name": "open-an-experiment", "shows": "A finished experiment that was proven: the versions, the result and what it costs", "steps": [{"project": "sandbox experiments"}, {"open": "/experiments"}, {"wait": "Finished"}, {"click": "Finished"}, {"pause": 1}, {"click": "Proven"}, {"wait": "Baseline"}, {"pause": 2}, {"look": "Result"}, {"pause": 2.5}, {"look": "Money"}, {"pause": 2}]},
 {"name": "write-a-goal", "shows": "Typing what the agent should get better at. Stops before Start experiment", "steps": [{"project": "sandbox experiments"}, {"open": "/experiments/new"}, {"wait": "Start experiment"}, {"type": "Give loyalty members the right return window", "into": "What should your agent get better at?"}, {"pause": 2.5}]},
 {"name": "start-from-coding-agent", "shows": "The panel with the prompt for your own coding agent. Stops before Copy prompt", "steps": [{"project": "sandbox experiments"}, {"open": "/experiments"}, {"wait": "New experiment"}, {"click": "New experiment"}, {"wait": "Start an experiment"}, {"pause": 2.5}, {"press": "Escape"}]}
]
```
Notes: the project "sandbox experiments" has 26 of them. In open-an-experiment, choose a row whose status is "Proven"; a row that "already meets the goal" has only a baseline. The parts of the page are Result, Money, Time, Setup and Activity. write-a-goal needs sandbox testing on and a ready environment. Saved real screens exist: experiment-race.mp4 and experiment-proven.jpg.

## Never claim
- Local: Neatlogs does not run your agent, change your code or pick the winner. Your coding agent does.
- Never say it deploys or merges anything. A person reviews the pull request.
- "Proven" means proven on those hidden cases, not that the agent is perfect. "6 of 10" still has 4 failing.
- With few cases, one case can flip the result. Do not call it statistically certain.
- Not every experiment finds a better version. "No better" is a normal, honest result.
- The saved run (0% to 60% on 10 hidden cases, $1.27, 45 min) is our own test project. It is not a customer or a benchmark. Never say a person started it, and never say it always starts by itself.
- Experiments is beta. Say so.

## Sources
- Docs: experiments.md (local only), company.md, screens/index.json. The word "sandbox" for experiments is not in the docs.
- Code: the labels come from a NEWER local copy of the app (fx-ungraded), because the older branch has only placeholders: src/config/navigation.ts; src/app/(app)/experiments/_components (ab-test-story-list, sandbox-way-in, canvas), sandbox/[experimentId], local/workspace/[experimentId], new/_libs/goal-composer-model.ts; src/app/(app)/environments; src/features/sandbox, src/features/experiment-story; backend/src/middleware/sandbox-rate-limit.ts.
- Not checked on the live dev site.

# Words people meet in neatlogs
One plain sentence per word. Sources: `pack/docs`, `pack/company.md`, `pack/voice.md`, and the app code for the sandbox words.

## Watching a run
- **Agent:** software that uses an AI model to do a task, often in several steps and with tools.
- **Trace:** one complete run of an agent, from the request to the final answer.
- **Span:** one step inside a trace, such as a model call, a tool call or a search.
- **Root span:** the first, outer step that holds all the others.
- **Session:** several traces that belong to one conversation, linked by a session ID the app sends.
- **Workflow:** the name for one job your agent does, used to filter traces.
- **End user:** the person or account who used the agent.
- **Metadata / tags:** extra labels you send with a trace so you can find it later.
- **Token:** a small piece of text that a model reads or writes and that you pay for.
- **Latency:** how long a run or step took. **P95** means 95 of 100 runs were at least this fast.
- **Replay ("Watch replay"):** plays the steps of one run in time order. It does not record a screen.
- **Import:** brings your old traces over from another tool.
- **SDK:** the small code library you add to your agent so it sends traces.
- **MCP:** a standard way for coding tools to talk to neatlogs.
- **CLI:** neatlogs commands you or your coding agent type in a terminal.
- **PII:** personal data such as names, emails and phone numbers. **Redaction** removes it.

## Finding problems
- **Detection:** a check that runs on finished traces and marks the ones that match.
- **Match (or hit):** one trace, step or session that a detection marked. It is a sign, not proof.
- **Trace Rules, Conditions, Regex, PII, Classifier, Decision Model, Code:** the kinds of detection, from simple rules to an AI decision.
- **Backfill:** running a new detection on the last 14 days of traces.
- **Alert:** a rule that tells people when something happens too often, too much, or not at all.
- **Severity:** how serious an alert is: Critical, Warning or Info.
- **Cooldown:** the quiet time before the same alert can be sent again.
- **Incident:** one real problem, made from many runs that failed in the same way.
- **Priority:** how important an incident is: Critical, High, Medium or Low.
- **Noticed, Confirmed, Investigated:** the stages of an incident: seen, real, and looked into.
- **Investigation:** the work that compares failed and good runs to find the cause.
- **Possible cause:** a likely reason that is not proven yet.
- **Root cause:** the reason the failure happens, with evidence.
- **No cause found:** the evidence did not point to one reason. This is a valid result.
- **Evidence:** the exact traces and steps behind a statement.
- **Fix in / Copy context:** sends the incident and its suggested fix to your coding tool, or copies it as text.
- **Daily digest:** a short daily summary of what happened in a project.

## Judging quality
- **Eval:** a check of real runs against a clear question, answered by people, AI or both.
- **Evaluator:** who or what answers the question: a person, an AI judge, or code where that is turned on.
- **LLM judge:** an AI that reads the run once and answers.
- **Agent judge:** an AI that can look things up (read only) before it answers.
- **Rubric:** the written rules a judge follows.
- **Verdict:** the answer, such as pass or fail.
- **Calibration:** comparing an AI judge with people before you trust it alone.
- **Dataset:** a saved, fixed set of test cases. A change makes a new version.
- **Case:** one input used for testing, often copied from a real run.
- **Outcome (on a case):** a note that says what a good answer looks like.

## Trying a change: local experiments (public docs, beta)
- **Experiment:** a test of whether a changed agent is better, before you ship it.
- **Goal:** what must get better, and what must not get worse.
- **A and B:** A is your agent today. B is the same agent with one change.
- **Hypothesis:** what B changes and why it should help.
- **Round:** one comparison of A and B on the same cases.
- **Trial:** one repeat of a case, because agents can answer differently each time.
- **Grade:** pass or fail on one question for one case.
- **B wins, Keep A, Tie, Inconclusive:** the possible answers of a round.
- **Goal met, Goal not met, Tradeoff, Not decided yet:** what the round means for your goal.

## Trying a change: sandbox experiments (not in the public docs)
Check with the team before you use these in public. See `system.md`.
- **Sandbox:** a separate, closed machine where neatlogs runs a copy of your agent.
- **Your agent today:** the agent as it is now. Every idea is compared with it.
- **Idea:** one possible change to the agent. Older code calls it a candidate.
- **Practice case:** a case used to try ideas.
- **Hidden case:** a case the idea maker never sees, kept for the final proof. Code calls it held-out.
- **Fixed / broke:** cases that failed before and pass now, and cases that passed before and fail now.
- **Guard:** something that must not get worse while you chase the goal.
- **Proven:** the idea passed the final test on hidden cases. It does not mean "perfect" or "live".
- **Better, not proven:** the idea looks better, but there is not enough proof.
- **Pull request:** a proposed code change that a person reads and merges. Open does not mean released.

## Say this, not that (public content)
| Do not say | Say | Source |
|---|---|---|
| Neatlogs, NeatLogs | neatlogs, always lowercase | voice.md |
| observability platform, "evals & observability" | AI agent evals, monitoring & debugging | company.md |
| "Making AI agents reliable in production" as the main line | The fastest path from agent failure to fix | company.md |
| humans | people | voice.md |
| cheap | inexpensive | voice.md |
| leverage / unlock / seamless | use / the plain result / which step is gone | voice.md, lint.json |
| faster, cheaper, as a bare claim | what happened in one real, checked case | company.md |
| "the fixer" with no explanation | explain it the first time, every time | company.md |
| held-out, candidate, baseline | hidden case, idea, your agent today | words the app shows |
| names of our databases, queues and vendors | nothing: leave them out | company.md |

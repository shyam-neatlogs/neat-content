# 12 stories we could tell
Ideas for videos and posts. The scenes are examples we made up. Never present them as a real customer, quote or result.

Rules for all of them
- Use only real product screens. Numbers on demo screens are demo data: do not say them as results.
- Local experiments are in beta. Say so. The sandbox is not in the public docs: ask the team first.
- Keep apart: a match and a proven bug, a possible cause and a root cause, an open pull request and a release.
- Screens are in `pack/screens`. `index.json` there says what each one shows and which seconds to use.

## 1. The refund that never ends (funny, short film)
- **Pain:** an agent keeps calling the same tool. No error. The status is fine.
- **Turn:** someone opens the run and sees the same step again and again.
- **Feature:** detections (Trace Rules).
- **Show:** `detection-create.mp4`, the rule "repeats at least 2 times", then the preview with one match.
- **Safe:** a detection runs on every finished trace, and a new one also checks the last 14 days. https://docs.neatlogs.com/docs/monitoring/create-a-detection
- **Check first:** never say it stops the agent. It looks at finished runs. The recording shows a repeated model call, not a refund tool.

## 2. Everything is green (serious)
- **Pain:** the run finished, no error fired, and the customer got a wrong answer.
- **Turn:** "finished" and "right" are two different questions.
- **Feature:** evals.
- **Show:** `eval-form.mp4`: "was the answer helpful?", AI evaluator and human reviewer, verdict and reasoning.
- **Safe:** an eval answers what a trace alone cannot: did this meet our standard? https://docs.neatlogs.com/docs/core-concepts/evals-evaluators
- **Check first:** do not say an AI judge is always right. Use only the first 47 seconds of the recording.

## 3. Many complaints, one problem (serious)
- **Pain:** a pile of failed runs, and nobody has time to read them.
- **Turn:** they all fail in the same way.
- **Feature:** incidents.
- **Show:** `incidents-walkthrough.mp4`: the list, the rising bars, the evidence, the "Fix in" menu.
- **Safe:** repeated failures are grouped into one incident with its traces as evidence. https://docs.neatlogs.com/docs/incidents/review-incidents
- **Check first:** the traffic is a demo. Do not promise how soon an incident appears.

## 4. The returns desk with one rule (character story)
- **Pain:** a support agent tells loyal members they are too late to return an order. They still have time.
- **Turn:** the tool never looked at whether the person was a member.
- **Feature:** incidents and investigations.
- **Show:** `incident.jpg`: title, "4 traces failed this way", then the possible cause.
- **Safe:** an investigation compares evidence and writes a report that a person can review. https://docs.neatlogs.com/docs/investigate/investigate-a-failure
- **Check first:** say "possible cause", as the screen does. It is our own test project, not a customer.

## 5. Find the run your customer is angry about (tutorial)
- **Pain:** "your bot said something strange yesterday." Now find it.
- **Turn:** type one word from the conversation and press Enter.
- **Feature:** traces and trace search.
- **Show:** `trace-search.mp4`, then `trace-timeline.mp4`.
- **Safe:** open a run and read each step, its input and its output. https://docs.neatlogs.com/docs/investigate/find-and-read-a-run
- **Check first:** this is word search. Asking in plain English is AI search, another page. Do not repeat the demo answer about AWS prices.

## 6. The person who knows the rules cannot read code (serious, warm)
- **Pain:** the policy expert sees the mistake. The engineer does not know it is one.
- **Turn:** the expert writes a comment on the exact wrong line.
- **Feature:** comments and mentions.
- **Show:** `trace-comment-add.mp4`, then `trace-comment-reply.mp4`.
- **Safe:** anyone with access to the project can comment, viewers too. https://docs.neatlogs.com/docs/collaboration/comments-and-mentions
- **Check first:** both comments come from one demo user. Do not say two people are talking.

## 7. The better version that lost (honest, comparison)
- **Pain:** the new version is faster and costs less. Everyone wants to ship it.
- **Turn:** it still fails the thing you wanted to fix. Keep the old one.
- **Feature:** experiments (beta).
- **Show:** `experiment-verdict.png` ("Keep A", "Goal not met"), then `experiment-results.png`.
- **Safe:** both versions run the same cases, and "Keep A" is a normal result. https://docs.neatlogs.com/docs/experiments/read-results
- **Check first:** say beta. Never say the fix worked. Crop out the account name on the screen.

## 8. Never let agents grade their own homework (launch, needs approval)
- **Pain:** a coding agent says "fixed!" You have only its word.
- **Turn:** test the change on cases the idea maker has never seen.
- **Feature:** sandbox experiments with hidden cases.
- **Show:** `experiment-race.mp4`, then `experiment-proven.jpg`: 6 fixed, 0 broke, pull request open.
- **Safe:** no docs page yet. Only what the screen shows, called one run in our own test project.
- **Check first:** ask the team if the sandbox is public. Say 4 of the 10 hidden cases still fail. Do not say it is merged or live. The title is close to an old company line, so write a new one.

## 9. From incident to your editor (tutorial)
- **Pain:** you found the cause. Now you must explain it all again to your coding tool.
- **Turn:** "Fix in" opens the tool with the context already written.
- **Feature:** fix handoff.
- **Show:** `incidents-walkthrough.mp4`, from 11 seconds: the "Fix in" menu.
- **Safe:** the handoff carries the incident's context. A person checks and ships the change. https://docs.neatlogs.com/docs/incidents/hand-off-a-fix
- **Check first:** neatlogs does not merge or deploy. Read the docs for which tools work and which are "Coming soon".

## 10. Bring your old runs with you (launch style, no rivals attacked)
- **Pain:** a new tool starts empty, and your history is somewhere else.
- **Turn:** connect the old tool, import, and start with your real runs.
- **Feature:** trace import.
- **Show:** `langfuse-import.png`: the connect form only.
- **Safe:** the list of tools you can import from. https://docs.neatlogs.com/docs/get-started/import
- **Check first:** speak well of the other tool. The screen does not show a finished import. Do not claim "no data loss" or a time without asking.

## 11. The test set you already have (tutorial)
- **Pain:** nobody wants to invent test cases.
- **Turn:** your real runs are the test cases. Save the hard ones.
- **Feature:** datasets.
- **Show:** `dataset-create.mp4`: pick traces, name it, start, 11 cases saved.
- **Safe:** cases are copied from real runs without running the agent again, and each change makes a new version. https://docs.neatlogs.com/docs/experiments/datasets
- **Check first:** 11 is a demo number. Hide personal data if you record a new one.

## 12. How this video was made (behind the scenes)
- **Pain:** a video bot is an agent too. It can make things up.
- **Turn:** it may use only facts with a source and real screens. A second agent checks the film. A person says yes first.
- **Feature:** none sold directly. If the bot's own runs are in neatlogs, show traces.
- **Show:** the Slack thread, the plan, the finished film. Record these fresh.
- **Safe:** what a trace is. https://docs.neatlogs.com/docs/core-concepts/traces-spans-sessions
- **Check first:** ask if the bot may be shown in public. Hide names, channels and keys. Check in neatlogs that its runs are really there before you say so.

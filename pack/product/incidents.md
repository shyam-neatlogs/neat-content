# Incidents
"Tell me what is broken in my agent, why, and how to fix it."

## Who uses it and why
- Teams with an agent in production who do not want to read thousands of runs. Many failures that look the same become one incident, with proof.
- Engineers take the fix from here into their coding tool. Product and domain experts check that the expected behaviour is right, and comment.

## How it works for the user
**1. The board.** Open "incidents". A band at the top says when the last review ran and what is new or changed. Tabs: "All", "New", "Changed". Filters: "Workflow", "Status". Columns: "Incident", "Workflow", "Stage", "Traces hit", "Last 14 days", "Last change". The stage is "Noticed", then "Confirmed", then "Investigated".

**2. One incident.** Click a row.
- "Overview": how many runs failed this way, a red bar for each day, "What's happening" (sometimes with "Possible cause:"), an "Example" with input and output and "Open trace", then "Root cause" and "Suggested fix". There can be "A question for you".
- "Evidence": every finding, each with its runs. "Investigations": each time Neatlogs looked into the cause. "Activity": edits, tickets, status changes.
- Right side: the stage line, "Priority" ("Critical", "High", "Medium", "Low"), counts of traces, sessions and users, "Watching for repeats" (a detection, on or off), and comments.

**3. The cause.** An investigation compares failed runs with good ones and writes a report: root cause, evidence, confidence, recommended action, how to check the fix, risks, how to undo. It may end with "No cause found", and that is a valid result. People can correct it or run it again.

**4. Hand off the fix.** Buttons at the bottom:
- "Fix in": opens your coding tool with the full context already written. The arrow lists Cursor, Codex, Claude Code, Windsurf, GitHub Copilot, Lovable, Replit, Conductor, Devin, Warp. Nothing runs until you submit it there.
- "Cloud Agent" then "Cursor": runs the fix in Cursor's cloud and opens a pull request. It needs your own Cursor key.
- "Push to": makes a Linear or Jira ticket from your own connected account.
- "Copy context": copies everything as text.
- "Investigate" (docs) or "Investigate further" and "Give feedback" (recording): ask more, or correct the report.

**5. Check the fix.** Compare old and new with Experiments (beta), ship it the normal way, then watch new runs.

**6. Close and archive.** A person closes it from the header. "Closed" (/incidents/archive) keeps resolved and archived incidents, with "Reopen".

## How it works behind the scenes
Internal: for answering the team only, never in public content.
- Automatic review looks at recent errors, runs slower than normal, and detection matches. A model decides which are a real problem and groups the same ones. If a problem goes on, the same incident is updated.
- A project is enrolled after enough finished traces have arrived. The app's side card says "First incident sweep" and, on the demo project, "11/100". Whether 100 is the rule for every project: Not confirmed.
- An investigation runs in the background with a small budget of steps. It reads traces, metrics, evals, feedback, earlier incidents, and apps the person connected (read only), such as the code repository.
- Neatlogs never changes a status or priority that a person set.

## Where it is
- /incidents, sidebar "incidents". One: /incidents/<id>. Closed: /incidents/archive. Drafts: /incidents/drafts (docs; not in the code we have).
- Empty: the board can stay empty while Neatlogs waits for enough traces. Empty does not prove that all is well. Exact empty text on the new board: Not confirmed.
- Error: a failed run, or no AI credits left, shows an error with retry (docs).
- Closing or changing status can need the "Project Member" role. "Fix in" and "Push to" appear only after there is a report.
- The code we have shows an OLDER board: tabs "Open", "Investigated", "Resolved", "Drafts", and "Archived fixes". Docs and recordings show the one described here. Trust those.

## What is worth showing in a video
1. The board with a few clear sentences instead of thousands of runs: many failures, one problem.
2. The red bars growing day by day: it is real and getting worse.
3. "Possible cause" or "Root cause" in one line: it says why, not only that.
4. "Evidence", then "Open trace": every claim can be checked.
5. The "Fix in" menu: from problem to your coding tool in one click.
6. "Watching for repeats · On": it looks out for the same problem.

## Record it
Read only. Nothing is handed off, closed or changed. Never click an item inside the "Fix in" menu, "Push to", "Cloud Agent", the priority or the close button.

```json
[
 {"name": "incidents-board", "shows": "The board: few clear problems, then only the new ones", "steps": [{"open": "/incidents"}, {"wait": "Affected traces", "unsure": true}, {"pause": 2.5}, {"click": "New", "unsure": true}, {"pause": 2}, {"click": "All", "unsure": true}, {"pause": 1}]},
 {"name": "open-an-incident", "shows": "Open the first incident: what is happening, and the cause we found", "steps": [{"open": "/incidents"}, {"wait": "Affected traces", "unsure": true}, {"click_row": 1}, {"wait": "What's happening"}, {"pause": 2}, {"scroll": 450}, {"look": "What's happening"}, {"pause": 2}, {"scroll": 600}, {"look": "Root cause", "unsure": true}, {"pause": 2}]},
 {"name": "incident-evidence", "shows": "The proof behind an incident", "steps": [{"open": "/incidents"}, {"wait": "Affected traces", "unsure": true}, {"click_row": 1}, {"wait": "What's happening"}, {"pause": 1}, {"click": "Evidence"}, {"pause": 2.5}, {"scroll": 400}, {"pause": 1.5}]}
]
```
Notes: an incident has the tabs Overview, Evidence, Investigations, Related and Activity, and the parts What's happening, Root cause and Priority. The bar at the bottom ("Fix in", "Copy context", "Push to") is only looked at. Do NOT click "Fix in": it leaves the page and opens a coding tool. Choose an incident with stage "Investigated" for the cause.

## Never claim
- Neatlogs does not change code, merge or deploy. A person decides and sends the fix.
- It does not mark a fix as verified and does not reopen a closed incident by itself. The docs say: do not rely on that.
- "Possible cause" is not a proven cause. Say "possible" when the screen does.
- Experiments, used to check a fix, are in beta. Say so.
- There is no button to create an incident by hand.
- "Watching for repeats" can be off. Do not say it always watches.
- Claude Code and Codex as cloud agents, and OpenCode, are "Coming soon". Claude Code and Codex on your own computer work.
- Docs disagree about an owner: one page says a person "assigns an owner", several others say incidents have no assignee. Do not show or claim assigning.
- No promise of how fast it finds or fixes something.

## Sources
- Docs: incidents.md (all seven pages), detections.md (how a match becomes part of an incident), collaboration.md.
- Screens: screens/incidents-walkthrough.mp4, incident.jpg (labels of the current board and page), detection-create.mp4 (side card).
- Code (older design): src/app/(app)/incidents/(board)/page.tsx, archive/page.tsx, _components/list/list-view-parts.tsx, _components/suggestions-toolbar.tsx, _components/archive-page.tsx, _components/detail/detail-main-actions.tsx; src/config/navigation.ts.

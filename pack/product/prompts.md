# Prompts and playground
"Where do we keep our prompts, who changed what, and can I try a change before it goes live?"

## Who uses it and why
- Product people who want to change the words of an agent without changing its code.
- Engineers who want versions, a clear difference between two versions, and a safe way back.
- Anyone who wants to try the same prompt on several models side by side.

## How it works for the user
**Prompts**
1. The list shows each prompt with "Name", "Deployed", "Version", "Updated" and "Tags". Prompts can come from your traces by themselves, from the playground, or through "Import" (from Langfuse).
2. Open one. You read the text. The right side shows "Properties", "Versions" and "Variables".
3. Pick an older version to see the difference: green is added, red is removed. "Restore this version" brings an old one back.
4. "Set label" marks a version as production, staging, development, archived or your own label.
5. Moving "production" can ask for an approval first. A project admin or the chosen reviewer says yes.
6. In code, the agent asks for a prompt by name and label. When the label moves, the agent gets the new version without a new release.

**Playground**
1. "Open in Playground" on a prompt, or open the playground page.
2. Write the instructions, choose a model, and add more models beside it.
3. Type one message in "Ask all models the same thing…". Each column answers, with its tokens, time and cost.
4. "Diff" shows how the answers differ. "Save as prompt" keeps the result.

## How it works behind the scenes
Internal: for answering the team only, never in public content.
- The SDK call is `neatlogs.get_prompt("name", label="production")`. The SDK keeps a prompt for 60 seconds, so a change can take about a minute to reach the agent.
- Prompts found in traces are named from the workflow and the step.
- The playground needs a model provider key in the project. Its runs are not saved as traces.
- The playground has two designs behind a build setting (NEXT_PUBLIC_PLAYGROUND_V2). The docs describe the newer one. Which one dev shows: Not confirmed.

## Where it is
- Prompts: /experiments/prompts, one prompt: /experiments/prompts/<id>. Playground: /experiments/playground.
- The docs say "improve → prompts" and "improve → playground". In the newer app code both have LEFT the sidebar and open only by address or link. Do not show a sidebar click.
- /prompts (without /experiments) is an old demo page with made-up data in the older code. Never record it.
- Empty list: "No prompts available". Error: "Unable to load prompts". The "Import" button shows only when the list already has prompts.
- Playground without a key: "No provider configured yet." Viewers can only read prompts.
- The group belongs to Experiments, which is beta.

## What is worth showing in a video
1. The list with a version and a deployed label on each row: every prompt has one home.
2. Red and green words between two versions: you see exactly what changed.
3. The version list: you can always go back.
4. One question, several models answering at once: choose by looking, not by guessing.
5. Cost and time under each answer: the better answer may also be the cheaper one.

## Record it
Never click "Restore this version", "Set label", "Save as prompt", "Import" or the send button in the playground (it calls paid models). Check the prompt text first: it can hold private business rules.

```json
[
 {"name": "prompt-page", "shows": "One prompt with its text, its model and its versions. Nothing is saved", "steps": [{"project": "sandbox experiments"}, {"open": "/prompts"}, {"wait": "Save version"}, {"pause": 2.5}, {"look": "System", "unsure": true}, {"pause": 2}, {"click": "Activity", "unsure": true}, {"pause": 2}]}
]
```
Notes: checked on 30 December: designbot has no saved prompts, and "sandbox experiments" has one page, "Chat bot". The list with labels and tags and the playground for several models could not be filmed: they are empty or do nothing there. If somebody asks for those, say so. No saved recording of prompts exists; langfuse-import.png shows an import.

## Never claim
- A new version does not go live by itself. Someone moves the label.
- "Instantly live" is wrong: the SDK can keep the old text for about a minute.
- The playground is not an experiment. It does not score answers or prove that one is better.
- Playground runs do not appear in traces.
- Prompt import is from Langfuse only. Do not name other tools.
- Do not promise that approval is needed for every label. It is about production.

## Sources
- Docs: prompts.md, site.md (Version your prompts like code; release notes v0.9.0), company.md.
- Code (newer local copy, fx-ungraded): src/app/(app)/experiments/prompts/_components (prompts-consolidated, prompts-header), prompts/[promptId]/_components (prompt-detail-view, prompt-detail-header, prompt-detail-rail, prompt-version-history), experiments/playground (page variants, _v2, _components/provider-model-row), src/config/navigation.ts.
- Not checked on the live dev site.

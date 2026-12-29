# AI search (the "investigate" chat)
"Ask a question about all my agent's runs in plain words, and get an answer with links to the proof."

## Who uses it and why
- Anyone in the project, also people who do not write code or filters.
- For questions bigger than one run: "Which customers were told the payment failed when it went through?" "How often? Since when?"
- Names: the docs call the page **investigate**, product updates call it **AI Search**, buttons in the app say **neat AI**. It is one chat. For a question about one run, use "Ask neat AI" on that trace (see traces.md).

## How it works for the user
1. Open the chat. It says "hello, <first name>" and "find anything about your agent runs", with sample questions under the box.
2. Under the box, set which workflows ("All workflows" at first) and which dates (last 14 days at first; also "30 days", "3 months", "Any time" or your own).
3. Type a question in "Ask anything...." and send it. A good question names who, when and what behaviour: "Find checkout runs from the last 24 hours where the payment tool succeeded but the answer said payment failed."
4. The answer links to the runs and steps it used. A table opens at the side, with a "Trace ID" column and "Export CSV".
5. Ask a follow-up. The chat remembers what came before.
6. Turn it into work:
   - Ask it to investigate one run. If it finds a cause, "Track as issue" puts it in incidents.
   - Ask it to draft a detection or an alert. It opens beside the chat with sample matches. Nothing exists until you select "Approve and create".
- The model is "Neatlogs Fast" at first. You can pick "Neatlogs Pro", or a model from your own provider key.
- "+" has "Attach files", for example a support export or a screenshot. Not every model accepts files.
- Chats are saved in the "chats" tab. They are private to you and cannot be shared.

## How it works behind the scenes
Internal: for answering the team only, never in public content.
- It is an agent with tools: it searches and reads traces, spans and sessions, reads detections and eval results, and runs read-only analytics queries on the project's data.
- It can also use apps the person connected in settings, with that person's rights. Those are read only, unless you clearly ask for a change in a connected GitHub repository. Custom MCP servers are not used.
- The answer arrives as a live stream. A question from analytics comes in through /ai-search?prefill=..., is put in the box and waits for the person to send it.
- Hosted models use AI credits.

## Where it is
- /ai-search. One chat: /ai-search/<id>. The start page / shows the same screen.
- Sidebar: the docs say "investigate". In recent recordings that item is missing, and there are two tabs on top, "console" and "chats". So open /ai-search directly, or click "chats".
- Empty: the hello page. While working: a stop button. Error: "Chat not found" or "Couldn't load this chat".
- Anyone with access to the project can use it. The connected-app tools can need a plan that allows them, and do not work for a "Project Viewer".

## What is worth showing in a video
1. A person types a real question in plain words: no filters, no code.
2. The answer with links to runs: you can check every claim.
3. A click on one link and the exact run opens: from a question to proof.
4. A follow-up such as "Do these affect one customer or everyone?": it keeps the context.
5. A drafted detection beside the chat, waiting for approval: today's question becomes tomorrow's watch.

## Record it
The first two recipes send nothing. The third one DOES submit a question: it makes a private chat in the recording account and uses AI credits. Run it only when the team agreed to that. It reads only.

```json
[
 {"name": "ai-search-start", "shows": "The start page and its sample questions", "steps": [{"open": "/ai-search"}, {"pause": 2}, {"pause": 3}]},
 {"name": "ai-search-type", "shows": "A question typed in plain words. Not sent.", "steps": [{"open": "/ai-search"}, {"pause": 2}, {"pause": 1}, {"type": "Which runs told a customer the payment failed when it went through?", "into": "Ask anything...."}, {"pause": 2.5}]},
 {"name": "ai-search-ask", "shows": "Ask, wait, and read the answer with its links", "steps": [{"open": "/ai-search"}, {"pause": 2}, {"type": "Show me the slowest runs from the last 14 days and what made them slow", "into": "Ask anything...."}, {"pause": 1}, {"press": "Enter"}, {"wait": "Good response", "unsure": true}, {"pause": 3}, {"scroll": 500}, {"pause": 2.5}]}
]
```
Notes: "Good response" is the accessible name of the thumbs-up under a finished answer. It has no visible text, and the answer can take a while, so the robot needs a long wait. Never click the thumbs. The placeholder really has four dots. The page says "hello, <first name>" with the first name of the account that is signed in: tell the person, or start on the box with `look`. Cut the waiting time in the edit, but never fake an answer.

## Never claim
- It does not search across projects. One chat, one project.
- It does not prove a cause by itself. An answer without links is a guess to check.
- Counts come from the runs it looked at, maybe not from all of them. Do not show a rate as the whole truth.
- It does not watch in the background. For that you need a detection.
- It creates no detection or alert without a person's approval.
- Chats cannot be shared with teammates.
- Never promise a speed or "always right".
- An older update speaks of "Fast mode" and "Pro mode". Today the names are "Neatlogs Fast" and "Neatlogs Pro".

## Sources
- Docs: traces.md (Search across production; Find and read a run), site.md (Ask your trace data anything; Traces you don't have to read), workspace.md (Tools & MCP, Billing and usage), analytics.md.
- Screens: screens/analytics.mp4 and incidents-walkthrough.mp4 (sidebar with "console" and "chats"). No saved screen of the chat.
- Code: src/app/(app)/ai-search/page.tsx, _components/search-input.tsx, animated-suggestions.tsx, ai-search-filter-picker.tsx, chat-turn-content.tsx, [chatId]/_components/thread-load-error-state.tsx; src/app/(app)/page.tsx; src/app/(app)/analytics/_libs/ask-ai-prefill.ts; src/app/(app)/dashboard/_components/sidebar/app-sidebar.tsx; src/config/navigation.ts.

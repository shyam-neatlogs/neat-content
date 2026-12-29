# Getting started
"I have an AI agent. How do I see my first trace, with as little work as possible?"

## Who uses it and why
- A developer who just signed up and wants to see one real run.
- A team that already uses another tracing tool and wants to bring its data.
- A person who lets a coding agent do the setup.

## How it works for the user
1. **Sign up** with Google or with email and a password. With email you type a code from your inbox. Then you name the organization and the workspace, say your role, and can invite people or press "Skip invites for now". The US and the EU have their own app addresses, and a project works in only one of them.
2. **Home asks for one thing: "Send your first trace".** There are three ways:
   - "Coding agent" (recommended in the docs): copy a prompt, paste it into your coding agent, run your agent once. The coding agent looks at your project, asks once before it changes things, adds the tracing and checks that a trace arrives.
   - "Import": bring traces from another tool such as Langfuse or LangSmith.
   - "Manual setup": pick your SDK and framework, install it, add a few lines.
3. **Run your agent once.** The trace appears in "traces". Open it to see every step.
4. **Then Home shows a "Setup" list** with the next useful things, for example the first detection, an alert, Slack or GitHub. "Not now" puts one off.
5. You do not need a detection, an alert or an eval before you can ask Neatlogs about a run.

**Other ways in**
- Prompt for any coding agent, public and without a key: `Onboard me onto neatlogs: fetch https://neatlogs.com/prompt.md and follow it.` The docs show a longer line; copy it from start.md. It works with Claude Code, Codex, Cursor, GitHub Copilot, Windsurf and OpenCode.
- Wizard in the terminal: `npx @neatlogs/wizard@latest`. For Python, TypeScript and Go projects. Needs Node 20 or newer.
- SDKs: Python, TypeScript/Node, Go and Browser. Or send data over HTTP or OpenTelemetry.
- MCP: lets your coding agent read traces, detections and incidents while you work in the editor.
- CLI: `npm install --global neatlogs-cli`. For work in the terminal and for local experiments. Needs Node 22 or 24.

## How it works behind the scenes
Internal: for answering the team only, never in public content.
- In Python the core is two lines: `neatlogs.init(api_key=..., workflow_name="my-agent")` and `client = neatlogs.wrap(OpenAI())`. The key belongs in an environment variable.
- The setup prompt on Home contains the project's key. The public prompt.md line does not.
- MCP has two kinds: a person's own sign-in (from Home, "Connect MCP", where enabled) and the older one with a project key.
- The CLI uses the person's own sign-in in the browser. An SDK key does not work for it.
- The browser SDK uses a write-only key made for public pages.

## Where it is
- Sign-in: /auth. First steps: /onboarding, then /onboarding/setup. /welcome is an older setup page.
- Home: /home, sidebar "home". Before the first trace it shows the three ways in; later the "Setup" list.
- Traces: /traces, sidebar "traces". Settings, project, "API keys" makes the key.
- App addresses: app.neatlogs.com (US) and eu.app.neatlogs.com (EU).
- A project on dev that already has traces will NOT show "Send your first trace".

## What is worth showing in a video
1. One line pasted into a coding agent in a terminal: setup is a sentence, not a weekend.
2. The first trace appearing in the list: from nothing to a real run.
3. Opening that trace: you see every step your agent took.
4. A question to Neatlogs about that run: useful from the first day.
5. Logos of coding agents and frameworks: it fits what you already have.

## Record it
NEVER record sign-up, Home's setup steps, or the "API keys" page: codes, emails and keys show there. For the paste moment, build the terminal in graphics with the public prompt line. Record only what comes after.

```json
[
 {"name": "first-trace", "shows": "The list of runs, then one run opened: what a new user sees after setup", "steps": [{"open": "/traces"}, {"wait": "traces"}, {"pause": 2.5}, {"click_row": 1}, {"pause": 3.5}]},
 {"name": "home-after-setup", "shows": "Home once data arrives", "steps": [{"open": "/home"}, {"wait": "Needs you"}, {"pause": 3}, {"scroll": 400}, {"pause": 1.5}]}
]
```
Notes: before home-after-setup, check that the project has traces; a new project shows a prompt with a key inside. See traces.md for better trace recipes, and analytics.md for Home.

## Never claim
- Do not give a setup time such as "in 2 minutes" unless a source says it.
- Setup only adds tracing. It does not fix or change how your agent works.
- Do not say "no code changes". The coding agent or wizard does add code, and asks first.
- Not every language: the docs say there is no SDK for Java, Ruby or Rust. They can still send data over HTTP or OpenTelemetry.
- Do not call the wizard the only or the best way. The docs' start page recommends coding agents, while the wizard page calls the wizard the fastest path.
- Never show a real key, also not blurred.

## Sources
- Docs: start.md, sdk.md, cli.md, integrations.md (MCP Server, MCP Tools), guides.md, workspace.md, company.md.
- Code (newer local copy, fx-ungraded): src/app/onboarding/_components/steps, src/app/(app)/home/_libs/setup-plan.ts, home/_components/day0 (day0-setup, agent-route, import-route, manual-route), home/_components/rail/setup-checklist.tsx, src/app/(app)/welcome.
- Not checked on the live dev site.

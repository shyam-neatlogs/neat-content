# Workspace: projects, people, settings and integrations
"How do we set up our team, keep each agent's data apart, connect our tools, and keep private data out?"

## Who uses it and why
- Owners and admins: people, roles, billing and connections.
- Engineers: project settings, imports, webhooks, privacy rules.
- Everyone: their own profile, messages and personal tools.

## How it works for the user
**Projects.** An organization holds projects. Each project has its own traces, detections and incidents. Switch project at the top of the sidebar. "Add project" makes a new one. Inside a project, workflows and tags (environment, release) keep things apart.

**People.** Organization roles: Owner, Admin, Member, Guest. Project roles: Admin, Member, Viewer. "Invite member" sends an email that works for 7 days. "Access" changes the role of one person in one project.

**Integrations** (organization settings, "Integrations"). What each one does:
- Slack: alerts, new incidents, daily digest and private messages. You can mention Neatlogs in a channel and ask it about your agent.
- Discord: the bot answers questions. Alerts do not go there.
- Linear and Jira: push an incident into your tracker. Each person connects their own account. Changes do not come back.
- GitHub: read code for investigations and open a pull request when a person clearly asks. An admin chooses the repositories.
- Claude Code, Codex, Cursor: hand a fix to your coding agent.
- Notion, Asana, Basecamp: you can connect them. Say no more than that.
- Webhooks: send events to your own system.

**Trace imports** (project settings, "Trace imports"). Bring runs from Langfuse, LangSmith, Braintrust, Raindrop, Phoenix, Arize AX or Laminar: once, or again and again (from every 5 minutes to every day). Importing the same run twice does not make a copy.

**Privacy.** Two layers:
1. In your own code: the SDK can hide values before they leave your machine.
2. In Neatlogs: "PII redaction" (project settings). Choose what to hide, where, and how: replace, mask or remove. The "Playground" tab tests a sample text without saving anything.

**Plans.** Free, Starter, Pro and Enterprise. "Billing & usage" shows use, limits, plans and invoices, for owners and admins only.

## How it works behind the scenes
Internal: for answering the team only, never in public content.
- SDK masking fails closed: if the mask code breaks, the value is not sent. Server redaction works on new data only, not on old traces.
- After a hard usage limit, new steps are not stored.
- The US and the EU are two separate deployments, each with its own app address. Projects, keys and tokens work in only one of them.
- Bitbucket is in the newer code's list but not in the docs. Do not mention it in public.

## Where it is
- Settings: gear icon at the bottom of the sidebar. Three groups: account, organization, project.
- /settings/account/profile, /tools, /notifications. /settings/organization/integrations, /members, /billing, /audit-log. /settings/project/access, /trace-imports, /pii-redaction, /webhooks, /alerts.
- The older code uses short addresses such as /settings/members. Dev should have the newer ones above: Not confirmed.
- "Context" in project settings is behind a rollout: Not confirmed for everyone.
- Without the right role you see a message that you do not have access. No project: "Select a project".

## What is worth showing in a video
1. The integrations page with names people know: it fits the tools you already use.
2. The PII playground: a text with a name and email goes in, a clean text comes out.
3. The project switcher: each agent has its own room.
4. The import page: your old traces can come with you.

## Record it
NO recipe for API keys, secrets, AI providers, service accounts, coding agents, webhooks, trace import connections or billing. Members shows real emails: no recipe. Never click "Connect", "Manage", "Invite member" or "Save policy".

```json
[
 {"name": "integrations-page", "shows": "The tools Neatlogs can connect to. Looks only", "steps": [{"open": "/settings/organization/integrations"}, {"wait": "Slack"}, {"pause": 2.5}, {"look": "GitHub"}, {"pause": 1.5}, {"scroll": 500}, {"pause": 2}]},
 {"name": "redaction-policy", "shows": "Choosing what private data to hide. Looks only, nothing is saved", "steps": [{"open": "/settings/project/pii-redaction"}, {"wait": "PII redaction"}, {"pause": 2}, {"look": "What to redact", "unsure": true}, {"pause": 2.5}]},
 {"name": "redaction-playground", "shows": "A sample text goes in, the private parts come out hidden. This tests only; it does not save a setting", "steps": [{"open": "/settings/project/pii-redaction"}, {"wait": "PII redaction"}, {"click": "Playground"}, {"wait": "Sample text"}, {"pause": 1}, {"type": "Hi, I am Maya Lind. My email is maya@example.com and my phone is 555-0142.", "into": "Sample text"}, {"pause": 1}, {"click": "Test redaction"}, {"wait": "Redacted output"}, {"look": "Redacted output"}, {"pause": 3}]}
]
```
Notes: integrations can show the name of a connected account or Slack workspace; check the frame. The redaction result depends on what is chosen in the policy tab. If nothing is chosen, the text may not change. With redaction off, "What to redact" may not show. The sample box may already hold text.

## Never claim
- No SSO (SAML), SCIM or data retention setting in the dashboard. Do not name security certificates, encryption details or self-hosting.
- The audit log covers only archiving, restoring and deleting projects.
- Redaction does not clean old traces, and no tool finds every private detail.
- Neatlogs does not change your code or open a pull request unless a person asks.
- Linear and Jira do not sync back. Discord does not receive alerts.
- Do not promise that all data and AI processing stays in the EU. The docs tell people to ask about it.
- Do not quote prices or limits from memory. They change.
- Do not call Neatlogs an "observability platform". See company.md.

## Sources
- Docs: workspace.md, integrations.md, collaboration.md, site.md (Keep sensitive data out of your traces; Import Your Traces), company.md. Screens: langfuse-import.png.
- Code (newer local copy, fx-ungraded): src/app/(app)/settings/(current)/_core/route-registry.ts, _libs/connection-catalog.tsx, _components/privacy-view.tsx, privacy-policy-editor.tsx, privacy-playground.tsx; src/routes/_app/settings; dashboard/_components/sidebar/app-sidebar-footer.tsx.
- Not checked on the live dev site.

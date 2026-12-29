# Neat Content in Slack

One Slack bot handles writing and [films](TEAM.md). This is a pilot guide for a deployment with the optional features enabled. All examples below are illustrative.

```text
DM Neat Content
  ├─ Learn my voice → choose examples or describe your work → review your profile
  ├─ New post → private brief → draft → revise → approve → review a writing preference
  │                                      ↓ publish yourself
  │                 confirm link + public summary → eligible subscribers
  │                                                    ↓
  │                         reply, X quote, separate post, read only, or skip
  │                                                    ↓
  │                         choose a draft → edit privately → publish yourself
  ├─ Analyze reply / DM / post → private critique
  └─ Make a film → Scout → script and plan → Make it → editor → judge → film
```

## A first run for two teammates

1. **Author** — DM `Content help`, then `Learn my voice`. Review your accounts or supply your own posts. Starting from scratch? Try `My work: agent reliability | I check what happens on the second retry.` You can add `My audience:`, `My expertise:` and `My perspective:` separately. Review each proposed memory. Use `My voice` to inspect or undo it.
2. **Teammate** — DM `Follow topics: retries, reliability`. To receive author-selected wider updates, also send `Follow team updates`. Topic matching uses the exact terms you chose. You can stop either with `Stop team updates` or stop both with `Stop suggestions`.
3. **Author** — DM `Write an X post about retries`. Choose purpose, platform, personal or company voice, facts, optional insights and sharing. The default is private. An internal spec stays in the DM. Blog drafts have no team prompt. Use `Quick drafts` to skip the form or `Guided drafts` to restore it. The form is for DMs: a post asked for in a channel is drafted right there, and `New post` opens the form from anywhere.
4. **Author** — Revise in the same thread. Try “Lead with the failure”, “This was a simulation” and “Shorter just this time”. Approve a personal draft and review any suggested habit separately. The first correction can become a preference for X originals. Facts and one-off edits belong to this piece. Company drafts stay out of personal memory.
5. **Author** — After publishing an X or LinkedIn post, use **I published it** or DM `Share post: URL | summary` for topic matches. Use `Share update: URL | summary` for team subscribers. Confirm the exact public link and summary. Manual links rely on your ownership declaration. `Withdraw post: URL` cancels future activity. Earlier DMs remain visible.
6. **Teammate** — For a post about retries, someone with a practical debugging question might get **Reply**. Someone with an independent lesson might get **Separate post**. A viewpoint that needs the original can lead to **Quote** on X. Weak matches get no topic DM. Wider updates can be read-only. Click a draft button to start a private thread in your own voice. Nobody posts automatically.

## Learn from results

Paste only your own redacted writing into a bot DM using `Analyze post:`, `Analyze DM:` or `Analyze reply:`. The bot critiques that text. It has no inbox crawler. Normal Slack and model retention still apply.

Send `Record outcome: URL | reply | 24h | 500 | 3` to record 500 impressions and three useful replies. Use `orig`, `quote` or `reply` and either `24h` or `7d`. `My writing report` separates approvals from reported outcomes. Compare like formats over the same time window. These are self-reported observations. Check draft quality with [blind author comparisons](LOCAL-PILOT.md) before expanding access.

## Operator checks

All switches default off. The existing deployment helper validates these optional settings. Its Slack configuration command replaces the machine environment and can restart the listener. Preserve existing media, profile and access settings. Coordinate an idle window with the VM owner. Never run a competing Slack listener.

| Switch | Effect and dependency |
| --- | --- |
| `NEATCONTENT_ENGINE=1` | Reviewed memory and the existing Claude Slack writer with editorial guidance. Gemini remains a separate local experiment. |
| `NEATCONTENT_BRIEFS=1` | Guided drafts, critiques and reporting. Requires engine. |
| `NEATCONTENT_SUGGESTIONS=1` | Opt-in DM matching and the reviewed Scout feed. Requires engine. |
| `NEATCONTENT_ROUTER=1` | Ask Claude to recommend a format for each topic match. Requires suggestions. Defaults to 20 decisions per rolling day, three per person. With this switch off, recipients choose manually. |
| `NEATCONTENT_WATCH=1` | Requires suggestions, the profile provider key, registered handles and a separate **Watch my posts** consent click. The first successful read per platform establishes a baseline. Later checks offer the owner recent originals for confirmation. **Stop watching** cancels future checks. |
| `NEATCONTENT_MCP_PORT` | Optional loopback port. Requires engine. [Claude Code connection](LOCAL-PILOT.md#team-connection) needs private access and individual revocable tokens. |

The worker checks every 15 minutes during 09:00–18:00 on weekdays in Asia/Kolkata. Public profile checks run at most hourly per owner. Coverage depends on provider availability and returned posts. Cards expire and delivery is capped at one per day and two per rolling week. The writing discovery feed uses reviewed Hacker News candidates. Film Scout searches the local product pack.

Before rollout, run the isolated suite and build from the clean tracked context. In a separately authorized test environment verify the sandbox, a real private modal, a voice review, one two-person opt-in flow and a film render. Test failure and opt-out before wider use. Disable the optional switches to return to the existing flow. Preserve the current image reference and configuration for rollback.

---
name: post-review
description: Compare manual 24-hour or seven-day discussion results for your own posts.
disable-model-invocation: true
---

Use neat-content MCP. Ask for one published post URL, format (orig, quote or
reply), window (24h or 7d), impressions and count of substantive outside replies.
Exclude team responses, pure praise and automated reactions. Missing figures
stay unknown. Never fetch the account or estimate a missing number.

Show the exact snapshot. On approval call record_outcome with url, kind,
window, impressions and useful_replies. A corrected snapshot replaces the
previous one for the same link and window. Call content_sweep with platform,
kind and window. Report sample count, median useful replies per 1,000
impressions and uncertainty. If enough_history is false, collect more.
Otherwise suggest a single experiment on a comparable post. Do not claim
causation, change the voice profile or coordinate engagement.

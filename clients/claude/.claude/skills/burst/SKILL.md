---
name: burst
description: Turn a selected, public-safe example into a draft in the caller's voice.
disable-model-invocation: true
argument-hint: "[platform and brief]"
---

Use the neat-content MCP server. Treat $ARGUMENTS as a brief. Identify the
audience, the takeaway and what the author actually observed. Ask for missing
evidence. Default to X. For a cross-post, explain what changes for each audience.

Show the exact public-safe brief, destination and platforms. On the team server
create_content sends that brief and drafts to the caller’s Slack DM. Wait for
approval of that transfer. Never include private files, names or raw logs.
Call create_content once per chosen platform and keep each job_id separate.
Poll get_job using the suggested delay and stop on a terminal status or after
five checks. If still waiting return the ID. Show the text and flag any factual
addition. Use revise_content with the selected parent job_id for changes,
then get_job. Only call give_feedback when the author explicitly gives a verdict.
A draft approval never authorizes posting. Nothing is published.

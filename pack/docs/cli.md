## NeatLogs CLI

https://docs.neatlogs.com/cli

Sign in through your browser and inspect your projects from a terminal.

An SDK project key in `NEATLOGS_API_KEY` sends traces and supports [SDK Doctor readback](https://docs.neatlogs.com/sdk/doctor); it does not authenticate public API CLI reads. If only that key is available, use Doctor and mark optional CLI readback **waiting on a human** until OAuth approval or a suitable service token is available.

Use the CLI to read traces, inspect detections, work with evaluations, and manage authorized project resources. People sign in with OAuth. Unattended automation can use [service-account tokens](https://docs.neatlogs.com/cli/automation); an AI host acting as a person uses the separate [user OAuth MCP connection](https://docs.neatlogs.com/cli/user-mcp).

### 1. Install

Use Node.js **22 or 24**. Install the latest published release; these instructions need **0.2.1 or later**, and the latest release is **0.2.3**. The user MCP sign-in and proxy commands are documented separately in [login and proxy setup](https://docs.neatlogs.com/cli/user-mcp):

```bash
npm install --global neatlogs-cli
neatlogs --version
```

The executable is `neatlogs`. You can verify the published package before installing it:

```bash
npm view neatlogs-cli dist-tags --json
```

neatlogs-cli 0.2.3 matches the current production Public API release and includes commands for projects, traces, datasets, detections, evaluations, experiments, local rounds, runs, and more. The [API reference](https://docs.neatlogs.com/api-reference) lists all 367 published customer-facing operations. Some workflows depend on enabled deployment capabilities. See [the workflows and their prerequisites](https://docs.neatlogs.com/cli/release-workflows).

### 2. Choose a profile and sign in

```bash
NEATLOGS_CLI_HOST='https://app.neatlogs.com'
NEATLOGS_CLI_PROFILE='neatlogs-us'
neatlogs --host "$NEATLOGS_CLI_HOST" profile list
# Use this profile only if it is unused or already belongs to this host.
neatlogs --host "$NEATLOGS_CLI_HOST" --profile "$NEATLOGS_CLI_PROFILE" --credential-source profile auth login
```

`--credential-source profile` selects stored OAuth credentials while keeping the application's SDK key available in the same shell. This option requires 0.2.1. On 0.2.0, omit it and prefix each OAuth command with `env -u NEATLOGS_API_KEY -u NEATLOGS_TOKEN` in a POSIX shell. Other shells need the equivalent per-process environment exclusion.

In an interactive terminal, the CLI opens the browser for OAuth consent and prints a URL you can open manually. After you approve, return to the terminal; it stores the OAuth credentials in your operating-system vault.

In a headless terminal, the CLI selects Device Flow automatically. You can request it explicitly:

```bash
neatlogs --host "$NEATLOGS_CLI_HOST" --profile "$NEATLOGS_CLI_PROFILE" --credential-source profile auth login --device
```

Open the displayed verification URL on a device with a browser and approve the request. Never share the authorization URL, device code, or resulting credentials.

### 3. Select your project

List the projects your signed-in user can access. Discovery must receive neither `--project` nor `NEATLOGS_PROJECT_ID`; the POSIX command below excludes the variable only for that process:

```bash
env -u NEATLOGS_PROJECT_ID neatlogs --host "$NEATLOGS_CLI_HOST" --profile "$NEATLOGS_CLI_PROFILE" --credential-source profile projects list
```

Set the chosen project UUID for the read commands:

```bash
NEATLOGS_CLI_PROJECT='<project-uuid>'

neatlogs --host "$NEATLOGS_CLI_HOST" --profile "$NEATLOGS_CLI_PROFILE" --credential-source profile --project "$NEATLOGS_CLI_PROJECT" whoami
neatlogs --host "$NEATLOGS_CLI_HOST" --profile "$NEATLOGS_CLI_PROFILE" --credential-source profile --project "$NEATLOGS_CLI_PROJECT" projects current
```

Profiles store non-secret host and context preferences. OAuth credentials are stored separately and bound to the host and profile.

For EU, set `NEATLOGS_CLI_HOST` to `https://eu.app.neatlogs.com` and use a separate profile such as `neatlogs-eu`. Keep the same host and profile for login and every read; do not rebind an authenticated profile from another dashboard.
The same package serves both regions once the corresponding public API is
deployed. See [US and EU profiles](https://docs.neatlogs.com/cli/configuration#us-and-eu-profiles).

### 4. Read project data

```bash
neatlogs --host "$NEATLOGS_CLI_HOST" --profile "$NEATLOGS_CLI_PROFILE" --credential-source profile --project "$NEATLOGS_CLI_PROJECT" traces list --limit 5
neatlogs --host "$NEATLOGS_CLI_HOST" --profile "$NEATLOGS_CLI_PROFILE" --credential-source profile --project "$NEATLOGS_CLI_PROJECT" detections list --limit 5
neatlogs --host "$NEATLOGS_CLI_HOST" --profile "$NEATLOGS_CLI_PROFILE" --credential-source profile --project "$NEATLOGS_CLI_PROJECT" evals list --limit 5
```

For a known trace:

```bash
neatlogs --host "$NEATLOGS_CLI_HOST" --profile "$NEATLOGS_CLI_PROFILE" --credential-source profile --project "$NEATLOGS_CLI_PROJECT" traces get '<trace-id>' --json
neatlogs --host "$NEATLOGS_CLI_HOST" --profile "$NEATLOGS_CLI_PROFILE" --credential-source profile --project "$NEATLOGS_CLI_PROJECT" traces spans list '<trace-id>' --limit 25 --json
```

`--json` provides structured output for scripts. Cursor-list commands can collect several pages with an explicit ceiling:

```bash
neatlogs --host "$NEATLOGS_CLI_HOST" --profile "$NEATLOGS_CLI_PROFILE" --credential-source profile --project "$NEATLOGS_CLI_PROJECT" traces list --all --max-items 500 --json
```

For bounded analytics, pagination, and collaboration prerequisites, see [tested CLI workflows](https://docs.neatlogs.com/cli/workflows).

### Permissions and troubleshooting

Version `0.2.1` retains read-oriented default scopes, including detection reads through `configuration:read`. Earlier `0.1.0-team-test.6` requested the complete CLI scope set. Current roles and entitlements still apply. Use `--scope` to request the permissions for a particular workflow:

```bash
neatlogs --host "$NEATLOGS_CLI_HOST" --profile "$NEATLOGS_CLI_PROFILE" --credential-source profile auth login \
  --scope context:read observability:read evaluation:read configuration:read offline_access
```

For a workflow that also writes evaluations, request its required scopes explicitly:

```bash
neatlogs --host "$NEATLOGS_CLI_HOST" --profile "$NEATLOGS_CLI_PROFILE" --credential-source profile auth login \
  --scope context:read observability:read evaluation:read evaluation:write offline_access
```

For an A/B test of your agent with [Experiments (beta)](https://docs.neatlogs.com/docs/experiments), which also writes datasets, runs, and detection drafts, request these seven scopes. Check a saved sign-in with `--project <project-id> --json whoami` and compare the six resource scopes in `data.credential.scopes` (`offline_access` is login-only and never returned); `auth status` does not list scopes:

```bash
neatlogs --host "$NEATLOGS_CLI_HOST" --profile "$NEATLOGS_CLI_PROFILE" auth login --device \
  --scope context:read observability:read evaluation:read evaluation:write configuration:read configuration:write offline_access
```

Experiments accept only a person's sign-in, not a service-account token. See [Permissions and limits](https://docs.neatlogs.com/docs/experiments/permissions-and-limits).

For service-account setup or managed credential creation and revocation, sign in with the access scopes those operations require. The default login does not include `access:write`:

```bash
neatlogs --host "$NEATLOGS_CLI_HOST" --profile "$NEATLOGS_CLI_PROFILE" --credential-source profile auth login \
  --scope context:read organization:read access:read access:write offline_access
```

These administration commands require a human OAuth identity and current permission to manage the target service account or project credential. Token scopes granted to the automation identity are separate from the OAuth scopes used to administer it.

In 0.2.1, `auth status` verifies the credential with the public API and requires `context:read`; it needs no project selection. A successful status does not prove permission to read a particular project or trace. In 0.2.0, status can report `authenticated: true` for an SDK key that the public API rejects: use project-scoped `whoami` and an actual trace read as the authoritative checks. See [authentication recovery](https://docs.neatlogs.com/cli/configuration#authentication-verification-and-recovery).

Your current role must also allow the operation. A `403` means a scope, role, binding, or entitlement is missing; [API error guidance](https://docs.neatlogs.com/api-reference/errors) explains other failures.

Upgrading the CLI does not change scopes already issued to stored OAuth credentials. After upgrading to the stable release, log out of the selected profile and sign in again to apply its new default scopes. Request write scopes explicitly for workflows that need them.

On Linux, OAuth credential storage requires libsecret and a running Secret Service. The CLI reports an error when the vault is unavailable. [Credential storage options](https://docs.neatlogs.com/cli/configuration) explain the explicit file-storage fallback for supported POSIX systems.

```bash
neatlogs --host "$NEATLOGS_CLI_HOST" --profile "$NEATLOGS_CLI_PROFILE" --credential-source profile auth status
neatlogs --help
neatlogs traces --help
neatlogs --host "$NEATLOGS_CLI_HOST" --profile "$NEATLOGS_CLI_PROFILE" --credential-source profile auth logout
```

- [Automation](https://docs.neatlogs.com/cli/automation): Supply service-account credentials to CI and agents.
- [Profiles and output](https://docs.neatlogs.com/cli/configuration): Understand host selection, credential storage, and exit codes.
- [Command reference](https://docs.neatlogs.com/cli/commands): Find the exact arguments and options for every command group.
- [HTTP API](https://docs.neatlogs.com/api-reference): Use the same project capabilities directly over HTTP.

---

## CI and agent automation

https://docs.neatlogs.com/cli/automation

Run the CLI with a scoped service-account token from your secret store.

Create a dedicated service account, bind the required projects with the minimum role, and mint an expiring token with the scopes your commands need. The [API quickstart](https://docs.neatlogs.com/api-reference/quickstart) shows how to create this identity in **Settings → Organization → Service accounts**.

These examples need 0.2.1 or later; 0.2.3 is the latest release. See [installation](https://docs.neatlogs.com/cli). An SDK project key cannot authenticate public API reads. With only that key, use [SDK Doctor](https://docs.neatlogs.com/sdk/doctor) for controlled readback and mark CLI readback **waiting on a human**. A service token needs `context:read` for identity/discovery and `observability:read` for traces, plus access to the selected project.

Inject `NEATLOGS_TOKEN` through your CI or agent secret store. Set the app origin and a bound project UUID:

```bash
export NEATLOGS_HOST='https://app.neatlogs.com'
export NEATLOGS_PROJECT_ID='<project-uuid>'
# NEATLOGS_TOKEN is supplied by the CI or agent secret store.

neatlogs --host "$NEATLOGS_HOST" --credential-source token --project "$NEATLOGS_PROJECT_ID" whoami --json
neatlogs --host "$NEATLOGS_HOST" --credential-source token --project "$NEATLOGS_PROJECT_ID" projects current --json
neatlogs --host "$NEATLOGS_HOST" --credential-source token --project "$NEATLOGS_PROJECT_ID" traces list --limit 5 --json
```

`--credential-source token` reads only `NEATLOGS_TOKEN`, ignoring the SDK key and stored OAuth credentials. Credentials are never written to the OAuth vault. With the default `auto` source, `NEATLOGS_API_KEY` is a legacy public API credential fallback; if both credential variables are set, they must match. An SDK project key is not a legacy public API credential.

For 0.2.0, omit `--credential-source token` and prefix each command with `env -u NEATLOGS_API_KEY` on POSIX, or use equivalent per-process environment isolation. Keep the SDK key available to the application.

If the project UUID is unknown, discover accessible projects without passing a project flag or environment value:

```bash
env -u NEATLOGS_PROJECT_ID neatlogs --host "$NEATLOGS_HOST" --credential-source token projects list --json
```

Confirm the UUID before setting `NEATLOGS_PROJECT_ID` and running project-scoped reads. A successful `whoami` followed by reading the intended trace verifies access; the 0.2.0 `auth status` result alone does not.

### Bound the work

Use explicit page sizes and collection limits. The supported cursor-list commands require both `--all` and `--max-items` to collect several pages:

```bash
neatlogs --host "$NEATLOGS_HOST" --credential-source token --project "$NEATLOGS_PROJECT_ID" traces list --all --max-items 500 --json
```

Inspect the [command reference](https://docs.neatlogs.com/cli/commands) for required confirmations, request-body input, and idempotency options before scripting writes. Handle [exit codes](https://docs.neatlogs.com/cli/configuration#exit-codes) and [rate-limit delays](https://docs.neatlogs.com/api-reference/errors) explicitly.

### Keep credentials scoped

Grant only the required token scopes and project bindings. Changing `NEATLOGS_PROJECT_ID` does not authorize an unbound project. Some operations require a human OAuth identity; their endpoint reference lists accepted credential types.

Rotate expiring tokens through your secret store and revoke them when the automation no longer needs access. Keep tokens and one-time secret responses out of job logs, artifacts, command arguments, and source control.

---

## CLI command reference

https://docs.neatlogs.com/cli/commands

Browse commands and options targeting NeatLogs CLI 0.2.3.

Start with the [CLI quickstart](https://docs.neatlogs.com/cli), then choose a command group. This reference targets `0.2.3` (published on npm), using the command tree at app commit `0992ed9f9433`. Global options, including credential selection, are documented in [configuration](https://docs.neatlogs.com/cli/configuration).

- [neatlogs account](https://docs.neatlogs.com/cli/commands/account): 2 commands
- [neatlogs alerts](https://docs.neatlogs.com/cli/commands/alerts): 10 commands
- [neatlogs analytics](https://docs.neatlogs.com/cli/commands/analytics): 11 commands
- [neatlogs api](https://docs.neatlogs.com/cli/commands/api): 1 commands
- [neatlogs api-keys](https://docs.neatlogs.com/cli/commands/api-keys): 4 commands
- [neatlogs auth](https://docs.neatlogs.com/cli/commands/auth): 3 commands
- [neatlogs billing](https://docs.neatlogs.com/cli/commands/billing): 2 commands
- [neatlogs coding-tools](https://docs.neatlogs.com/cli/commands/coding-tools): 7 commands
- [neatlogs comments](https://docs.neatlogs.com/cli/commands/comments): 5 commands
- [neatlogs completion](https://docs.neatlogs.com/cli/commands/completion): 1 commands
- [neatlogs credential-migrations](https://docs.neatlogs.com/cli/commands/credential-migrations): 7 commands
- [neatlogs credentials](https://docs.neatlogs.com/cli/commands/credentials): 1 commands
- [neatlogs datasets](https://docs.neatlogs.com/cli/commands/datasets): 13 commands
- [neatlogs detections](https://docs.neatlogs.com/cli/commands/detections): 48 commands
- [neatlogs evals](https://docs.neatlogs.com/cli/commands/evals): 81 commands
- [neatlogs evaluators](https://docs.neatlogs.com/cli/commands/evaluators): 16 commands
- [neatlogs experiments](https://docs.neatlogs.com/cli/commands/experiments): 7 commands
- [neatlogs feedback](https://docs.neatlogs.com/cli/commands/feedback): 10 commands
- [neatlogs filters](https://docs.neatlogs.com/cli/commands/filters): 5 commands
- [neatlogs groups](https://docs.neatlogs.com/cli/commands/groups): 5 commands
- [neatlogs guest](https://docs.neatlogs.com/cli/commands/guest): 2 commands
- [neatlogs guest-links](https://docs.neatlogs.com/cli/commands/guest-links): 9 commands
- [neatlogs imports](https://docs.neatlogs.com/cli/commands/imports): 14 commands
- [neatlogs incidents](https://docs.neatlogs.com/cli/commands/incidents): 2 commands
- [neatlogs ingest-credentials](https://docs.neatlogs.com/cli/commands/ingest-credentials): 4 commands
- [neatlogs integrations](https://docs.neatlogs.com/cli/commands/integrations): 13 commands
- [neatlogs local](https://docs.neatlogs.com/cli/commands/local): 1 commands
- [neatlogs mcp](https://docs.neatlogs.com/cli/commands/mcp): 11 commands
- [neatlogs notifications](https://docs.neatlogs.com/cli/commands/notifications): 2 commands
- [neatlogs orgs](https://docs.neatlogs.com/cli/commands/orgs): 14 commands
- [neatlogs profile](https://docs.neatlogs.com/cli/commands/profile): 5 commands
- [neatlogs projects](https://docs.neatlogs.com/cli/commands/projects): 13 commands
- [neatlogs prompts](https://docs.neatlogs.com/cli/commands/prompts): 18 commands
- [neatlogs runs](https://docs.neatlogs.com/cli/commands/runs): 4 commands
- [neatlogs schema](https://docs.neatlogs.com/cli/commands/schema): 3 commands
- [neatlogs service-accounts](https://docs.neatlogs.com/cli/commands/service-accounts): 14 commands
- [neatlogs sessions](https://docs.neatlogs.com/cli/commands/sessions): 3 commands
- [neatlogs sharing](https://docs.neatlogs.com/cli/commands/sharing): 1 commands
- [neatlogs skills](https://docs.neatlogs.com/cli/commands/skills): 6 commands
- [neatlogs traces](https://docs.neatlogs.com/cli/commands/traces): 12 commands
- [neatlogs usage](https://docs.neatlogs.com/cli/commands/usage): 2 commands
- [neatlogs version](https://docs.neatlogs.com/cli/commands/version): 1 commands
- [neatlogs webhooks](https://docs.neatlogs.com/cli/commands/webhooks): 10 commands
- [neatlogs whoami](https://docs.neatlogs.com/cli/commands/whoami): 1 commands

---

## Profiles, credentials, and output

https://docs.neatlogs.com/cli/configuration

Configure the CLI and make terminal workflows predictable.

### Profiles and context

```bash
neatlogs profile list
neatlogs profile show work
neatlogs profile use work
neatlogs --host 'https://app.neatlogs.com' --profile work \
  --credential-source profile --project '<project-uuid>' whoami --json
```

A profile stores its host and optional organization and project UUIDs. Supply an origin such as `https://app.neatlogs.com`, without an API path, query string, or credentials.

Explicit host and project flags take precedence over environment values, which take precedence over saved profile context. `--profile` selects the saved profile. With the default `--credential-source auto`, environment credentials take precedence over saved OAuth credentials. In 0.2.1, select `--credential-source profile` for human OAuth or `--credential-source token` for a service token. Keep the SDK project key in the application environment. The option is available from 0.2.1; see the [CLI install instructions](https://docs.neatlogs.com/cli).

| Environment variable | Purpose |
| - | - |
| `NEATLOGS_HOST` | App origin for requests |
| `NEATLOGS_PROJECT_ID` | Selected project UUID |
| `NEATLOGS_TOKEN` | Service-account or supported access token |
| `NEATLOGS_CONFIG_DIR` | Absolute path of the folder that stores CLI profiles; ignored if the path is not absolute |
| `NEATLOGS_API_KEY` | Legacy **public API** credential fallback; an SDK project key is not a CLI credential |

### US and EU profiles

Inspect `neatlogs profile list` first and use each example name only if it is unused or already belongs to that exact host. Do not rebind an authenticated profile to a different dashboard.

Use the dashboard origin as the CLI host. The EU SDK ingest/backend URL
`https://eu.ingest.neatlogs.com` is not the CLI host.

```bash
neatlogs profile set us --host 'https://app.neatlogs.com'
neatlogs profile set eu --host 'https://eu.app.neatlogs.com'
neatlogs --host 'https://eu.app.neatlogs.com' --profile eu --credential-source profile auth login --device
env -u NEATLOGS_PROJECT_ID neatlogs --host 'https://eu.app.neatlogs.com' --profile eu --credential-source profile projects list
neatlogs profile set eu --host 'https://eu.app.neatlogs.com' \
  --project '<eu-project-uuid>'
neatlogs --host 'https://eu.app.neatlogs.com' --profile eu --credential-source profile --project '<eu-project-uuid>' traces list --limit 10
```

Sign in separately for each profile. US credentials cannot authorize EU requests
or vice versa. Region configuration in the CLI does not deploy or enable that
region's API; the EU frontend/backend, schema, signing keys and desired
capabilities must be deployed before these commands can work.

### Credential storage

Human OAuth credentials are stored in macOS Keychain, Windows Credential Manager, or Linux Secret Service. Linux needs libsecret and an active Secret Service implementation. Credentials are bound to the exact host, issuer, and profile.

If the native vault is unavailable on a POSIX system, `auth login --allow-file-credentials` explicitly permits protected plaintext storage with directory mode `0700` and file mode `0600`. The CLI warns when this storage is used. Windows does not support this option. Prefer the native vault for human login and a secret store for unattended use.

```bash
neatlogs --host 'https://app.neatlogs.com' --profile work --credential-source profile auth status
neatlogs --host 'https://app.neatlogs.com' --profile work auth logout
```

Logout normally revokes server credentials and removes local credentials. `--local-only` removes only the local copy. Authenticated profiles must be logged out before deletion.

### Authentication verification and recovery

In 0.2.1, `auth status` makes an online public API check, requires `context:read`, and does not require a project UUID. An authentication rejection reports `authenticated: false`; network, scope, or server failures remain errors. Successful status confirms authentication, not every project permission. Verify the selected project with `whoami`, then read the intended trace.

Version 0.2.0 only checks for a local credential and can report `authenticated: true` for an SDK key that later receives a 401. It also lacks `--credential-source`. On POSIX shells, omit that option and prefix each OAuth command with `env -u NEATLOGS_API_KEY -u NEATLOGS_TOKEN`; for service-token commands, exclude only `NEATLOGS_API_KEY`. This preserves the application's key. Use equivalent per-process environment isolation in other shells.

| Result | Next step |
| - | - |
| `MISSING_HOST` | Pass `--host https://app.neatlogs.com` for US or `--host https://eu.app.neatlogs.com` for EU, or configure that origin in the profile. Do not rely on a cloud-host default. |
| `MISSING_PROJECT_ID` on `whoami` or trace reads | Run `projects list` without `--project` or `NEATLOGS_PROJECT_ID`, then pass the selected UUID with `--project`. |
| `UNAUTHORIZED` / 401 with an SDK key | Use OAuth or a scoped service-account token. An SDK project key is for ingestion and SDK Doctor, not public API reads. |
| Profile/host mismatch | Select a profile for that exact dashboard or a new unused name, then sign in there. Keep host/profile consistent on subsequent reads. |
| `NOT_FOUND` from `traces get` | Check the trace ID and selected project. Use the plural `traces get` command. |

With only a project key, use [SDK Doctor](https://docs.neatlogs.com/sdk/doctor) for controlled ingestion/readback and report CLI readback as **waiting on a human**. Verify the application's own trace separately from the synthetic probe.

### Completion and help

Regenerate completion after updating the CLI:

```bash
# Bash
source <(neatlogs completion bash)

# zsh
source <(neatlogs completion zsh)

# fish
neatlogs completion fish | source
```

Use `neatlogs --help`, a command group's `--help`, or the [complete command reference](https://docs.neatlogs.com/cli/commands) to discover options. `neatlogs schema` inspects the contract embedded in the installed release; it does not report active deployment capabilities.

### Global output options

| Option | Purpose |
| - | - |
| `--host <origin>` | Override the configured app origin |
| `--profile <name>` | Select a named local profile |
| `--credential-source <source>` | Select environment-first resolution, stored OAuth only, or `NEATLOGS_TOKEN` only (0.2.1) |
| `--project <uuid>` | Override the selected project |
| `--allow-file-custody` | Explicitly store execution custody in protected private files |
| `--json` | Emit structured JSON |
| `--jsonl` | Emit one collection item per JSON line |
| `--fields <paths>` | Select up to 32 comma-separated output field paths |
| `--debug` | Write redacted request diagnostics to stderr |
| `--no-color` | Disable terminal colors |

`--json` and `--jsonl` cannot be combined. Put global output options before the command; command-specific options are listed in the [reference](https://docs.neatlogs.com/cli/commands).

```bash
neatlogs --json --fields 'traceId,traceName' traces list --limit 5
```

### Exit codes

| Code | Meaning |
| - | - |
| `0` | Success |
| `2` | Usage or input validation error |
| `3` | Authentication or credential-storage error |
| `4` | Authorization denied |
| `5` | Resource or operation not found |
| `6` | Conflict |
| `7` | Rate limited or unavailable |
| `8` | Network failure |
| `9` | Partial bulk result |
| `10` | Required destructive confirmation missing or invalid |
| `11` | Server or response-contract error |

Use `--json` for structured output. When reporting a failure, include the sanitized command, CLI and Node versions, timestamp, host, and request ID. Keep credentials and sensitive payloads out of the report.

---

## Project, evaluation and experiment workflows

https://docs.neatlogs.com/cli/release-workflows

Use the expanded CLI commands and understand their authorization and compute prerequisites.

These workflows need **neatlogs-cli 0.2.1 or later** and use commands added in 0.2.0 and later; **0.2.3** is the latest release (required for Experiments, local rounds, and runs). Follow the [CLI quickstart](https://docs.neatlogs.com/cli) for host, profile, credential selection and project discovery. Check the package version before following a new command:

```bash
npm view neatlogs-cli dist-tags --json
neatlogs --version
```

Use a profile bound to your intended cloud region and project. OAuth login requests read scopes by default; request the write scopes for your chosen workflow explicitly. Current roles, entitlements and project membership apply to every request. Service-account support is declared separately on each [endpoint](https://docs.neatlogs.com/api-reference/endpoints).

### Keep the selected context for every command

Complete the quickstart in the same shell first: `NEATLOGS_CLI_HOST`,
`NEATLOGS_CLI_PROFILE` and `NEATLOGS_CLI_PROJECT` must identify the dashboard,
authenticated profile and project you selected. Define these helpers before
running the examples below:

```bash
nl_project() {
  neatlogs --host "$NEATLOGS_CLI_HOST" --profile "$NEATLOGS_CLI_PROFILE" \
    --credential-source profile --project "$NEATLOGS_CLI_PROJECT" "$@"
}
nl_projects() {
  env -u NEATLOGS_PROJECT_ID neatlogs --host "$NEATLOGS_CLI_HOST" \
    --profile "$NEATLOGS_CLI_PROFILE" --credential-source profile projects list "$@"
}
```

`nl_project` carries the chosen host, OAuth profile, credential source and
project through each read or mutation. `nl_projects` lists projects without an
explicit or environment-selected project, while retaining the same host and
OAuth identity. Both leave the application's SDK key available in the shell.

For 0.2.0, omit `--credential-source profile` from both definitions and prefix
each `neatlogs` invocation with `env -u NEATLOGS_API_KEY -u NEATLOGS_TOKEN`.
Keep the existing `env -u NEATLOGS_PROJECT_ID` in `nl_projects` as well. Follow
these shell examples only for the operations you intend to perform; defining
the helpers does not execute a mutation.

### Project lifecycle and existing-member access

| Operation | What it does |
| - | - |
| Archive / unarchive | Hides a project from normal active-project lists and restores it later. |
| Access grant / revoke | Adds or removes a project role override for an existing organization member. Removing an override preserves any access inherited from organization membership. |
| Soft delete | Uses the dashboard-equivalent project deletion behavior. It does not certify scheduled physical deletion or accepted-telemetry recovery. |

Project mutations require human OAuth with `project:write` and a role allowed to manage the project. Select the exact project before a lifecycle operation, and use the resource UUID required by `--confirm`:

```bash
nl_project projects current --json
nl_project projects archive --confirm '<project-uuid>' --idempotency-key '<unique-key>'
nl_projects --include-archived --json
nl_project projects unarchive --confirm '<project-uuid>' --idempotency-key '<new-key>'
```

Access updates do not invite new organization members:

```bash
nl_project projects access grant '<member-uuid>' --role project_viewer --idempotency-key '<unique-key>'
nl_project projects access revoke '<member-uuid>' --confirm '<member-uuid>' --idempotency-key '<new-key>'
```

See [project commands](https://docs.neatlogs.com/cli/commands/projects) for soft deletion and exact options. Lifecycle changes affect the selected project; use a disposable project when testing.

### Evaluation drafts and reviewer-aware activation

Saving an evaluation draft does not start review assignments. Before activating it, save its current form, choose eligible reviewers and define a review duration. Existing-trace evaluations also need a selected cohort.

```bash
nl_project evals get '<evaluation-uuid>' --json
nl_project evals form get '<evaluation-uuid>' --json
nl_project evals activate '<evaluation-uuid>' --body-stdin --idempotency-key '<unique-key>' <<'JSON'
{
  "reviewerUserIds": ["<reviewer-uuid>"],
  "reviewDuration": "1h",
  "maxItems": 100,
  "maxAssignments": 100
}
JSON
```

Activation requires human OAuth with `evaluation:write`. Reviewers must be eligible for the evaluation; duplicate or ineligible reviewer IDs are rejected. `maxItems` and `maxAssignments` bound the work admitted by this request. Reuse the same idempotency key only when retrying the exact request.

| Evaluation configuration | Activation behavior |
| - | - |
| Existing traces | Assigns the selected cohort using the saved current form. |
| Future one-time collection | Collects until its configured end, then applies the review window. |
| Recurring collection starting now | Can create a bounded first batch immediately. |
| Recurring collection starting later | Retains its future start and next-batch clock without a premature batch. |

**Scheduled collection caveat (October 6, 2026):** Production testing found that traces arriving after the last periodic matcher pass can be omitted from the final batch when collection ends. This affects short future windows and the last interval of longer windows. A backend fix is being prepared for Dev; until it is promoted and retested, independently verify the final cohort before relying on scheduled collection.

An active evaluation cannot be discarded as a draft. A never-launched draft can be discarded with its exact UUID:

```bash
nl_project evals discard '<evaluation-uuid>' --confirm '<evaluation-uuid>' --idempotency-key '<unique-key>'
```

Draft discard also removes its draft dependencies. It supports the credentials declared on its endpoint, including authorized service accounts. Review submission, evaluation completion and generated batch reports are separate outcomes; read their status independently. See [evaluation commands](https://docs.neatlogs.com/cli/commands/evals).

### Experiments and local A/B rounds

Version **0.2.3** adds the `experiments`, `local`, `runs`, and `datasets` command groups for comparing a baseline and candidate version of your agent on the same cases. Experiments require a human OAuth sign-in (service-account tokens are not accepted) with read and write scopes for context, observability, evaluation, and configuration.

See [Experiments (beta)](https://docs.neatlogs.com/docs/experiments), [Reference for coding agents](https://docs.neatlogs.com/docs/experiments/agent-reference), [experiment commands](https://docs.neatlogs.com/cli/commands/experiments), and [local commands](https://docs.neatlogs.com/cli/commands/local) for the full lifecycle and exact options.

### Bounded historical detection rescoring

Historical rescoring runs a detection over an explicitly limited range of existing traces. It is separate from Keyword Search indexing and project deletion.

Every request must supply all five limits:

| Field | Contract bound |
| - | - |
| `days` | 1–90 days |
| `maxTraces` | 1–1,000 traces |
| `batchSize` | 1–100 traces per batch |
| `maxDurationSeconds` | 60–3,600 seconds |
| `budgetMicrousd` | 1–100,000,000 micro-USD |

The job records progress so callers can poll its state and request cancellation. Admission, completion and cancellation are separate states; poll until a terminal result before treating the work as finished. The limits describe the request contract, not a recommended production backfill size.

Production execution requires separate compute admission and an explicitly approved historical-work plan. It remains gated in this release. See [detection commands](https://docs.neatlogs.com/cli/commands/detections) for `backfill`, `backfills get` and `backfills cancel`.

### Retry and readback

Use a fresh idempotency key for a new mutation and the original key for an exact retry. Wrong confirmation UUIDs are rejected before the intended mutation. Independently read the project, evaluation, experiment, or job after changing it; a successful submission alone does not establish asynchronous completion.

The [operation availability guide](https://docs.neatlogs.com/api-reference/availability) distinguishes deployed contracts from enabled compute and accepted workflows. The [OpenAPI JSON](https://docs.neatlogs.com/openapi/public-api.json) provides the exact request and response schemas for client generation.

---

## Optional MCP companion

https://docs.neatlogs.com/cli/user-mcp

Use a version-pinned local companion for MCP secret custody, reveal and sign-out.

Once native remote MCP is enabled and qualified in your deployment, use your client's direct connection and browser OAuth for ordinary work. Follow the [native client setup guide](https://docs.neatlogs.com/guides/mcp-integration#user-oauth-connection). The NeatLogs CLI is needed only when you choose the optional local custody companion for credential-producing actions.

> **Note:** Follow the installation instructions and connection fields in **Home → Connect MCP → Choose your client → Advanced → View local companion setup**. Setup supplies a version-pinned `npx` command when a compatible published version is configured. Once the updated backend is deployed, production requires a compatible stable published pin; a missing pin or prerelease candidate leaves the optional companion unavailable. Follow its availability message instead of using a developer test package. The published `neatlogs-cli@0.2.2` includes login, proxy, reveal and logout, but package availability does not establish that your regional deployment or client journey is qualified. Node.js 22 or 24 and a supported local credential vault are required for this path.

The CLI has separate modes: ordinary terminal commands use the Public API; `mcp proxy` carries structured MCP messages between the AI host and `/mcp/user`. It does not translate every AI request into a terminal product command.

The following shapes use `0.2.2` as an example pin. Replace the public connection placeholders and scope list with the approved values supplied by setup; replace the version only if setup supplies a different qualified stable pin. These templates need those substitutions before use.

[Long code sample left out. It is on the page.]

`npx` avoids a global NeatLogs CLI installation. Inspect existing client entries before adding the same name; preserve any tool restrictions and approvals. Use the operating-system credential vault, and never paste revealed secrets into an AI conversation.

The companion's endpoint, issuer and application client ID define its credential binding. Ordinary CLI `auth login`, native remote-client OAuth and companion `mcp login` use separate bindings. Do not interchange their tokens. The companion defaults to read scopes; request only the registration-approved scopes shown by setup and review consent. Scopes do not add account roles or bypass confirmation.

The command tables below describe the companion command tree. Existing `mcp connect/list/status` manage outbound/custom product connections and do not sign an AI host into NeatLogs user MCP.

### `neatlogs mcp login`

Authorize the registered regional MCP resource and store its credentials in the selected native vault.

Usage: `neatlogs mcp login [options]`

#### Arguments

None.

#### Options

| Option | Requirement | Description | Default |
| - | - | - | - |
| `--endpoint <url>` | Required option | — | — |
| `--issuer <url>` | Required option | — | — |
| `--client-id <id>` | Required option | registered MCP client with loopback redirects enabled | — |
| `--scope <scope...>` | Optional option | requested OAuth scopes | \["context:read","organization:read","billing:read","profile:read","observability:read","evaluation:read","configuration:read","sharing:read","access:read","offline_access"] |
| `--allow-file-custody` | Optional option | allow protected-file credentials if keyring is unavailable | — |

### `neatlogs mcp proxy`

Run the stdio MCP bridge launched by an AI client. This mode requires piped protocol input.

Usage: `neatlogs mcp proxy [options]`

#### Arguments

None.

#### Options

| Option | Requirement | Description | Default |
| - | - | - | - |
| `--endpoint <url>` | Required option | registered regional /mcp/user resource | — |
| `--issuer <url>` | Required option | — | — |
| `--client-id <id>` | Required option | — | — |
| `--allow-file-custody` | Optional option | explicitly use private files instead of the native keyring | — |

### `neatlogs mcp logout`

Revoke the OAuth credential bound to the same endpoint, issuer and application client ID used for sign-in, then remove its local credential. Ordinary `auth logout` manages normal CLI profiles and is not a substitute for this MCP binding.

Usage: `neatlogs mcp logout [options]`

#### Arguments

None.

#### Options

| Option | Requirement | Description | Default |
| - | - | - | - |
| `--endpoint <url>` | Required option | registered regional /mcp/user resource | — |
| `--issuer <url>` | Required option | — | — |
| `--client-id <id>` | Required option | — | — |
| `--allow-file-custody` | Optional option | explicitly permit the binding's protected-file credential store | — |

A successful result distinguishes server revocation accepted or not required from local credential removal. `not_required` means there was no stored credential requiring a revocation request; it does not prove that grants on other devices were revoked. Server/network failure reports an error and retains the local credential; it does not falsely report a completed sign-out. Server acceptance is not independent proof of every downstream session's state.

Logout does not remove the AI host's MCP configuration, custody/result history or accepted jobs. Remove or disable the host entry separately if you no longer want it to connect. A logout is not cancellation or rollback of an accepted operation.

### `neatlogs mcp reveal <invocation-id>`

Explicitly access an eligible locally held secret result from a human terminal.

Usage: `neatlogs mcp reveal [options] <invocation-id>`

#### Arguments

| Argument | Requirement | Description | Default |
| - | - | - | - |
| `invocation-id` | Required argument | — | — |

#### Options

| Option | Requirement | Description | Default |
| - | - | - | - |
| `--endpoint <url>` | Required option | — | — |
| `--issuer <url>` | Required option | — | — |
| `--client-id <id>` | Required option | — | — |
| `--allow-file-custody` | Optional option | use the explicitly selected private-file store | — |

### Custody and recovery

Prefer the native operating-system credential vault. `--allow-file-custody` is an explicit fallback, not the default setup. The proxy never sends a revealed secret to the model. `mcp reveal` is a separate human terminal action; do not run it in an AI transcript or retain its output in acceptance evidence.

After an uncertain response, use the original invocation or declared durable recovery path. Reconnecting a proxy does not authorize repeating a mutation or starting a new job. See the [user setup guide](https://docs.neatlogs.com/guides/mcp-integration) and [catalog reference](https://docs.neatlogs.com/integrations/user-mcp).

---

## Tested CLI workflows

https://docs.neatlogs.com/cli/workflows

Select the right context, supply bounded dates, and understand lifecycle requirements.

These examples need 0.2.1 or later; 0.2.3 is the latest release. See [installation](https://docs.neatlogs.com/cli). Use these commands with the host and project for your environment. For the US customer app, use `https://app.neatlogs.com`;
for EU, use `https://eu.app.neatlogs.com` after public API deployment there.
Credentials issued by one region or environment cannot authorize another.

### Select context before reading data

[Long code sample left out. It is on the page.]

The `nl` shell helper keeps the host, OAuth profile and project consistent while ignoring SDK credential variables. On 0.2.0, remove `--credential-source profile` from both helper definitions and prefix their `neatlogs` invocation with `env -u NEATLOGS_API_KEY -u NEATLOGS_TOKEN`. Also replace the standalone discovery command with:

```bash
env -u NEATLOGS_API_KEY -u NEATLOGS_TOKEN -u NEATLOGS_PROJECT_ID \
  neatlogs --host "$NEATLOGS_CLI_HOST" --profile "$NEATLOGS_CLI_PROFILE" projects list --json
```

These exclusions affect only the CLI process; the application keeps its SDK key. For EU, change the host and profile together before login.

`projects list` is an organization-level operation: omit explicit `--project` and `NEATLOGS_PROJECT_ID` for that command. A project saved in a profile can still be used by project-level commands.

### Analytics requires both dates

Every analytics query requires an inclusive `--from` and an exclusive `--to`, in RFC 3339 format. The query window must be positive and no longer than 30 days. Choose a window that contains the traces you want to inspect; an empty result can be valid.

```bash
FROM='2026-09-23T00:00:00Z'
TO='2026-09-30T00:00:00Z'

nl analytics kpis --from "$FROM" --to "$TO" --json
nl analytics cost --from "$FROM" --to "$TO" --json
nl analytics chart --from "$FROM" --to "$TO" \
  --granularity day --timezone UTC --json
nl analytics facets --from "$FROM" --to "$TO" \
  --field workflowName --limit 20 --json
```

`nl analytics kpis --json` alone is incomplete. An argument error is local validation and has no server request ID because it does not send an HTTP request.

### Read traces and continue pagination

```bash
nl traces list --from "$FROM" --to "$TO" --limit 5 --json
nl traces list --from "$FROM" --to "$TO" \
  --limit 5 --cursor '<page.nextCursor>' --json
nl traces get '<trace-id>' --json
nl traces spans list '<trace-id>' --limit 25 --json
nl traces export '<trace-id>' --format json --json
```

Use the same filters and dates when continuing a cursor. A cursor is bound to its operation, actor and project; it cannot be moved between projects or environments. `--all --max-items 100` gives collection an explicit ceiling.

Keyword search is a separate read path. Successful trace listing does not establish that search's index is ready. A `503` from search requires investigation of the deployment's search readiness; do not treat it as an empty search result.

### Comment and evaluation prerequisites

`comments create` adds a message to an **existing** thread:

```bash
nl comments list --trace '<trace-id>' --limit 25 --json
printf '%s' 'Review note' | nl comments create \
  --trace '<trace-id>' --thread '<thread-id>' --content-stdin --json
```

The Public API does not create the initial trace-comment thread. If the trace has no thread, create it in the dashboard first. Comment writes require an OAuth user with `observability:write` and the corresponding current role permission.

A new evaluation is a draft. The current Public API launch workflow assigns the signed-in user with `assignMe: true`; it does not accept a list of other reviewers. See [evaluation commands](https://docs.neatlogs.com/cli/commands/evals) for the cohort, form and launch requirements. Do not use draft creation as proof that review dispatch or completion works. Draft deletion is not available through this API.

### Complete a self-review evaluation

Use a trace from the selected project and a current role that allows evaluation writes. Request write scopes explicitly when signing in with a client that defaults to read scopes:

[Long code sample left out. It is on the page.]

This sequence uses `jq` to pass IDs between commands. Confirm each result before continuing if a command fails. Submitting the last required response can complete the evaluation automatically. Read its status and close it only while it remains `active`; closing an already completed evaluation returns a conflict. Completion retains the evaluation and its submitted response; it does not delete the record.

### Compute capabilities and release compatibility

Detection preview/generation/suggestions and analytics export require `tier-c-compute`. Their presence in `--help` or the embedded schema describes the client contract; it does not establish that the serving deployment enables the operation. [Operation availability](https://docs.neatlogs.com/api-reference/availability) explains capability labels and `404` results.

A server response rejected with `INVALID_RESPONSE` is a client/server contract mismatch. Record the installed CLI version and the request ID when it is reported, then check for a CLI update. Older clients may omit the request ID when decoding fails; include the operation and approximate UTC time in that case. Do not blindly repeat a write: it may already have succeeded. Reuse the same idempotency key for recovery, and read the resource back before creating another one.

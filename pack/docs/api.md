## Public API

https://docs.neatlogs.com/api-reference

Read project data and automate NeatLogs workflows with a versioned HTTP API.

Use the NeatLogs Public API to query traces, inspect detections, work with evaluations, and manage project resources from your applications and automation. Requests use HTTPS, explicit context, and scoped credentials.

```text
https://app.neatlogs.com/api/v1/public
```

For an EU deployment, use `https://eu.app.neatlogs.com/api/v1/public` with an EU
credential. EU access requires the public API to be deployed and enabled in that
region; a working dashboard or SDK ingest endpoint alone does not establish API
availability.

- [Make your first API call](https://docs.neatlogs.com/api-reference/quickstart): Create a service account, select a project, and read recent traces with cURL.
- [Use the CLI](https://docs.neatlogs.com/cli): Sign in through your browser and explore your projects from a terminal.
- [Authentication and scopes](https://docs.neatlogs.com/api-reference/authentication): Choose credentials and understand project roles and permissions.
- [Endpoint reference](https://docs.neatlogs.com/api-reference/endpoints): Explore methods, parameters, request bodies, responses, and scopes for every published operation.

The endpoint reference and downloadable JSON include all **367 customer-facing operations** published in the Public API contract of the current production release. This covers projects, traces, datasets, detections, detection authoring, evaluations, evaluation templates and form builder, experiments, runs, and incidents. See [workflow prerequisites](https://docs.neatlogs.com/cli/release-workflows) before using operations that require compute admission.

### Request and response format

Send a Bearer token and the UUID of an authorized project. Project-scoped requests use the `x-project-id` header; discovery and organization operations declare their own context in the reference.

```http
GET /api/v1/public/project
Authorization: Bearer <service-account-token>
x-project-id: <project-uuid>
```

JSON success responses contain `success: true`, a server-generated `requestId`, and `data`. Errors use `application/problem+json` with a stable `code` and `requestId`. Lists use cursor pagination.

### Choose the interface

| Goal | Start here |
| - | - |
| Inspect a project as a person | [CLI browser login](https://docs.neatlogs.com/cli) |
| Run CI, scripts, or an AI agent | [Service-account quickstart](https://docs.neatlogs.com/api-reference/quickstart) |
| Send traces from an application | [SDK setup](https://docs.neatlogs.com/sdk) |
| Import schemas or generate a client | [Download OpenAPI JSON](https://docs.neatlogs.com/openapi/public-api.json) |

The endpoint reference describes the published contract. Some operations require deployment capabilities or plan access; review [operation availability](https://docs.neatlogs.com/api-reference/availability) before building a workflow around them. The Public API and CLI support NeatLogs cloud deployments; self-hosted deployments are currently unsupported.

---

## Authentication and scopes

https://docs.neatlogs.com/api-reference/authentication

Choose a credential and authorize requests for the correct project.

### Credential types

| Client | Credential | How to use it |
| - | - | - |
| A person in a terminal | OAuth access and refresh tokens | [Sign in with the CLI](https://docs.neatlogs.com/cli); credentials are stored in the operating-system vault. |
| CI, application, script, or AI agent | Expiring service-account token | Supply `NEATLOGS_TOKEN` through a secret store; use `Authorization: Bearer` for HTTP. |
| Application sending telemetry | SDK ingest credential | Follow [SDK setup](https://docs.neatlogs.com/sdk). Ingest credentials do not authorize Public API reads. |
| A guest evaluation reviewer | Resource-bound guest token | Only guest-review endpoints accept `Authorization: NeatLogsGuest`. |
| Existing integration using a legacy Public API key | Legacy project key | Only endpoints explicitly listing the legacy scheme accept it. |

Use the exact dashboard origin for both login and requests: `https://app.neatlogs.com`
for US, or `https://eu.app.neatlogs.com` for EU once the public API is deployed
there. Credentials are bound to their issuing deployment and cannot be reused
across regions or environments. The CLI `--host` value is the origin without an
API path. For EU, the issuer is `https://eu.app.neatlogs.com` and the resource
audience is `https://eu.app.neatlogs.com/api/v1/public`; the backend/SDK ingest
URL `https://eu.ingest.neatlogs.com` is not the login origin.

### Project and organization context

For project-scoped requests using OAuth or a service-account token, send:

```http
Authorization: Bearer <access-token>
x-project-id: <project-uuid>
```

OAuth access follows the signed-in user's current membership and project role. A service account must have an active binding to the selected project with an appropriate role. Changing the project header does not grant access to an unbound project.

Discovery and organization operations use the context declared on their endpoint page. For example, the CLI can list projects after human login before a project is saved in the profile. Do not assume every operation requires the same headers.

Some endpoint tables mark `x-project-id` as optional because legacy project keys carry their own project context. It remains required for OAuth and service-account callers on those project-scoped endpoints.

### Scopes and roles

Scopes limit what a credential can request. Your current project role, organization membership, resource ownership, and plan entitlement must also allow the operation. Requesting a scope never grants a role you do not have.

| Scope family | Typical purpose |
| - | - |
| `context:read` | Selected project and actor context |
| `observability:read`, `observability:write` | Traces, spans, analytics, feedback, and trace metadata |
| `evaluation:read`, `evaluation:write` | Evaluations, batches, and evaluator workflows |
| `configuration:read`, `configuration:write` | Detections, prompts, alerts, and project configuration |
| `project:write` | Create or update projects |
| `sharing:read`, `sharing:write` | Sharing and guest-link workflows |
| `access:read`, `access:write` | Access and service-account administration |
| `organization:read`, `organization:write` | Organization data and administration |
| `billing:read` | Billing views |
| `profile:read`, `profile:write` | Personal profile and preferences |
| `offline_access` | OAuth refresh-token access; this is not an API operation permission. |

The [endpoint reference](https://docs.neatlogs.com/api-reference/endpoints) lists each operation's exact OAuth scopes and accepted credentials. Service-account tokens support a subset of scope families; their minting contract lists the available functional scopes. Some personal or administrative operations accept OAuth only.

### Token lifecycle

Store human OAuth credentials in the operating-system vault. Store automation tokens in a secret manager, rotate them before expiry, and revoke them when the integration stops needing access. Revoking a service-account token stops subsequent requests without disabling the entire account.

Legacy `x-api-key` and legacy Bearer schemes apply only where listed. A token's credential type determines its accepted carrier; moving a service-account token into `x-api-key` does not make it valid.

---

## Operation availability

https://docs.neatlogs.com/api-reference/availability

Understand versioning, credential support, and deployment capabilities.

The Public API uses the `/api/v1/public` namespace. The endpoint reference and downloadable OpenAPI specification describe the contract; an operation can also depend on deployment capabilities, authorization, and plan access.

### Capability labels

Each endpoint carries an `x-neatlogs-operation-gate` in OpenAPI and an availability note on its reference page.

| Contract label | Meaning |
| - | - |
| `always` | Standard API surface, subject to authentication and authorization |
| `public-api-mutations` | Managed mutation capability must be enabled |
| `service-account-token-mint` | Token-minting capability must be enabled |
| `tier-c-compute` | Additional compute or external integration capability must be enabled |

The published customer-facing contract has **367 operations**. By label: 156 `always`, 160 `public-api-mutations`, 49 `tier-c-compute`, and 2 `service-account-token-mint`.

An unavailable operation may return `404` or an operation-specific availability problem. Treat it as a capability result; do not repeatedly retry it as a transient failure. Ask your organization administrator about access to a required workflow.

### CLI schema discovery

The CLI reads the contract embedded in its installed release:

```bash
neatlogs schema list
neatlogs schema search trace
neatlogs schema show get_api_v1_public_traces
```

These commands help discover schemas and capability labels. They do not query live deployment flags. Upgrade the CLI to obtain an updated embedded contract.

### Supported deployments

The Public API and CLI support NeatLogs cloud deployments. Use the app origin for the intended environment and credentials issued by that environment. Enterprise self-hosted deployments are currently unsupported for this Public API and CLI surface.

The CLI reference matches **neatlogs-cli 0.2.3**, the latest version on npm. The `--credential-source` option needs 0.2.1 or later. See the [CLI install steps](https://docs.neatlogs.com/cli). The release checks below are a record from a past date.

#### Release checks on October 6, 2026

On that date, the US production backend contained the 285-operation contract. The published customer-facing reference was later updated to the current 367-operation contract (excluding internal plumbing and disabled endpoints). Package publication, runtime availability and successful workflow execution are separate checks.

| Surface or workflow | Verified release state |
| - | - |
| US customer app | Public API mutations and managed credential operations are enabled. Current scopes, roles, project membership and entitlements still apply. |
| CLI | `0.2.0` was npm `latest` on that date. Since then `0.2.1`, `0.2.2`, and `0.2.3` have been published, and `0.2.3` is now `latest`. |
| Scheduled future evaluation collection | Final dispatch can omit traces arriving after the last periodic matcher pass. A backend correction requires Dev validation and promotion; independently check the final cohort. |
| Detection suggestions, detection preview and analytics export | These operations require `tier-c-compute`, which is disabled in production. Their schemas are available for discovery, but execution is unavailable. |
| Historical detection rescoring | Requires separate compute admission, an explicit budget and bounded job limits. Production execution remains gated. |
| Scheduled physical project deletion | Remains outside this release's accepted scope. Archive/restore and dashboard-equivalent soft deletion are separate operations. |
| EU | The release workflow records backend/worker deployment and the required Public API schema prerequisites. Authenticated EU workflow acceptance remains a separate check; use credentials issued in that region. |
| Keyword Search | Project-specific term-index coverage and query acceptance belong to the separate Search rollout. |

See [the new CLI workflows](https://docs.neatlogs.com/cli/release-workflows) for the difference between configuring a resource, activating it and running a paid job.

Guest review completion uses the retry guidance in [API errors](https://docs.neatlogs.com/api-reference/errors). A committed response and a completed review remain separate outcomes until completion processing succeeds.

Use the [SDK documentation](https://docs.neatlogs.com/sdk) for trace ingestion. SDK ingest credentials, dashboard sessions, and Public API credentials have separate authorization policies.

---

## Endpoint reference

https://docs.neatlogs.com/api-reference/endpoints

Browse every operation in the NeatLogs Public API contract.

This reference contains **367 operations** generated from the OpenAPI contract. Each operation includes authentication, scopes, parameters, request and success-response fields, and error statuses. [Operation availability](https://docs.neatlogs.com/api-reference/availability) depends on the deployment.

[Download OpenAPI JSON](https://docs.neatlogs.com/openapi/public-api.json) to import the complete contract into an API client or generate types.

- [Account](https://docs.neatlogs.com/api-reference/endpoints/account): 2 operations
- [Alert History](https://docs.neatlogs.com/api-reference/endpoints/alert-history): 1 operations
- [Alert Rules](https://docs.neatlogs.com/api-reference/endpoints/alert-rules): 8 operations
- [Analytics](https://docs.neatlogs.com/api-reference/endpoints/analytics): 10 operations
- [API Keys](https://docs.neatlogs.com/api-reference/endpoints/api-keys): 4 operations
- [Coding Tools](https://docs.neatlogs.com/api-reference/endpoints/coding-tools): 5 operations
- [Credential Migrations](https://docs.neatlogs.com/api-reference/endpoints/credential-migrations): 7 operations
- [Credentials](https://docs.neatlogs.com/api-reference/endpoints/credentials): 1 operations
- [Dataset Capture Jobs](https://docs.neatlogs.com/api-reference/endpoints/dataset-capture-jobs): 5 operations
- [Datasets](https://docs.neatlogs.com/api-reference/endpoints/datasets): 8 operations
- [Detection Authoring](https://docs.neatlogs.com/api-reference/endpoints/detection-authoring): 9 operations
- [Detection Groups](https://docs.neatlogs.com/api-reference/endpoints/detection-groups): 5 operations
- [Detection Pending Suggestions](https://docs.neatlogs.com/api-reference/endpoints/detection-pending-suggestions): 4 operations
- [Detection Suggestion Runs](https://docs.neatlogs.com/api-reference/endpoints/detection-suggestion-runs): 3 operations
- [Detection Suggestions](https://docs.neatlogs.com/api-reference/endpoints/detection-suggestions): 3 operations
- [Detections](https://docs.neatlogs.com/api-reference/endpoints/detections): 25 operations
- [Evaluation Assignments](https://docs.neatlogs.com/api-reference/endpoints/evaluation-assignments): 1 operations
- [Evaluation Cohorts](https://docs.neatlogs.com/api-reference/endpoints/evaluation-cohorts): 1 operations
- [Evaluation Form Builder](https://docs.neatlogs.com/api-reference/endpoints/evaluation-form-builder): 6 operations
- [Evaluation Schedules](https://docs.neatlogs.com/api-reference/endpoints/evaluation-schedules): 2 operations
- [Evaluation Templates](https://docs.neatlogs.com/api-reference/endpoints/evaluation-templates): 5 operations
- [Evaluations](https://docs.neatlogs.com/api-reference/endpoints/evaluations): 55 operations
- [Evaluations Stats](https://docs.neatlogs.com/api-reference/endpoints/evaluations-stats): 1 operations
- [Evaluators](https://docs.neatlogs.com/api-reference/endpoints/evaluators): 14 operations
- [Execution Identity](https://docs.neatlogs.com/api-reference/endpoints/execution-identity): 1 operations
- [Experiments](https://docs.neatlogs.com/api-reference/endpoints/experiments): 2 operations
- [Feedback](https://docs.neatlogs.com/api-reference/endpoints/feedback): 1 operations
- [Guest Links](https://docs.neatlogs.com/api-reference/endpoints/guest-links): 9 operations
- [Guest Review](https://docs.neatlogs.com/api-reference/endpoints/guest-review): 2 operations
- [Imports](https://docs.neatlogs.com/api-reference/endpoints/imports): 14 operations
- [Incidents](https://docs.neatlogs.com/api-reference/endpoints/incidents): 2 operations
- [Ingest Credentials](https://docs.neatlogs.com/api-reference/endpoints/ingest-credentials): 4 operations
- [Integrations](https://docs.neatlogs.com/api-reference/endpoints/integrations): 13 operations
- [Invitations](https://docs.neatlogs.com/api-reference/endpoints/invitations): 1 operations
- [Local Experiments](https://docs.neatlogs.com/api-reference/endpoints/local-experiments): 5 operations
- [MCP](https://docs.neatlogs.com/api-reference/endpoints/mcp): 5 operations
- [Notification Preferences](https://docs.neatlogs.com/api-reference/endpoints/notification-preferences): 2 operations
- [Organizations](https://docs.neatlogs.com/api-reference/endpoints/organizations): 20 operations
- [Project](https://docs.neatlogs.com/api-reference/endpoints/project): 8 operations
- [Projects](https://docs.neatlogs.com/api-reference/endpoints/projects): 1 operations
- [Prompts](https://docs.neatlogs.com/api-reference/endpoints/prompts): 18 operations
- [Runs](https://docs.neatlogs.com/api-reference/endpoints/runs): 11 operations
- [Saved Filters](https://docs.neatlogs.com/api-reference/endpoints/saved-filters): 5 operations
- [Search](https://docs.neatlogs.com/api-reference/endpoints/search): 2 operations
- [Service Accounts](https://docs.neatlogs.com/api-reference/endpoints/service-accounts): 10 operations
- [Sessions](https://docs.neatlogs.com/api-reference/endpoints/sessions): 3 operations
- [Skills](https://docs.neatlogs.com/api-reference/endpoints/skills): 6 operations
- [Tokens](https://docs.neatlogs.com/api-reference/endpoints/tokens): 2 operations
- [Traces](https://docs.neatlogs.com/api-reference/endpoints/traces): 25 operations
- [Webhooks](https://docs.neatlogs.com/api-reference/endpoints/webhooks): 9 operations
- [Whoami](https://docs.neatlogs.com/api-reference/endpoints/whoami): 1 operations

---

## Errors and rate limits

https://docs.neatlogs.com/api-reference/errors

Diagnose failed requests and retry safely using structured error responses.

Errors use RFC 9457 Problem Details with `Content-Type: application/problem+json`. Inspect `code`, `status`, `retryable`, and the server-generated `requestId`.

Some `503` responses during deployment draining use `application/json`, as declared in the endpoint reference. Check the content type before parsing an error, and use `Retry-After` when supplied.

[Long code sample left out. It is on the page.]

Validation `errors` are optional. The response also includes `X-Request-Id`; preserve that ID when contacting support. Success responses include the same server-owned `requestId` field.

| HTTP status | Common code | What to do |
| - | - | - |
| `400` | `VALIDATION_ERROR`, `MALFORMED_JSON`, `PUBLIC_API_INVALID_CURSOR` | Fix the request; restart an expired cursor chain. |
| `401` | `UNAUTHORIZED` | Check the credential and host, then sign in again or rotate the token. |
| `403` | `FORBIDDEN` | Check the required scope, current role, project binding, and entitlement. |
| `404` | `NOT_FOUND` | Check the selected context and resource ID. Resources can be hidden by authorization, and an operation may be unavailable. |
| `409` | `CONFLICT` or an idempotency code | Read current state or follow the [idempotency recovery rules](https://docs.neatlogs.com/api-reference/idempotency). |
| `413`, `415` | `PAYLOAD_TOO_LARGE`, `UNSUPPORTED_MEDIA_TYPE` | Reduce the payload or use the declared content type. |
| `429` | `RATE_LIMITED` | Respect `Retry-After` and reduce request concurrency. |
| `500` | `INTERNAL_ERROR` or a response-contract failure | Retain the request ID; resolve unknown write outcomes before retrying. |
| `503` | `SERVICE_UNAVAILABLE` or another availability code | Retry only when the problem is retryable, with bounded backoff. |

Endpoint pages list their declared response statuses; the downloadable OpenAPI file contains the complete error schemas.

`GUEST_REVIEW_COMPLETION_RETRY_REQUIRED` is a `503` after the guest review response has been committed, while completion processing remains pending. Keep the same guest token, item, answers, and idempotency key when retrying. Do not create a second review or assume that the response was rolled back. Use bounded retries and retain the request ID if completion continues to fail.

### Rate-limit headers

Limits apply across credentials, actors, projects, organizations, and operation classes. Rotating tokens or switching projects does not guarantee more capacity. Read the actual headers on the response instead of assuming a fixed global quota.

Service-account administration mutations and service-account token minting, rotation and revocation use the shared `security-lifecycle` class. Its default token bucket holds **10 requests per applicable bucket** and replenishes at **10 requests per hour**. When an empty bucket is otherwise idle, one request slot replenishes in about six minutes; there is no fixed hourly reset boundary. Credential, actor, organization and other applicable buckets are checked together. Different endpoints, service accounts or tokens can therefore consume the same capacity; changing IDs does not provide a new independent quota.

Plan setup, rotation and cleanup together, leaving capacity for revocation. On `429`, honor the returned `Retry-After` before retrying rather than assuming a six-minute delay is always sufficient. The response headers describe the actual limiting bucket and take precedence over these defaults.

Default limits for each operation class, from the production rate-limit catalog:

| Class | Default limit |
| - | - |
| `standard-read` | 300 requests per minute |
| `metadata` | 120 requests per minute |
| `standard-write`, `security-read`, `guest-review-write` | 60 requests per minute |
| `search-analytics` | 30 requests per minute |
| `ai-compute`, `export-import-outbound` | 10 requests per minute |
| `security-lifecycle`, `destructive` | 10 requests per hour |

These are defaults. The response headers show the limit that applied to your request. If the rate limiter itself is unavailable, the API returns a retryable `503` with code `RATE_LIMITER_UNAVAILABLE` and `Retry-After: 1`.

| Header | Meaning |
| - | - |
| `RateLimit-Limit` | Capacity of the limiting request bucket |
| `RateLimit-Remaining` | Remaining capacity in that bucket |
| `RateLimit-Reset` | Unix timestamp in seconds when the limiting bucket fully replenishes |
| `Retry-After` | Minimum delay before retrying a throttled or retryable request |
| `X-NeatLogs-RateLimit-Policy` | Applied policy identifier |
| `X-NeatLogs-RateLimit-Version`, `X-NeatLogs-RateLimit-Limit`, `X-NeatLogs-RateLimit-Remaining`, `X-NeatLogs-RateLimit-Reset-After`, `X-NeatLogs-RateLimit-Dimension`, `X-NeatLogs-RateLimit-Degraded` | Vendor copies of the limit data, plus the limiting dimension and whether a degraded fallback was used |

Use bounded exponential backoff with jitter after the indicated delay. Retry a write with the exact original [idempotency key and request](https://docs.neatlogs.com/api-reference/idempotency); sending a new key after an unknown outcome can duplicate work.

---

## Idempotency and safe retries

https://docs.neatlogs.com/api-reference/idempotency

Retry mutations without creating a second logical operation.

Mutation endpoint pages declare whether `idempotency-key` is required. Reads reject this header with `400 IDEMPOTENCY_KEY_NOT_ALLOWED`.

For one logical write, generate one random key and keep it with the exact request until the outcome is known. Accepted formats are a canonical lowercase UUIDv4 or an unpadded canonical base64url value with 128 or 256 bits of entropy.

```http
Idempotency-Key: <random-uuid-v4>
```

A retry must use the same method, path, context, preconditions, query, body, and key. Authentication and authorization are checked again before a stored result is replayed. Results are retained for at least 24 hours according to the operation's policy.

### Recover from an unknown result

| Outcome | Action |
| - | - |
| Lost response, network failure, or retryable availability error | Retry the exact request with its original key and bounded backoff. |
| `409 IDEMPOTENCY_REQUEST_IN_PROGRESS` | Respect `Retry-After`, then retry the original request and key. |
| `409 IDEMPOTENCY_KEY_CONFLICT` | The key was reused for different input. Reconcile the prior outcome; use a new key only for a new intended write. |
| Revision or state conflict | Read current state and reconcile it before creating a new logical request with a new key. |

Some operations require a revision or explicit confirmation in addition to an idempotency key. The key does not bypass those checks.

### Secret-returning operations

Token minting and other selected secret-returning operations also require `X-NeatLogs-Secret-Replay-Key`: 32 random bytes encoded as unpadded base64url. Keep that key alongside the original request so a lost response can be recovered. The endpoint's schema describes the encrypted result envelope; it is not a plaintext token response.

Use the CLI's supported secret-handling commands where available, and deliver resulting secrets directly to protected storage. Never print a replay key or token into logs.

### CLI writes

Supported mutation commands accept `--idempotency-key` and can generate a key when omitted. For ordinary writes that do not return secrets, preserve a reported recovery key and repeat the original command with that key and identical input.

Secret-returning CLI commands keep their secret replay key only during that invocation. They can retry while running, but starting a new command generates a new replay key. If the process exits before its token result is safely stored, reconcile the token inventory and revoke only a token confirmed to have been created by that attempt before minting a replacement. Do not try to recover the old secret by rerunning the command with only its idempotency key. A direct API client can recover a secret response only when it has preserved both original keys and the exact request.

```bash
neatlogs projects update --name 'Support agent' \
  --idempotency-key '<random-uuid-v4>' --json
```

This example performs a write and requires the corresponding scope, project role, and operation availability. Inspect the [command reference](https://docs.neatlogs.com/cli/commands/projects) before running it.

---

## Pagination

https://docs.neatlogs.com/api-reference/pagination

Follow opaque cursors and bound the amount of data you collect.

List endpoints declare `limit` and `cursor` when pagination is supported. Page-size ceilings vary by operation: trace lists accept 1–50, while other lists may have different limits. Check the endpoint reference.

A paginated response includes a page object under `data`:

```json
{
  "hasMore": true,
  "limit": 5,
  "nextCursor": "<opaque-cursor>"
}
```

### Read the next page

Copy `data.page.nextCursor` unchanged into the next request's `cursor` query parameter. The example passes credentials through curl's stdin configuration; keep shell tracing off and do not log the configuration. Keep the credential, selected project, endpoint, filters, and sort consistent with the original request. Changing the page size is allowed.

```bash
curl --fail-with-body --silent --show-error --config - <<CURL_CONFIG
get
header = "Authorization: Bearer ${NEATLOGS_TOKEN}"
header = "x-project-id: ${NEATLOGS_PROJECT_ID}"
data-urlencode = "limit=5"
data-urlencode = "cursor=${NEXT_CURSOR}"
url = "https://app.neatlogs.com/api/v1/public/traces"
CURL_CONFIG
```

Stop when `hasMore` is false or `nextCursor` is null. Do not decode, edit, or construct cursors. Offset pagination is unsupported.

Cursors expire 15 minutes after the first cursor in a chain is issued. Following another page does not renew that lifetime. An invalid, expired, or mismatched cursor returns `400 PUBLIC_API_INVALID_CURSOR`; restart the list with the intended filters.

### Bound CLI collection

Cursor-list CLI commands can collect several pages with an explicit ceiling:

```bash
neatlogs traces list --all --max-items 500 --json
```

`--all` and `--max-items` must be supplied together. The ceiling is 1–1,000 items. When collection stops at the ceiling, the result retains a continuation cursor so you can resume. The [command reference](https://docs.neatlogs.com/cli/commands) identifies which commands support these options.

---

## API quickstart

https://docs.neatlogs.com/api-reference/quickstart

Create an automation identity and read project data with cURL.

Use a dedicated service account for applications, CI, scripts, and AI agents. For interactive terminal use, start with the [CLI quickstart](https://docs.neatlogs.com/cli).

### 1. Create a service-account token

Open [NeatLogs](https://app.neatlogs.com) and go to **Settings → Organization → Service accounts** in the appropriate organization. Only organization owners and admins can manage service accounts.

1. Create an account for this integration.
2. Bind the project it needs and select the minimum project role.
3. Mint an expiring token with `context:read` and `observability:read` for this quickstart.
4. Copy the one-time token directly into your secret manager or CI secret store. Save the bound project UUID for the requests below.

The selected project role and token scopes both restrict access. See [authentication](https://docs.neatlogs.com/api-reference/authentication) for the complete credential model.

Service-account setup and service-account token minting, rotation and revocation consume shared `security-lifecycle` capacity. The default token bucket holds 10 requests per applicable bucket and replenishes at 10 requests per hour. These limits can be shared across endpoints and identities within the applicable actor or organization context; they are not ten independent requests for each token. Leave capacity for cleanup, and honor `Retry-After` if a `429` delays rotation or revocation. See [rate-limit guidance](https://docs.neatlogs.com/api-reference/errors#rate-limit-headers) for bucket and retry details.

### 2. Provide credentials to your process

Inject `NEATLOGS_TOKEN` from your secret store and set the project UUID. Keep tokens out of source files, command arguments, logs, and shell history. The cURL examples below pass headers through stdin configuration. Keep shell tracing off and do not log that configuration.

```bash
export NEATLOGS_PROJECT_ID='<project-uuid>'
# NEATLOGS_TOKEN is supplied by your secret manager or CI environment.
```

For a local test in Bash, read the token without echoing it or including it in command history:

```bash
read -r -s -p 'Service-account token: ' NEATLOGS_TOKEN
printf '\n'
export NEATLOGS_TOKEN
```

### 3. Confirm the selected project

```bash
curl --fail-with-body --silent --show-error --config - <<CURL_CONFIG
header = "Authorization: Bearer ${NEATLOGS_TOKEN}"
header = "x-project-id: ${NEATLOGS_PROJECT_ID}"
url = "https://app.neatlogs.com/api/v1/public/project"
CURL_CONFIG
```

A successful response returns the authorized project metadata inside `data`. A `401` means the token is invalid, expired, revoked, or for a different host. A `403` means the token lacks a required scope, project binding, role, or entitlement.

### 4. Read recent traces

```bash
curl --fail-with-body --silent --show-error --config - <<CURL_CONFIG
header = "Authorization: Bearer ${NEATLOGS_TOKEN}"
header = "x-project-id: ${NEATLOGS_PROJECT_ID}"
url = "https://app.neatlogs.com/api/v1/public/traces?limit=5"
CURL_CONFIG
```

The response contains `data.traces` and `data.page`. An empty trace list is a valid result. Use `page.nextCursor` to [continue pagination](https://docs.neatlogs.com/api-reference/pagination).

- [List traces](https://docs.neatlogs.com/api-reference/endpoints/traces/get_api_v1_public_traces): Explore filters, page size limits, and response fields.
- [Handle errors](https://docs.neatlogs.com/api-reference/errors): Use error codes, request IDs, and bounded retries.

When the test finishes, remove the token from the shell and revoke disposable tokens in **Settings → Organization → Service accounts**.

```bash
unset NEATLOGS_TOKEN
```

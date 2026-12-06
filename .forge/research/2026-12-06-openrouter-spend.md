# OpenRouter: tracking spend without client logs

**Bottom line:** OpenRouter can split spend by workspace, API key, key tag, org member, model and single request. It has no per-request "task" tag, so use one key per task or agent role and read its usage.

## 1. Per request
- Every response includes `usage` with token counts and `cost` in credits; no flag is needed. Streams deliver it in the terminal `response.completed` or `response.incomplete` event. ([Usage Accounting](https://openrouter.ai/docs/cookbook/administration/usage-accounting))
- `usage: {include: true}` and `stream_options.include_usage` are deprecated and have no effect; full usage is always returned. ([Usage Accounting](https://openrouter.ai/docs/cookbook/administration/usage-accounting))
- `cost` is the amount charged to your account. `cost_details.upstream_inference_cost` is the provider's cost, split into input and output on the Responses API. ([Usage Accounting](https://openrouter.ai/docs/cookbook/administration/usage-accounting))
- `GET /api/v1/generation?id=<id>` retrieves usage later by generation ID. On that route `upstream_inference_cost` is filled only for BYOK requests, otherwise 0 or null. ([Usage Accounting](https://openrouter.ai/docs/cookbook/administration/usage-accounting))

## 2. Key usage endpoint
- `GET /api/v1/key` returns `label`, `limit`, `limit_reset`, `limit_remaining`, `include_byok_in_limit`, `usage` (all-time), `usage_daily`, `usage_weekly`, `usage_monthly`, `byok_usage*`, `budgets[]`, `effective_budget`, `expires_at`, `organization_id`, `workspace_id` and `free_model_daily_requests`. ([Limits](https://openrouter.ai/docs/api-reference/limits))
- Windows are UTC: daily is the current UTC day, weekly starts Monday, monthly is the current UTC month. ([Limits](https://openrouter.ai/docs/api-reference/limits))
- `budgets[]` and `effective_budget` carry `limit_usd`, `spend_usd`, `remaining_usd`, `reset_interval` (daily, weekly, monthly or null), `resets_at` and `scope` (member, api_key, workspace, key_limit, guardrail scopes). ([Limits](https://openrouter.ai/docs/api-reference/limits))
- Counter freshness is not stated in the pages read (uncertain). Recalled from older docs and not re-verified: `/api/v1/auth/key` is the legacy alias, and its usage was cached with about a 15-minute lag.

## 3. Provisioning and management API
- Endpoints: `POST /api/v1/keys`, `GET /api/v1/keys`, `GET /api/v1/keys/{hash}`, `PATCH` and `DELETE /api/v1/keys/{hash}`. A management key is required. ([Limits](https://openrouter.ai/docs/api-reference/limits), [APIKeys SDK ref](https://openrouter.ai/docs/client-sdks/typescript/sdks/apikeys/README.md))
- Create body: `name`, `limit`, `limit_reset` (daily, weekly or monthly), `expires_at`, `include_byok_in_limit`. The plaintext key is returned once. ([Limits](https://openrouter.ai/docs/api-reference/limits), [APIKeys SDK ref](https://openrouter.ai/docs/client-sdks/typescript/sdks/apikeys/README.md))
- Update body: `name`, `limit`, `limit_reset`, `disabled`, `include_byok_in_limit`. ([APIKeys SDK ref](https://openrouter.ai/docs/client-sdks/typescript/sdks/apikeys/README.md))
- Key writes are capped at 10,000 per day per account, reads do not count, and per-IP burst limits apply. Set `expires_at` instead of deleting short-lived keys. ([Limits](https://openrouter.ai/docs/api-reference/limits))
- Recipe: mint one key per task or agent role, then call `GET /api/v1/key` with it to read `usage*` and `limit_remaining`. ([Limits](https://openrouter.ai/docs/api-reference/limits), [APIKeys SDK ref](https://openrouter.ai/docs/client-sdks/typescript/sdks/apikeys/README.md))

## 4. `user` field and metadata
- Optional `user` string on chat completions and image generation holds a stable end-user ID. OpenRouter hashes it before sending it upstream. ([User Tracking](https://openrouter.ai/docs/cookbook/administration/user-tracking))
- On the Responses API use `safety_identifier`; it sets only the abuse-isolation identity and does not attribute requests. ([User Tracking](https://openrouter.ai/docs/cookbook/administration/user-tracking))
- Orgs can register these IDs with `POST`, `GET`, `PATCH` and `DELETE /api/v1/external-users` (management key). ([User Tracking](https://openrouter.ai/docs/cookbook/administration/user-tracking))
- Analytics accepts `api_key_id`, `api_key_tag` and `user` dimensions, so keys can carry tags (inferred from the dimension name). ([Analytics SDK ref](https://openrouter.ai/docs/client-sdks/typescript/sdks/analytics/README.md)) `user` needs `org_members:view`, so it probably means org member, not end user (uncertain).

## 5. Activity and exports
- The `openrouter.ai/activity` dashboard shows Spend, Tokens and Requests. Periods run from 1 Hour to 1 Year, grouped by Model, API Key or Creator (org member). Export is CSV or PDF, from the UI; no export API is described. ([Activity Export](https://openrouter.ai/docs/cookbook/administration/activity-export))
- A key owner can deep-link to that key's activity page using the SHA-256 hash of the key. ([OAuth PKCE guide](https://openrouter.ai/docs/guides/overview/auth))
- `getUserActivity` returns the last 30 completed UTC days grouped by endpoint, filterable by `workspace_id`, `api_key_hash` and `user_id` (member). Management key. ([Analytics SDK ref](https://openrouter.ai/docs/client-sdks/typescript/sdks/analytics/README.md))
- `queryAnalytics` takes metrics, dimensions, filters, `granularity` and a time range; `getAnalyticsMeta` lists valid values. It needs `analytics:view`. ([Analytics SDK ref](https://openrouter.ai/docs/client-sdks/typescript/sdks/analytics/README.md))

## 6. Observability integrations
- The Observability API (management key) lists, creates, updates and deletes destinations, for example `type: "langfuse"`. At most 5 enabled destinations per workspace. ([Observability SDK ref](https://openrouter.ai/docs/client-sdks/typescript/sdks/observability/README.md))
- The docs nav also lists Broadcast, Logs, Input & Output Logging and a Langfuse guide. Their content was not read. ([docs index](https://openrouter.ai/docs/llms.txt))

## How to map it
- Per project: a workspace or a key tag, then `queryAnalytics` grouped by `workspace` or `api_key_tag`.
- Per task or agent role: one key each, read with `GET /api/v1/key` or `queryAnalytics` by `api_key_id`.
- Per request: `usage.cost` from each response, or `GET /api/v1/generation?id=` later.
- Per end user: send `user`, and register it as an external user. Whether spend can be grouped by it is unconfirmed.

## Gaps: not found
- The full field list of `GET /api/v1/generation`, including whether it returns key, user or workspace.
- Stated latency or caching for the `GET /api/v1/key` counters.
- Whether `GET /api/v1/keys` returns `usage_daily`, `usage_weekly` or `usage_monthly` per key.
- A session ID or free-form tag on each request.
- Whether the request `user` value can be filtered in Activity, CSV or analytics.
- CSV export filtered by key or user.
- Broadcast payload, Langfuse payload fields and App Attribution fields.
- Exact HTTP paths and metric names of the Analytics endpoints. An unread guide may cover them: https://openrouter.ai/docs/cookbook/administration/analytics-cost-control

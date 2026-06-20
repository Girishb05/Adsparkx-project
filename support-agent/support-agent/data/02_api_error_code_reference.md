# API Error Code Reference

Product: CloudNova Platform
Category: API / Developer Tools
Last Updated: 2026-03-30

## Overview

This is the canonical reference for HTTP status codes and CloudNova-specific
error codes returned by the REST API. All error responses follow this JSON
shape:

```
{
  "error": {
    "code": "string",
    "message": "string",
    "trace_id": "string",
    "documentation_url": "string"
  }
}
```

## Section 1: 4xx Client Errors

| HTTP Status | Error Code | Meaning |
|---|---|---|
| 400 | invalid_request | Malformed JSON body or missing required field |
| 401 | invalid_token | See Authentication Troubleshooting Guide |
| 403 | insufficient_scope | Token lacks required permission |
| 403 | account_suspended | Account is suspended, usually for billing |
| 404 | resource_not_found | The requested resource ID does not exist |
| 409 | resource_conflict | A resource with that unique key already exists |
| 422 | validation_failed | Field values failed validation; see `details` array |
| 429 | rate_limit_exceeded | Too many requests; see Retry-After header |

## Section 2: 5xx Server Errors

| HTTP Status | Error Code | Meaning |
|---|---|---|
| 500 | internal_error | Unexpected server fault; safe to retry with backoff |
| 502 | upstream_error | A downstream dependency failed; check status page |
| 503 | service_unavailable | Planned maintenance or capacity issue |
| 504 | gateway_timeout | Request exceeded 30s processing limit |

## Section 3: Retry Guidance

- 5xx errors and 429: retry with exponential backoff, starting at 1s,
  doubling each attempt, capped at 5 retries.
- 4xx errors (except 429): do not retry without changing the request,
  as the request itself is invalid.
- Idempotency: all POST endpoints that create resources accept an
  `Idempotency-Key` header. Reusing the same key within 24 hours returns
  the original response instead of creating a duplicate resource.

## Section 4: Webhook Delivery Errors

Webhook endpoints that return non-2xx responses are retried on a backoff
schedule: immediately, then 1m, 5m, 30m, 2h, 6h, and 12h. After 7 failed
attempts the webhook subscription is automatically disabled and an email
notification is sent to the account owner. Subscriptions can be
re-enabled from Settings > Webhooks.

## Section 5: Where to Find trace_id

Every error response includes a `trace_id`. This identifier lets support
engineers locate the exact request in internal logs, including the full
stack trace and upstream service calls. Always include the trace_id when
escalating an issue — without it, resolution time increases significantly
because the request cannot be located.

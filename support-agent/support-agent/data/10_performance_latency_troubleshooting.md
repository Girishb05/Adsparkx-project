# Diagnosing Slow Performance and Latency Issues

Product: CloudNova Platform
Category: Reliability & Operations
Last Updated: 2026-05-20

## Section 1: First Steps

Before assuming a platform-wide issue, check status.cloudnova.io for any
active incident in your region. CloudNova operates in four regions:
us-east, us-west, eu-west, and ap-southeast. Latency issues are often
region-specific.

## Section 2: Common Client-Side Causes

1. **Wrong regional endpoint:** Using `api.cloudnova.io` (which routes to
   us-east by default) from a client physically located in ap-southeast
   adds significant round-trip latency. Use the region-specific endpoint
   (e.g., `api-ap-southeast.cloudnova.io`) for lower latency.
2. **Connection pooling disabled:** Opening a new TCP/TLS connection per
   request adds 100-300ms of overhead. Most HTTP client libraries
   support connection reuse/keep-alive; ensure it's enabled.
3. **Large response payloads without field filtering:** Many list
   endpoints support a `fields` query parameter to return only needed
   fields, substantially reducing payload size and parse time for large
   result sets.
4. **N+1 query patterns:** Fetching a list, then making one additional
   API call per item to get details, multiplies latency linearly with
   list size. Use the `expand` parameter (supported on most list
   endpoints) to include related data in a single call.

## Section 3: Measuring Where Time Goes

Every response includes a `X-Response-Time` header (server-side
processing time only, excludes network transit). If your observed
total latency is much higher than `X-Response-Time`, the bottleneck is
network transit or client-side processing, not the CloudNova backend.

## Section 4: Known Latency Characteristics by Operation

| Operation Type | Typical p50 | Typical p99 |
|---|---|---|
| Simple GET (single resource) | 45ms | 180ms |
| List with filters | 90ms | 400ms |
| Write operations (POST/PUT) | 120ms | 500ms |
| Async export trigger | 60ms | 250ms |
| Batch operations (500 records) | 800ms | 2500ms |

Sustained latency significantly above these p99 figures across many
requests, ruling out the client-side causes above, suggests a backend
issue and should be escalated with example `trace_id` values and
timestamps.

## Section 5: When to Escalate

Escalate to support with specific request examples (trace_id,
timestamp, endpoint) if:
- Latency is consistently and significantly above the p99 figures in
  Section 4 after ruling out client-side causes.
- The status page shows no active incident but you observe a clear,
  sustained regression starting at an identifiable point in time.
- The issue is causing measurable business impact (e.g., customer-facing
  timeouts), which should be flagged in the ticket so it can be
  prioritized appropriately.

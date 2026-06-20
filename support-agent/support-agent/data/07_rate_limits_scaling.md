# Rate Limits and Scaling Guide

Product: CloudNova Platform
Category: API / Developer Tools
Last Updated: 2026-04-02

## Section 1: Default Rate Limits by Plan

| Plan | Requests/min | Burst Limit | Concurrent Connections |
|---|---|---|---|
| Starter | 60 | 100 | 10 |
| Growth | 600 | 1,200 | 50 |
| Business | 3,000 | 6,000 | 200 |
| Enterprise | Custom | Custom | Custom |

Rate limits are applied per API key, not per account. An account with
multiple API keys has the limit applied separately to each key.

## Section 2: Reading Rate Limit Headers

Every API response includes these headers:
- `X-RateLimit-Limit`: requests allowed in the current window
- `X-RateLimit-Remaining`: requests remaining in the current window
- `X-RateLimit-Reset`: Unix timestamp when the window resets

When `X-RateLimit-Remaining` reaches 0, subsequent requests return 429
until the reset timestamp passes.

## Section 3: Designing for Rate Limits

- Implement a token-bucket or leaky-bucket limiter client-side that
  matches your plan's limit, rather than reacting only to 429 responses.
- Batch operations where the API supports it (e.g., `/v2/records/batch`
  accepts up to 500 records per call) rather than looping single-record
  calls.
- Use webhooks instead of polling wherever an equivalent webhook event
  exists — polling is the single largest contributor to avoidable rate
  limit consumption we observe across customer integrations.

## Section 4: Requesting a Limit Increase

Business and Enterprise customers experiencing legitimate sustained load
near their limit can request a custom limit increase. This requires:
1. A description of the use case and expected request volume.
2. Confirmation that batch/webhook optimizations (Section 3) are
   already in use, since most "rate limit" requests are resolved by
   better client design rather than a higher ceiling.

Requests are reviewed by the infrastructure team and typically take 3-5
business days, as they may involve provisioning additional capacity.

## Section 5: Sudden Traffic Spikes

If you anticipate a temporary spike (e.g., a product launch), notify
support at least 5 business days in advance so infrastructure can
pre-scale. Unannounced spikes that exceed your plan's burst limit will
be throttled with 429s even if the overall monthly volume would
otherwise be within plan limits — burst limits protect platform
stability for all customers and cannot be bypassed retroactively.

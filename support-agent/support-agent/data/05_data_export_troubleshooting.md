# Data Export and Integration Timeout Troubleshooting

Product: CloudNova Platform
Category: Data & Integrations
Last Updated: 2026-04-28

## Section 1: Synchronous Export Limits

The `/v2/exports` endpoint generates exports synchronously for datasets
under 50MB. Requests exceeding this size return HTTP 413
(`payload_too_large`) and must use the asynchronous export flow instead.

## Section 2: Asynchronous Export Flow

1. POST to `/v2/exports/async` with your filter parameters. This returns
   an `export_id` and status `queued`.
2. Poll GET `/v2/exports/async/{export_id}` until status is `completed`
   or `failed`. Typical completion time is 2-10 minutes depending on
   dataset size, but can take up to 1 hour for datasets over 5GB.
3. On completion, the response includes a signed `download_url` valid
   for 24 hours.

Webhooks can replace polling: subscribe to the `export.completed` event
to receive a push notification instead.

## Section 3: Common Timeout Causes

- **Client-side HTTP timeout too short:** Many HTTP client libraries
  default to a 30-second timeout. For synchronous exports approaching
  the 50MB limit, processing can take 45-60 seconds. Increase your
  client timeout to at least 120 seconds for synchronous export calls.
- **Filter parameters too broad:** Exporting an entire account's history
  without date-range filters is the most common cause of slow exports.
  Always specify `start_date` and `end_date` parameters.
- **Concurrent export limit reached:** Each account may have at most 3
  async exports in `queued` or `processing` state simultaneously.
  Additional requests return 429 until a slot frees up.

## Section 4: Integration-Specific Notes

### Salesforce Connector
The CloudNova-Salesforce connector syncs every 15 minutes by default.
If records appear missing, check Settings > Integrations > Salesforce >
Sync Log for field-mapping errors, which are the most common cause of
silently dropped records (the sync reports "success" but skips records
that fail validation against Salesforce's required fields).

### Zapier / Webhooks
Webhook payloads are capped at 256KB. Exports or events exceeding this
size are truncated, with a `truncated: true` flag added to the payload.
For large datasets, use the async export flow instead of webhooks.

## Section 5: When Exports Repeatedly Fail

If an async export status remains `failed` after retrying with a
narrower date range, capture the `export_id` and contact support. Export
failures tied to data corruption or backend storage issues cannot be
resolved by the customer and require backend engineering investigation.

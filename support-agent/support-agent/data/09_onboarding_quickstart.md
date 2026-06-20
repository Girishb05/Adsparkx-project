# Onboarding and Quickstart Guide

Product: CloudNova Platform
Category: Getting Started
Last Updated: 2026-01-20

## Section 1: Creating Your First Project

After signup, create a project from the dashboard (Projects > New
Project). Each project gets its own isolated API keys, webhook
endpoints, and usage quota tracking, even within the same account. Most
customers use separate projects for development, staging, and
production environments.

## Section 2: Generating API Credentials

Navigate to Project Settings > API Keys > Generate New Key. Keys are
shown in full only once at creation time; afterward only the last 4
characters are displayed. If you lose a key, you must revoke it and
generate a new one — CloudNova does not store keys in retrievable
plaintext form.

## Section 3: Your First API Call

```
curl -X GET https://api.cloudnova.io/v2/account \
  -H "Authorization: Bearer YOUR_API_KEY"
```

A successful response returns your account ID, plan tier, and current
usage summary. If this fails, see the API Authentication Troubleshooting
Guide.

## Section 4: SDKs and Client Libraries

Official SDKs are maintained for Python, Node.js, Go, and Java, all
available via standard package managers (pip, npm, go get, Maven).
Community-maintained SDKs exist for Ruby and PHP but are not officially
supported by CloudNova engineering.

## Section 5: Sandbox vs Production

The sandbox environment (`api.sandbox.cloudnova.io`) mirrors production
functionality but uses synthetic data and does not incur usage charges.
Sandbox data is reset every Sunday at 00:00 UTC. Use sandbox for
integration testing; never point production traffic at it.

## Section 6: Inviting Team Members

Settings > Team > Invite Member sends an email invitation. Roles
available: Owner (full control, billing access), Admin (full control,
no billing), Developer (API keys, no billing or team management), and
Viewer (read-only dashboard access). Only Owners can change billing
information or cancel the subscription.

## Section 7: Recommended First-Week Checklist

1. Create separate projects for each environment.
2. Set up webhook endpoints for events you care about rather than
   polling.
3. Configure usage alerts (Settings > Billing > Usage Alerts) to be
   notified before hitting plan limits.
4. Invite team members with appropriately scoped roles.
5. Review the Rate Limits and Scaling Guide before load testing.

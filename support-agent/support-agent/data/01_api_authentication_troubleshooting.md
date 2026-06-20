# API Authentication Troubleshooting Guide

Product: CloudNova Platform
Category: API / Developer Tools
Last Updated: 2026-04-12

## Overview

CloudNova APIs use OAuth 2.0 bearer tokens for authentication. This guide
covers the most common authentication failures, their root causes, and
step-by-step resolution paths.

## Section 1: Common Error Codes

### Error 401 - invalid_token
Returned when the access token is missing, malformed, expired, or has been
revoked. Token lifetime is 3600 seconds (1 hour) for standard tokens and
86400 seconds (24 hours) for service-account tokens.

Root causes:
1. Token expired (most common — accounts for ~70% of 401 errors)
2. Token was generated for the wrong environment (sandbox token used
   against production endpoint, or vice versa)
3. Clock skew greater than 300 seconds between client and CloudNova auth
   servers causes JWT `iat`/`exp` validation to fail
4. Token was revoked manually via the dashboard or API key rotation

### Error 403 - insufficient_scope
The token is valid but lacks the required OAuth scope for the requested
operation. Each API endpoint documents its required scopes in the
Reference docs. Common missing scopes: `billing:read`, `infra:write`,
`webhooks:manage`.

### Error 400 - invalid_grant
Returned during the token exchange step, typically when:
- The authorization code has already been used (codes are single-use)
- The authorization code has expired (codes expire after 60 seconds)
- The redirect_uri does not exactly match the one registered for the
  client application (including trailing slashes and protocol)

## Section 2: Step-by-Step Resolution

1. Confirm which environment you are targeting. Sandbox base URL is
   `https://api.sandbox.cloudnova.io`, production is `https://api.cloudnova.io`.
   Tokens are NOT interchangeable between environments.
2. Decode the JWT (without verifying) using a tool like jwt.io to inspect
   the `exp` (expiration) and `iat` (issued at) claims.
3. Check your system clock. Run `date -u` and compare to an NTP source.
   CloudNova auth servers reject tokens if local clock skew exceeds 5 minutes.
4. If the token is expired, request a new one via the `/oauth/token`
   endpoint using your refresh_token (grant_type=refresh_token) rather
   than re-running the full authorization flow.
5. If you receive `insufficient_scope`, re-authorize the application and
   ensure the requested scopes match what your integration needs. Scopes
   are requested at authorization time and cannot be upgraded without
   re-consent.
6. If the problem persists after these steps, capture the full response
   body (it includes a `trace_id`) and escalate to support with that ID.

## Section 3: Service Account Tokens

Service accounts (used for server-to-server integrations) authenticate
via JWT assertion (RFC 7523) rather than the standard authorization code
flow. Common pitfalls:

- The private key used to sign the JWT must match the public key
  uploaded to the service account configuration exactly. Re-uploading a
  regenerated key pair invalidates all previously issued tokens.
- The `aud` (audience) claim must be set to
  `https://auth.cloudnova.io/oauth/token` exactly, including protocol.
- Service account tokens cannot be used for actions that require
  user-level consent (e.g., modifying another user's profile).

## Section 4: Rate Limiting Interactions with Auth

Authentication endpoints are rate-limited separately from data endpoints:
- `/oauth/token`: 30 requests per minute per client_id
- Exceeding this returns HTTP 429 with a `Retry-After` header

Repeatedly requesting new tokens instead of reusing valid ones until
expiry is the most common cause of hitting this limit. Implement token
caching with expiry-aware refresh logic in your client.

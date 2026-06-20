# Account Security and Access Control

Product: CloudNova Platform
Category: Security & Account Management
Last Updated: 2026-05-08

## Section 1: Multi-Factor Authentication (MFA)

MFA is optional for Starter and Growth plans, and mandatory for all
members on Business and Enterprise plans as of March 2026. Supported
methods: TOTP authenticator apps (Google Authenticator, Authy), and
hardware security keys (WebAuthn/FIDO2). SMS-based MFA was deprecated
in January 2026 due to SIM-swapping risk and is no longer offered for
new enrollments.

## Section 2: Single Sign-On (SSO)

Enterprise plans support SAML 2.0 and OIDC-based SSO. Setup requires:
1. Identity provider metadata XML (for SAML) or client credentials
   (for OIDC), provided by your IT team.
2. Domain verification via DNS TXT record.
3. Configuration of attribute/claim mapping for role assignment.

Once SSO is enforced for a domain, password-based login is disabled for
all users on that domain, including the original account owner. This is
a deliberate security control, not a bug — emergency access in this
scenario requires a verified request through the account recovery
process described in Section 4.

## Section 3: API Key Management

API keys (distinct from OAuth tokens) are used for simpler
server-to-server use cases. Best practices:
- Rotate keys at least every 90 days.
- Scope keys to the minimum required permission set; avoid using
  account-owner-level keys for routine integrations.
- Never embed keys in client-side code or public repositories. CloudNova
  runs automated scanning of public GitHub repos for leaked keys and
  will automatically revoke any key detected this way, sending an email
  alert to the account owner.

## Section 4: Account Recovery and Suspicious Activity

If you suspect unauthorized account access:
1. Immediately rotate all API keys and OAuth client secrets from
   Settings > Security.
2. Review the Account Activity Log (Settings > Security > Activity Log)
   for unrecognized logins, API calls, or permission changes.
3. Enable MFA if not already active.

**Any report of suspected account compromise, unauthorized access, or a
locked-out account owner must be escalated to a human security
specialist immediately.** Automated support cannot verify identity for
account-recovery purposes or make changes to account ownership, as doing
so incorrectly creates serious security risk.

## Section 5: Data Privacy and Deletion Requests

Requests to delete account data (under GDPR, CCPA, or similar
regulations) are processed by the Privacy team, not general support.
Submit these via privacy@cloudnova.io. Standard turnaround is 30 days.
These requests are never handled by the automated support flow because
they require legal verification of the requester's identity and
authority.

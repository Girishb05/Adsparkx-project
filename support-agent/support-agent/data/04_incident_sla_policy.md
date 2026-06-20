# Service Incidents and Uptime SLA Policy

Product: CloudNova Platform
Category: Reliability & Operations
Last Updated: 2026-05-15

## Section 1: Uptime Commitment

CloudNova commits to 99.9% monthly uptime for Business and Enterprise
plans, and 99.5% for Growth and Starter plans, measured across all
regions combined for the core API and dashboard services.

## Section 2: SLA Credit Schedule

If monthly uptime falls below the committed threshold, affected
customers on Business/Enterprise plans receive service credits:

| Monthly Uptime | Service Credit |
|---|---|
| 99.0% – 99.9% | 10% of monthly fee |
| 95.0% – 99.0% | 25% of monthly fee |
| Below 95.0% | 50% of monthly fee |

Credits must be requested within 30 days of the incident via a support
ticket referencing the incident ID from the status page. Credits are
applied to the following month's invoice and are not paid out in cash.

## Section 3: Incident Severity Levels

- **Sev 1 (Critical):** Full service outage or data loss risk affecting
  all customers. Target acknowledgment: 15 minutes. Status page updated
  within 30 minutes.
- **Sev 2 (Major):** Significant degradation affecting a subset of
  customers or regions (e.g., elevated error rates, latency spikes).
  Target acknowledgment: 1 hour.
- **Sev 3 (Minor):** Limited impact, workaround available. Target
  acknowledgment: 4 hours during business hours.

## Section 4: How to Check Current Status

Real-time incident status is published at status.cloudnova.io, including
historical uptime data per region and per service component. Subscribe
to incident notifications via email, SMS, or webhook from that page.

## Section 5: Business Impact Communication

For Sev 1 and Sev 2 incidents affecting Enterprise accounts, the
assigned Customer Success Manager proactively reaches out with an
estimated resolution time and business-impact summary within 1 hour of
incident declaration. Enterprise customers can also request a post-
incident review (PIR) document, delivered within 5 business days of
resolution, detailing root cause, timeline, and remediation steps.

## Section 6: When This Requires Escalation

General status inquiries can be answered from the status page and this
document. However, any request for **expedited resolution commitments,
custom SLA terms, or compensation beyond the standard credit schedule**
must be escalated to a human account manager, since automated support
is not authorized to make commitments outside this published policy.

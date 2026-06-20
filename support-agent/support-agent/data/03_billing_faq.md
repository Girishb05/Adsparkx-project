# Billing FAQ

Product: CloudNova Platform
Category: Billing & Accounts
Last Updated: 2026-05-02

## Section 1: Billing Cycle Basics

Q: When am I charged?
A: CloudNova bills monthly on the anniversary of your subscription start
date. Usage-based charges (API calls, storage, egress) are calculated
from the 1st to the last day of the calendar month and added to the next
invoice, billed in arrears.

Q: What payment methods are accepted?
A: Credit card (Visa, Mastercard, Amex), ACH debit (US accounts only),
and wire transfer for Enterprise plans with annual contracts.

Q: Can I get an invoice instead of automatic card billing?
A: Yes, on Business and Enterprise plans. Contact billing@cloudnova.io to
switch to invoice billing with net-30 terms.

## Section 2: Plan Tiers and Pricing

| Plan | Monthly Base | Included API Calls | Overage Rate |
|---|---|---|---|
| Starter | $0 | 10,000/mo | $0.0015 per call |
| Growth | $99 | 250,000/mo | $0.0010 per call |
| Business | $499 | 2,000,000/mo | $0.0006 per call |
| Enterprise | Custom | Custom | Negotiated |

Storage is billed at $0.023/GB-month across all plans. Egress bandwidth
is billed at $0.09/GB after the first 100GB/month, which is free on all
plans.

## Section 3: Disputes and Refunds

Q: I was charged for usage I don't recognize.
A: Usage charges are calculated from server-side request logs and are
generally accurate, but billing disputes are reviewed case by case.
Refund requests must be submitted within 60 days of the charge.
**Billing disputes above $500 or involving suspected fraud must be
escalated to a human billing specialist — automated support cannot
authorize refunds or credits.**

Q: My card was declined and now my account shows "suspended."
A: Accounts move to "past due" after the first failed charge, with a
7-day grace period during which service continues uninterrupted. After
7 days without successful payment, the account is suspended: API access
is blocked but data is retained for 30 days. Update your payment method
in Settings > Billing to immediately retry the charge and restore access.

Q: How do I cancel my subscription?
A: Cancel anytime from Settings > Billing > Cancel Subscription. You
retain access through the end of the current billing period. No partial
refunds are issued for the remainder of a billing cycle, per the Terms
of Service.

## Section 4: Enterprise Contract Changes

Any modification to an active Enterprise contract — including seat
count changes, term length changes, custom SLA terms, or early
termination — requires review by the account's assigned Customer
Success Manager and the legal/contracts team. This category of request
**always requires human escalation** regardless of how it is phrased, as
automated systems are not authorized to alter contractual terms.

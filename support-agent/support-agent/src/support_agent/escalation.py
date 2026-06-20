"""
Escalation decision engine.

Implements all escalation triggers from the assignment spec:
- No relevant information found in the knowledge base
- Low retrieval confidence
- User remains dissatisfied after multiple interactions
- Billing, legal, or account-sensitive issues
- Issue cannot be resolved using available documentation
- Explicit human request

All thresholds/keyword lists are read from EscalationConfig, making the
criteria configurable without code changes.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

from .config import EscalationConfig
from .vector_store import RetrievalResult


@dataclass
class EscalationDecision:
    should_escalate: bool
    reasons: list[str] = field(default_factory=list)
    matched_keywords: list[str] = field(default_factory=list)
    priority: str = "normal"  # "low" | "normal" | "high" | "urgent"


def _check_sensitive_topics(message: str, config: EscalationConfig) -> list[str]:
    lower = message.lower()
    matched = []
    for kw in config.sensitive_keywords:
        pattern = r"\b" + re.escape(kw) + r"\b"
        if re.search(pattern, lower):
            matched.append(kw)
    return matched


def _check_explicit_human_request(message: str, config: EscalationConfig) -> bool:
    lower = message.lower()
    return any(phrase in lower for phrase in config.human_request_phrases)


def _check_dollar_threshold(message: str, config: EscalationConfig) -> float | None:
    """Detect a dollar amount mentioned in the message; returns the
    largest amount found, or None."""
    matches = re.findall(r"\$\s?([\d,]+(?:\.\d{1,2})?)", message)
    amounts = []
    for m in matches:
        try:
            amounts.append(float(m.replace(",", "")))
        except ValueError:
            continue
    return max(amounts) if amounts else None


def evaluate_escalation(
    message: str,
    retrieval_results: list[RetrievalResult],
    config: EscalationConfig,
    unresolved_turn_count: int = 0,
    cumulative_frustration_score: float = 0.0,
    persona: str | None = None,
) -> EscalationDecision:
    """Evaluate all configured escalation triggers and return a decision.

    `unresolved_turn_count`: how many prior turns on this issue ended
        without the user confirming resolution.
    `cumulative_frustration_score`: 0-1 running estimate of dissatisfaction
        across the conversation (caller maintains this).
    """
    if not config.enabled:
        return EscalationDecision(should_escalate=False)

    reasons: list[str] = []
    matched_keywords: list[str] = []
    priority = "normal"

    best_score = max((r.score for r in retrieval_results), default=0.0)

    # --- Trigger: no relevant information found at all -----------------
    if config.escalate_on_no_relevant_info and best_score < config.no_match_score:
        reasons.append(
            f"No sufficiently relevant knowledge base content found "
            f"(best match score {best_score:.2f} < threshold {config.no_match_score})."
        )

    # --- Trigger: low retrieval confidence (found something, but weak) --
    elif config.escalate_on_low_confidence and best_score < config.low_confidence_threshold:
        reasons.append(
            f"Retrieval confidence is low (best match score {best_score:.2f} "
            f"< threshold {config.low_confidence_threshold}); answer may not "
            f"fully address the issue."
        )

    # --- Trigger: sensitive topic (billing/legal/security/contract) -----
    if config.escalate_on_sensitive_topics:
        kws = _check_sensitive_topics(message, config)
        if kws:
            matched_keywords.extend(kws)
            reasons.append(
                f"Message touches a sensitive category requiring human "
                f"authority (matched: {', '.join(kws)})."
            )
            priority = "high"

    # --- Trigger: explicit dollar amount above billing dispute threshold-
    amount = _check_dollar_threshold(message, config)
    if amount is not None and amount >= config.billing_dispute_dollar_threshold:
        reasons.append(
            f"Billing amount mentioned (${amount:,.2f}) meets or exceeds the "
            f"dispute escalation threshold (${config.billing_dispute_dollar_threshold:,.2f})."
        )
        priority = "high"

    # --- Trigger: explicit request for a human -----------------------
    if config.escalate_on_explicit_request and _check_explicit_human_request(message, config):
        reasons.append("Customer explicitly requested a human representative.")
        priority = "high"

    # --- Trigger: repeated dissatisfaction across turns -----------------
    if config.escalate_on_repeated_dissatisfaction:
        if unresolved_turn_count >= config.max_unresolved_turns:
            reasons.append(
                f"Issue remains unresolved after {unresolved_turn_count} turns "
                f"(threshold: {config.max_unresolved_turns})."
            )
            priority = "high" if priority != "urgent" else priority
        if cumulative_frustration_score >= config.frustration_escalation_score:
            reasons.append(
                f"Cumulative frustration score {cumulative_frustration_score:.2f} "
                f"meets escalation threshold {config.frustration_escalation_score}."
            )
            priority = "urgent"

    should_escalate = len(reasons) > 0
    return EscalationDecision(
        should_escalate=should_escalate,
        reasons=reasons,
        matched_keywords=matched_keywords,
        priority=priority if should_escalate else "normal",
    )

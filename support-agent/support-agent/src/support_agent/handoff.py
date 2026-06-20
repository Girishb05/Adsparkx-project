"""
Builds a structured handoff summary when a conversation is escalated to
a human agent, per the escalation process policy in the knowledge base
(see 15_escalation_process_policy.md, Section 3: Required Handoff
Information).
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone

from .escalation import EscalationDecision
from .persona_detector import PersonaResult
from .vector_store import RetrievalResult


@dataclass
class HandoffSummary:
    timestamp: str
    persona_label: str
    persona_confidence: float
    issue_summary: str
    conversation_excerpt: list[str]
    escalation_reasons: list[str]
    priority: str
    kb_articles_shown: list[str]
    identifiers_mentioned: list[str]
    suggested_next_step: str

    def render(self) -> str:
        lines = [
            "=" * 60,
            "HUMAN HANDOFF SUMMARY",
            "=" * 60,
            f"Timestamp: {self.timestamp}",
            f"Priority: {self.priority.upper()}",
            f"Detected Persona: {self.persona_label} (confidence {self.persona_confidence:.0%})",
            "",
            "Issue Summary:",
            f"  {self.issue_summary}",
            "",
            "Reason(s) for Escalation:",
        ]
        for r in self.escalation_reasons:
            lines.append(f"  - {r}")
        lines.append("")
        if self.kb_articles_shown:
            lines.append("Knowledge Base Articles Already Referenced:")
            for a in self.kb_articles_shown:
                lines.append(f"  - {a}")
            lines.append("")
        if self.identifiers_mentioned:
            lines.append("Identifiers Mentioned (trace_id/export_id/account/ticket):")
            for i in self.identifiers_mentioned:
                lines.append(f"  - {i}")
            lines.append("")
        if self.conversation_excerpt:
            lines.append("Recent Conversation Excerpt:")
            for turn in self.conversation_excerpt[-6:]:
                lines.append(f"  {turn}")
            lines.append("")
        lines.append("Suggested Next Step:")
        lines.append(f"  {self.suggested_next_step}")
        lines.append("=" * 60)
        return "\n".join(lines)


import re as _re


def _extract_identifiers(text: str) -> list[str]:
    ids = []
    for pattern, label in [
        (r"\btrace[_\s]?id[:\s]+([a-zA-Z0-9_-]+)", "trace_id"),
        (r"\bexport[_\s]?id[:\s]+([a-zA-Z0-9_-]+)", "export_id"),
        (r"\baccount[_\s]?id[:\s]+([a-zA-Z0-9_-]+)", "account_id"),
        (r"\bticket[_\s]?(?:#|number|id)?[:\s]+([a-zA-Z0-9_-]+)", "ticket"),
    ]:
        for m in _re.finditer(pattern, text, _re.IGNORECASE):
            ids.append(f"{label}: {m.group(1)}")
    return ids


def _suggested_next_step(priority: str, reasons: list[str]) -> str:
    reasons_text = " ".join(reasons).lower()
    if "sensitive category" in reasons_text or "billing amount" in reasons_text:
        return "Route to Tier 2 specialist (billing/legal/security) per escalation policy."
    if "explicitly requested" in reasons_text:
        return "Connect to a live human agent as soon as possible; customer asked directly."
    if "unresolved after" in reasons_text or "frustration score" in reasons_text:
        return "Prioritize for a Tier 1 agent callback; customer has been through multiple unsuccessful attempts."
    if "no sufficiently relevant" in reasons_text or "low" in reasons_text:
        return "Route to Tier 1/Tier 3 as appropriate; knowledge base did not have a confident answer."
    return "Route to the next available human support agent."


def build_handoff_summary(
    persona_result: PersonaResult,
    user_message: str,
    decision: EscalationDecision,
    retrieval_results: list[RetrievalResult],
    conversation_history: list[str] | None = None,
) -> HandoffSummary:
    kb_articles = sorted({r.chunk.source for r in retrieval_results}) if retrieval_results else []
    identifiers = _extract_identifiers(user_message)
    if conversation_history:
        for turn in conversation_history:
            identifiers.extend(_extract_identifiers(turn))
    identifiers = sorted(set(identifiers))

    excerpt = list(conversation_history or [])
    excerpt.append(f"Customer: {user_message}")

    issue_summary = user_message.strip()
    if len(issue_summary) > 300:
        issue_summary = issue_summary[:297] + "..."

    return HandoffSummary(
        timestamp=datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
        persona_label=persona_result.label,
        persona_confidence=persona_result.confidence,
        issue_summary=issue_summary,
        conversation_excerpt=excerpt,
        escalation_reasons=decision.reasons,
        priority=decision.priority,
        kb_articles_shown=kb_articles,
        identifiers_mentioned=identifiers,
        suggested_next_step=_suggested_next_step(decision.priority, decision.reasons),
    )

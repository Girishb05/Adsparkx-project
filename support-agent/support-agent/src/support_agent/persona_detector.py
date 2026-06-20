"""
Persona detection.

Two layers:
1. Fast, transparent heuristic scoring based on documented characteristics
   (keyword/pattern signals from the assignment spec) -- always runs,
   deterministic, free, and explainable.
2. Optional LLM-based classification (via the Anthropic API) used to
   refine/confirm the heuristic when signals are weak or ambiguous, and
   to incorporate full conversational context rather than just the
   latest message.

The detected persona, along with a confidence score and the signals
that drove the decision, is returned so it can be surfaced to the user
as required ("detected persona must be displayed in the application
output").
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

PERSONA_TECHNICAL = "technical_expert"
PERSONA_FRUSTRATED = "frustrated_user"
PERSONA_EXECUTIVE = "business_executive"
PERSONA_GENERAL = "general_user"

PERSONA_LABELS = {
    PERSONA_TECHNICAL: "Technical Expert",
    PERSONA_FRUSTRATED: "Frustrated User",
    PERSONA_EXECUTIVE: "Business Executive",
    PERSONA_GENERAL: "General User",
}


@dataclass
class PersonaSignal:
    persona: str
    matched_terms: list[str] = field(default_factory=list)
    weight: float = 0.0


@dataclass
class PersonaResult:
    persona: str
    confidence: float
    signals: dict[str, PersonaSignal]
    method: str  # "heuristic" or "llm"

    @property
    def label(self) -> str:
        return PERSONA_LABELS.get(self.persona, self.persona)


# --- Heuristic vocabularies, derived directly from the assignment's
# documented persona characteristics. ---------------------------------

_TECHNICAL_TERMS = [
    "api", "endpoint", "token", "oauth", "jwt", "sdk", "webhook", "payload",
    "stack trace", "trace_id", "log", "logs", "error code", "status code",
    "http", "json", "config", "configuration", "schema", "latency",
    "rate limit", "ssl", "tls", "certificate", "header", "authentication",
    "auth", "debug", "exception", "null pointer", "timeout", "regex",
    "database", "query", "async", "sync", "cli", "repo", "deploy",
    "request id", "curl", "response body", "503", "401", "403", "429",
    "500", "404", "dns", "cname", "ip address", "load balancer",
]

_FRUSTRATED_PATTERNS = [
    r"\btried everything\b", r"\bnothing works\b", r"\bstill (not|isn'?t) working\b",
    r"\bdoesn'?t work\b", r"\bthis is (ridiculous|unacceptable|insane|crazy)\b",
    r"\bvery frustrat", r"\bso frustrat", r"\bfed up\b", r"\bsick of\b",
    r"\bcompletely broken\b", r"\bworst (support|experience|service)\b",
    r"\bwasted (my )?time\b", r"\bhours? (on|trying)\b", r"\bagain and again\b",
    r"\bplease just\b", r"\bjust fix\b", r"\bcan'?t believe\b",
    r"\bhow many times\b", r"\bi'?ve already (tried|told|explained)\b",
    r"!{2,}", r"\bASAP\b", r"\bimmediately\b.*\b(fix|resolve)\b",
    r"\bunbelievable\b", r"\bridiculous\b", r"\bterrible\b", r"\bawful\b",
    r"\bangry\b", r"\bupset\b", r"\bdisappointed\b", r"\bfurious\b",
]

_EXECUTIVE_PATTERNS = [
    r"\bbusiness impact\b", r"\boperations?\b", r"\brevenue\b", r"\bROI\b",
    r"\bcustomers? are (affected|impacted)\b", r"\bwhen will (this|it) be resolved\b",
    r"\bSLA\b", r"\btimeline\b", r"\bbottom line\b", r"\bcost\b",
    r"\bstakeholders?\b", r"\bexecutive\b", r"\bleadership\b", r"\bboard\b",
    r"\bcontract\b", r"\benterprise\b", r"\bcompliance\b", r"\brisk\b",
    r"\bresolution time\b", r"\bimpact (on|to) (our|my) business\b",
    r"\bhow (soon|quickly)\b", r"\bquarter\b", r"\bbudget\b", r"\bvendor\b",
    r"\bdeal\b", r"\baccount manager\b", r"\bcustomer success\b",
]


def _score_technical(text: str) -> PersonaSignal:
    lower = text.lower()
    matches = [t for t in _TECHNICAL_TERMS if t in lower]
    # Requests for logs/details/explanation are also a strong signal.
    explain_request = bool(re.search(r"\b(explain|details?|root cause|why (is|does))\b", lower))
    weight = len(matches) * 0.18 + (0.25 if explain_request and matches else 0)
    return PersonaSignal(PERSONA_TECHNICAL, matches, min(weight, 1.0))


def _score_frustrated(text: str) -> PersonaSignal:
    lower = text.lower()
    matches = [p for p in _FRUSTRATED_PATTERNS if re.search(p, lower)]
    caps_ratio = sum(1 for c in text if c.isupper()) / max(len(text), 1)
    weight = len(matches) * 0.3 + (0.15 if caps_ratio > 0.3 and len(text) > 10 else 0)
    return PersonaSignal(PERSONA_FRUSTRATED, matches, min(weight, 1.0))


def _score_executive(text: str) -> PersonaSignal:
    lower = text.lower()
    matches = [p for p in _EXECUTIVE_PATTERNS if re.search(p, lower)]
    is_short_and_direct = len(text.split()) < 40 and "?" in text
    weight = len(matches) * 0.28 + (0.1 if is_short_and_direct and matches else 0)
    return PersonaSignal(PERSONA_EXECUTIVE, matches, min(weight, 1.0))


def detect_persona_heuristic(message: str, conversation_history: list[str] | None = None) -> PersonaResult:
    """Rule-based persona detection. Considers the latest message plus,
    with reduced weight, prior turns in the conversation for stability."""
    combined = message
    if conversation_history:
        combined = " ".join(conversation_history[-3:]) + " " + message

    signals = {
        PERSONA_TECHNICAL: _score_technical(message),
        PERSONA_FRUSTRATED: _score_frustrated(message),
        PERSONA_EXECUTIVE: _score_executive(message),
    }

    # Light influence from history to avoid persona "flip-flopping" turn to
    # turn on short, signal-free follow-ups like "ok" or "thanks". History
    # may only ADD a small nudge -- it must never let a persona with no
    # signal in the CURRENT message outrank a persona the current message
    # actually signals for. So we only apply the nudge when the current
    # message's own signal for that persona is weak (<0.15), and we cap
    # the nudge well below a typical single-message match.
    if conversation_history:
        hist_text = " ".join(conversation_history[-3:])
        for persona, scorer in (
            (PERSONA_TECHNICAL, _score_technical),
            (PERSONA_FRUSTRATED, _score_frustrated),
            (PERSONA_EXECUTIVE, _score_executive),
        ):
            if signals[persona].weight < 0.15:
                hist_signal = scorer(hist_text)
                nudge = min(hist_signal.weight * 0.25, 0.12)
                signals[persona].weight += nudge

    best_persona = max(signals, key=lambda p: signals[p].weight)
    best_weight = signals[best_persona].weight

    if best_weight < 0.15:
        return PersonaResult(PERSONA_GENERAL, confidence=1 - best_weight,
                              signals=signals, method="heuristic")

    # Confidence reflects how dominant the winning persona is vs runner-up.
    sorted_weights = sorted((s.weight for s in signals.values()), reverse=True)
    margin = sorted_weights[0] - (sorted_weights[1] if len(sorted_weights) > 1 else 0)
    confidence = min(0.5 + margin, 0.97)

    return PersonaResult(best_persona, confidence=round(confidence, 2),
                          signals=signals, method="heuristic")


_LLM_SYSTEM_PROMPT = """You classify a customer support message into exactly one persona:
- technical_expert: uses technical terminology, requests logs/APIs/configs, wants detailed explanations
- frustrated_user: emotional language, repeated complaints, urgent tone
- business_executive: outcome-focused, asks about business impact, prefers concise answers
- general_user: none of the above clearly apply

Respond with ONLY valid JSON, no other text:
{"persona": "<one of the four above>", "confidence": <0.0-1.0>, "reasoning": "<one short sentence>"}"""


def detect_persona_llm(message: str, conversation_history: list[str] | None,
                        client, model: str) -> PersonaResult | None:
    """Use the Anthropic API to classify persona with full conversational
    context. Returns None on any failure so callers can fall back to the
    heuristic result gracefully."""
    import json as _json

    history_block = ""
    if conversation_history:
        history_block = "Prior messages from this customer:\n" + "\n".join(
            f"- {m}" for m in conversation_history[-4:]
        ) + "\n\n"

    user_prompt = f"{history_block}Latest message:\n\"{message}\""

    try:
        resp = client.messages.create(
            model=model,
            max_tokens=200,
            temperature=0,
            system=_LLM_SYSTEM_PROMPT,
            messages=[{"role": "user", "content": user_prompt}],
        )
        text = "".join(b.text for b in resp.content if hasattr(b, "text")).strip()
        text = text.strip("`")
        if text.lower().startswith("json"):
            text = text[4:].strip()
        data = _json.loads(text)
        persona = data.get("persona", PERSONA_GENERAL)
        if persona not in PERSONA_LABELS:
            persona = PERSONA_GENERAL
        confidence = float(data.get("confidence", 0.6))
        return PersonaResult(
            persona=persona,
            confidence=confidence,
            signals={},
            method="llm",
        )
    except Exception:
        return None


def detect_persona(message: str, conversation_history: list[str] | None = None,
                    client=None, model: str = "claude-sonnet-4-6",
                    use_llm: bool = True) -> PersonaResult:
    """Main entry point: heuristic first, then LLM refinement if available
    and the heuristic is uncertain (low confidence) or persona is general."""
    heuristic_result = detect_persona_heuristic(message, conversation_history)

    needs_llm_check = use_llm and client is not None and (
        heuristic_result.confidence < 0.65 or heuristic_result.persona == PERSONA_GENERAL
    )
    if needs_llm_check:
        llm_result = detect_persona_llm(message, conversation_history, client, model)
        if llm_result is not None:
            return llm_result

    return heuristic_result

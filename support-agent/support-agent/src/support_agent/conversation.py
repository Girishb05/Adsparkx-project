"""
Orchestrates a single conversation: persona detection -> retrieval ->
escalation check -> response generation (or escalation handoff),
maintaining the lightweight state needed for multi-turn escalation
triggers (unresolved turn count, frustration trend).
"""
from __future__ import annotations

import os
from dataclasses import dataclass, field

from .config import AppConfig
from .persona_detector import detect_persona, PersonaResult, PERSONA_FRUSTRATED
from .vector_store import VectorStore, RetrievalResult
from .escalation import evaluate_escalation, EscalationDecision
from .response_generator import generate_response, GeneratedResponse
from .handoff import build_handoff_summary, HandoffSummary


@dataclass
class TurnResult:
    user_message: str
    persona_result: PersonaResult
    retrieval_results: list[RetrievalResult]
    escalation_decision: EscalationDecision
    response_text: str
    grounded: bool
    citations: list[str]
    handoff_summary: HandoffSummary | None = None


@dataclass
class ConversationState:
    history_raw: list[str] = field(default_factory=list)            # plain user messages
    history_messages: list[dict] = field(default_factory=list)      # role/content for the LLM
    unresolved_turn_count: int = 0
    cumulative_frustration_score: float = 0.0
    escalated: bool = False


class SupportAgent:
    def __init__(self, config: AppConfig | None = None, store: VectorStore | None = None,
                 anthropic_client=None):
        self.config = config or AppConfig.load()
        self.store = store
        self.client = anthropic_client
        self.state = ConversationState()

    @classmethod
    def from_index(cls, config: AppConfig | None = None) -> "SupportAgent":
        from .ingestion import build_index
        cfg = config or AppConfig.load()
        store = build_index(cfg)
        client = None
        try:
            import anthropic
            if os.environ.get("ANTHROPIC_API_KEY"):
                client = anthropic.Anthropic()
        except ImportError:
            pass
        return cls(config=cfg, store=store, anthropic_client=client)

    def reset(self) -> None:
        self.state = ConversationState()

    def _update_frustration(self, persona_result: PersonaResult, resolved_signal: bool) -> None:
        """Naive frustration tracker: persona=frustrated nudges score up,
        an explicit resolution signal nudges it back down."""
        if persona_result.persona == PERSONA_FRUSTRATED:
            self.state.cumulative_frustration_score = min(
                1.0, self.state.cumulative_frustration_score + 0.35 * persona_result.confidence
            )
        else:
            self.state.cumulative_frustration_score = max(
                0.0, self.state.cumulative_frustration_score - 0.1
            )
        if resolved_signal:
            self.state.unresolved_turn_count = 0
            self.state.cumulative_frustration_score = 0.0
        else:
            self.state.unresolved_turn_count += 1

    @staticmethod
    def _looks_resolved(message: str) -> bool:
        lower = message.lower()
        return any(p in lower for p in [
            "thanks, that worked", "that fixed it", "that solved it", "all good now",
            "that worked", "perfect, thanks", "got it, thanks", "resolved",
        ])

    def handle_message(self, user_message: str) -> TurnResult:
        cfg = self.config

        # 1. Persona detection (uses conversation history for stability)
        persona_result = detect_persona(
            user_message,
            conversation_history=self.state.history_raw,
            client=self.client,
            model=cfg.generation.model,
            use_llm=self.client is not None,
        )

        # 2. Retrieval
        retrieval_results: list[RetrievalResult] = []
        if self.store is not None:
            retrieval_results = self.store.search(user_message, top_k=cfg.retrieval.top_k)

        # 3. Resolution / frustration bookkeeping (based on PRE-turn state,
        #    decision below uses counts from before this message resolves)
        resolved_now = self._looks_resolved(user_message)
        pre_unresolved = self.state.unresolved_turn_count
        pre_frustration = self.state.cumulative_frustration_score

        # 4. Escalation decision
        decision = evaluate_escalation(
            message=user_message,
            retrieval_results=retrieval_results,
            config=cfg.escalation,
            unresolved_turn_count=pre_unresolved,
            cumulative_frustration_score=pre_frustration,
            persona=persona_result.persona,
        )

        handoff_summary = None
        if decision.should_escalate:
            handoff_summary = build_handoff_summary(
                persona_result=persona_result,
                user_message=user_message,
                decision=decision,
                retrieval_results=retrieval_results,
                conversation_history=self.state.history_raw,
            )
            response_text = self._render_escalation_message(persona_result, decision)
            grounded = False
            citations = []
            self.state.escalated = True
        else:
            if self.client is not None:
                gen: GeneratedResponse = generate_response(
                    client=self.client,
                    persona=persona_result.persona,
                    user_message=user_message,
                    retrieval_results=retrieval_results,
                    config=cfg.generation,
                    min_score=cfg.retrieval.min_relevance_score,
                    conversation_history=self.state.history_messages,
                )
                response_text = gen.text
                grounded = gen.grounded
                citations = gen.citations
            else:
                # No API client available (e.g. no API key) -- deterministic
                # fallback so the CLI still runs end-to-end for grading/demo.
                response_text, grounded, citations = self._fallback_response(
                    persona_result, retrieval_results, cfg.retrieval.min_relevance_score,
                )

        # 5. Update state for next turn
        self._update_frustration(persona_result, resolved_now)
        self.state.history_raw.append(user_message)
        self.state.history_messages.append({"role": "user", "content": user_message})
        self.state.history_messages.append({"role": "assistant", "content": response_text})

        return TurnResult(
            user_message=user_message,
            persona_result=persona_result,
            retrieval_results=retrieval_results,
            escalation_decision=decision,
            response_text=response_text,
            grounded=grounded,
            citations=citations,
            handoff_summary=handoff_summary,
        )

    @staticmethod
    def _render_escalation_message(persona_result: PersonaResult, decision: EscalationDecision) -> str:
        if persona_result.persona == PERSONA_FRUSTRATED:
            return (
                "I'm really sorry this hasn't been resolved yet. I'm connecting you "
                "with a human support specialist right now who can take direct action "
                "on this -- they'll have the full context of what we've discussed so "
                "you won't need to repeat yourself."
            )
        if persona_result.persona == "business_executive":
            return (
                "This requires direct attention from a specialist on our team to "
                "resolve properly. I'm escalating now with a full summary so they can "
                "engage immediately rather than starting from scratch."
            )
        if persona_result.persona == "technical_expert":
            return (
                "This is outside what I can confidently resolve from documentation "
                "alone -- escalating to a human engineer/support specialist with the "
                "full technical context (including any identifiers you've shared) "
                "so they can dig into it directly."
            )
        return (
            "I want to make sure this gets handled properly, so I'm connecting you "
            "with a human support agent who can take it from here with full context "
            "of our conversation."
        )

    @staticmethod
    def _fallback_response(persona_result: PersonaResult, retrieval_results: list[RetrievalResult],
                            min_score: float) -> tuple[str, bool, list[str]]:
        """Deterministic, template-based response used only when no
        Anthropic API key/client is configured, so the system remains
        runnable end-to-end without external dependencies for demo/CI."""
        usable = [r for r in retrieval_results if r.score >= min_score]
        if not usable:
            return (
                "I couldn't find documentation that confidently answers this. "
                "I'd recommend escalating this to a human agent.",
                False, [],
            )
        top = usable[0]
        citations = [r.chunk.citation() for r in usable]
        snippet = top.chunk.text[:500]
        if persona_result.persona == PERSONA_FRUSTRATED:
            prefix = "I know this has been frustrating -- here's what I found that should help:\n\n"
        elif persona_result.persona == "business_executive":
            prefix = "Short version: "
        elif persona_result.persona == "technical_expert":
            prefix = "Here's the relevant detail from our documentation:\n\n"
        else:
            prefix = "Here's what I found:\n\n"
        return prefix + snippet, True, citations

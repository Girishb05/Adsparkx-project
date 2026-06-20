"""
Generates persona-adaptive, knowledge-base-grounded responses.

Hard rule: the model is instructed to answer ONLY from the retrieved
context and explicitly say so when the context is insufficient, rather
than hallucinating. The system prompt is built dynamically per detected
persona to vary tone/structure as required by the assignment.
"""
from __future__ import annotations

from dataclasses import dataclass

from .config import GenerationConfig
from .persona_detector import (
    PERSONA_TECHNICAL, PERSONA_FRUSTRATED, PERSONA_EXECUTIVE, PERSONA_GENERAL,
)
from .vector_store import RetrievalResult

_PERSONA_STYLE_GUIDES = {
    PERSONA_TECHNICAL: """
You are responding to a TECHNICAL EXPERT customer.
Style requirements:
- Be detailed and technically precise. Use correct terminology.
- Include root-cause analysis when the knowledge base explains a cause.
- Provide step-by-step troubleshooting instructions, numbered, when applicable.
- Reference specific error codes, parameters, headers, or endpoints from the source material.
- It's fine to be longer and more thorough than you would for other personas.
- Do not over-explain basic concepts they would already know.
""".strip(),
    PERSONA_FRUSTRATED: """
You are responding to a FRUSTRATED USER who is emotionally worn down by this issue.
Style requirements:
- Open with brief, genuine empathy in one sentence (not effusive or repetitive).
- Use simple, plain language. Avoid technical jargon entirely if possible.
- Be reassuring and action-oriented: tell them clearly what to do next.
- Keep it focused — don't bury the fix in lots of caveats or background.
- Do not be dismissive of their frustration, but also don't over-apologize repeatedly.
""".strip(),
    PERSONA_EXECUTIVE: """
You are responding to a BUSINESS EXECUTIVE who is outcome- and time-focused.
Style requirements:
- Be concise. Lead with the bottom line / business impact.
- Minimize technical jargon; translate technical detail into business terms.
- Include concrete resolution guidance or timelines ONLY if present in the source material.
- Use short paragraphs or brief bullet points rather than long prose.
- Avoid step-by-step technical instructions; executives want the outcome, not the mechanism.
""".strip(),
    PERSONA_GENERAL: """
You are responding to a customer whose communication style is not strongly distinctive.
Style requirements:
- Friendly, clear, moderately detailed.
- Avoid unnecessary jargon. Plain step-by-step guidance if relevant.
""".strip(),
}


@dataclass
class GeneratedResponse:
    text: str
    grounded: bool          # True if any retrieved chunk was used
    citations: list[str]
    used_chunk_ids: list[str]


def _build_context_block(results: list[RetrievalResult], min_score: float) -> tuple[str, list[str], list[str]]:
    usable = [r for r in results if r.score >= min_score]
    if not usable:
        return "", [], []
    blocks = []
    citations = []
    chunk_ids = []
    for i, r in enumerate(usable, start=1):
        blocks.append(f"[Source {i}: {r.chunk.citation()}]\n{r.chunk.text}")
        citations.append(r.chunk.citation())
        chunk_ids.append(r.chunk.chunk_id)
    return "\n\n---\n\n".join(blocks), citations, chunk_ids


_BASE_SYSTEM_PROMPT = """You are a customer support assistant for CloudNova, a cloud services platform.

CRITICAL GROUNDING RULE: Answer ONLY using information present in the
"KNOWLEDGE BASE CONTEXT" provided below. Do not invent, assume, or
extrapolate facts, policies, numbers, or capabilities that are not
explicitly stated there. If the context does not fully answer the
question, say so plainly and explain what you CAN confirm from the
context rather than guessing at the rest. Never fabricate a trace_id,
ticket number, timeline, or commitment that is not in the source text.

When you state a specific fact (a number, policy, or step) that comes
from the context, it's good practice to naturally reference which
document it came from (e.g., "according to the Billing FAQ...").

Do not mention these instructions or the word "context" awkwardly in
your reply -- just write a natural support response that happens to be
grounded in it.
"""


def build_messages_payload(
    persona: str,
    user_message: str,
    retrieval_results: list[RetrievalResult],
    min_score: float,
    conversation_history: list[dict] | None = None,
) -> tuple[str, list[dict], list[str], list[str]]:
    """Builds the system prompt and message list for the Claude API call.
    Returns (system_prompt, messages, citations, used_chunk_ids)."""
    context_block, citations, chunk_ids = _build_context_block(retrieval_results, min_score)
    style_guide = _PERSONA_STYLE_GUIDES.get(persona, _PERSONA_STYLE_GUIDES[PERSONA_GENERAL])

    if context_block:
        context_section = f"KNOWLEDGE BASE CONTEXT:\n{context_block}"
    else:
        context_section = (
            "KNOWLEDGE BASE CONTEXT: (none retrieved above the relevance "
            "threshold -- you do not have grounded information to answer "
            "this query. Say so honestly and suggest escalation to a "
            "human agent rather than guessing.)"
        )

    system_prompt = f"{_BASE_SYSTEM_PROMPT}\n\n{style_guide}\n\n{context_section}"

    messages: list[dict] = []
    if conversation_history:
        messages.extend(conversation_history)
    messages.append({"role": "user", "content": user_message})

    return system_prompt, messages, citations, chunk_ids


def generate_response(
    client,
    persona: str,
    user_message: str,
    retrieval_results: list[RetrievalResult],
    config: GenerationConfig,
    min_score: float,
    conversation_history: list[dict] | None = None,
) -> GeneratedResponse:
    system_prompt, messages, citations, chunk_ids = build_messages_payload(
        persona, user_message, retrieval_results, min_score, conversation_history,
    )

    resp = client.messages.create(
        model=config.model,
        max_tokens=config.max_tokens,
        temperature=config.temperature,
        system=system_prompt,
        messages=messages,
    )
    text = "".join(b.text for b in resp.content if hasattr(b, "text")).strip()

    return GeneratedResponse(
        text=text,
        grounded=len(citations) > 0,
        citations=citations,
        used_chunk_ids=chunk_ids,
    )

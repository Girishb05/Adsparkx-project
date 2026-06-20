import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from support_agent.config import EscalationConfig
from support_agent.escalation import evaluate_escalation
from support_agent.vector_store import RetrievalResult
from support_agent.chunking import Chunk


def _fake_result(score: float, text: str = "some content") -> RetrievalResult:
    chunk = Chunk(chunk_id="c1", text=text, source="doc.md", section_name="Section", page=None)
    return RetrievalResult(chunk=chunk, score=score)


def test_no_relevant_info_triggers_escalation():
    config = EscalationConfig()
    decision = evaluate_escalation(
        message="random unrelated question",
        retrieval_results=[_fake_result(0.01)],
        config=config,
    )
    assert decision.should_escalate
    assert any("No sufficiently relevant" in r for r in decision.reasons)


def test_high_confidence_no_escalation():
    config = EscalationConfig()
    decision = evaluate_escalation(
        message="how do I reset my password",
        retrieval_results=[_fake_result(0.9)],
        config=config,
    )
    assert not decision.should_escalate


def test_sensitive_keyword_triggers_escalation_regardless_of_confidence():
    config = EscalationConfig()
    decision = evaluate_escalation(
        message="I think my account was hacked, unauthorized access happened",
        retrieval_results=[_fake_result(0.9)],
        config=config,
    )
    assert decision.should_escalate
    assert "unauthorized access" in decision.matched_keywords


def test_word_boundary_prevents_false_positive_substring_match():
    """Regression test: 'sue' must not match inside 'issue'."""
    config = EscalationConfig()
    decision = evaluate_escalation(
        message="this issue is affecting our operations",
        retrieval_results=[_fake_result(0.9)],
        config=config,
    )
    assert not decision.should_escalate


def test_billing_dollar_threshold_triggers_escalation():
    config = EscalationConfig()
    decision = evaluate_escalation(
        message="I was charged $750 and want a refund",
        retrieval_results=[_fake_result(0.9)],
        config=config,
    )
    assert decision.should_escalate
    assert decision.priority == "high"


def test_billing_below_threshold_does_not_trigger_dollar_rule():
    config = EscalationConfig()
    decision = evaluate_escalation(
        message="I was charged $20 extra, can you clarify why?",
        retrieval_results=[_fake_result(0.9)],
        config=config,
    )
    # Should not escalate purely from the small dollar amount.
    assert not any("Billing amount" in r for r in decision.reasons)


def test_explicit_human_request_triggers_escalation():
    config = EscalationConfig()
    decision = evaluate_escalation(
        message="please connect me to a human agent",
        retrieval_results=[_fake_result(0.9)],
        config=config,
    )
    assert decision.should_escalate
    assert decision.priority == "high"


def test_repeated_unresolved_turns_triggers_escalation():
    config = EscalationConfig()
    decision = evaluate_escalation(
        message="still not working",
        retrieval_results=[_fake_result(0.9)],
        config=config,
        unresolved_turn_count=3,
    )
    assert decision.should_escalate


def test_escalation_disabled_globally():
    config = EscalationConfig(enabled=False)
    decision = evaluate_escalation(
        message="please connect me to a human agent, I was hacked",
        retrieval_results=[_fake_result(0.0)],
        config=config,
    )
    assert not decision.should_escalate

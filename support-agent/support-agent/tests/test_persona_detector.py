import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from support_agent.persona_detector import (
    detect_persona_heuristic, PERSONA_TECHNICAL, PERSONA_FRUSTRATED,
    PERSONA_EXECUTIVE, PERSONA_GENERAL,
)


def test_technical_expert_example_from_spec():
    msg = "Can you explain the API authentication failure and provide error details?"
    result = detect_persona_heuristic(msg)
    assert result.persona == PERSONA_TECHNICAL
    assert result.confidence > 0.5


def test_frustrated_user_example_from_spec():
    msg = "I've tried everything and nothing works!"
    result = detect_persona_heuristic(msg)
    assert result.persona == PERSONA_FRUSTRATED
    assert result.confidence > 0.5


def test_business_executive_example_from_spec():
    msg = "How does this issue impact operations and when will it be resolved?"
    result = detect_persona_heuristic(msg)
    assert result.persona == PERSONA_EXECUTIVE
    assert result.confidence > 0.5


def test_generic_message_falls_back_to_general():
    msg = "hi, how do I reset my password"
    result = detect_persona_heuristic(msg)
    assert result.persona == PERSONA_GENERAL


def test_history_does_not_override_clear_current_signal():
    """Regression test: a prior technical-sounding message should not
    cause a clearly frustrated current message to be misclassified."""
    history = ["Can you explain the API authentication failure and provide error details?"]
    msg = "I was charged $800 twice this month and I want a refund, this is unacceptable!"
    result = detect_persona_heuristic(msg, conversation_history=history)
    assert result.persona == PERSONA_FRUSTRATED


def test_history_nudges_signal_free_followup():
    """A short, signal-free follow-up should lean on history rather than
    flipping to General every time."""
    history = ["I've tried everything and nothing works! This is so frustrating."]
    msg = "ok"
    result = detect_persona_heuristic(msg, conversation_history=history)
    # Should at least not crash, and frustrated should get some nudge
    assert PERSONA_FRUSTRATED in result.signals

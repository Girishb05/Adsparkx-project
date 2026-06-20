"""
Minimal Flask web UI for the CloudNova AI Support Agent.

Run with:
    python -m support_agent.web_app

Then open http://localhost:5000

This is a thin presentation layer over the same SupportAgent used by the
CLI -- no business logic lives here.
"""
from __future__ import annotations

import os
import uuid
from dataclasses import asdict

from flask import Flask, request, jsonify, render_template, session

from .config import AppConfig
from .conversation import SupportAgent

app = Flask(__name__)
app.secret_key = os.environ.get("SUPPORT_AGENT_SECRET", "dev-secret-change-me")

_CONFIG = AppConfig.load()
_AGENTS: dict[str, SupportAgent] = {}  # session_id -> agent (in-memory, demo-grade)


def _get_agent() -> SupportAgent:
    sid = session.get("sid")
    if not sid or sid not in _AGENTS:
        sid = str(uuid.uuid4())
        session["sid"] = sid
        _AGENTS[sid] = SupportAgent.from_index(_CONFIG)
    return _AGENTS[sid]


@app.route("/")
def index():
    return render_template("index.html", has_api_key=bool(os.environ.get("ANTHROPIC_API_KEY")))


@app.route("/api/message", methods=["POST"])
def api_message():
    data = request.get_json(force=True) or {}
    message = (data.get("message") or "").strip()
    if not message:
        return jsonify({"error": "empty message"}), 400

    agent = _get_agent()
    result = agent.handle_message(message)

    payload = {
        "persona": {
            "label": result.persona_result.label,
            "persona_key": result.persona_result.persona,
            "confidence": result.persona_result.confidence,
            "method": result.persona_result.method,
        },
        "retrieval": [
            {"score": round(r.score, 3), "citation": r.chunk.citation()}
            for r in result.retrieval_results[:5]
        ],
        "escalation": {
            "should_escalate": result.escalation_decision.should_escalate,
            "priority": result.escalation_decision.priority,
            "reasons": result.escalation_decision.reasons,
        },
        "response": result.response_text,
        "grounded": result.grounded,
        "citations": result.citations,
        "handoff_summary": result.handoff_summary.render() if result.handoff_summary else None,
    }
    return jsonify(payload)


@app.route("/api/reset", methods=["POST"])
def api_reset():
    agent = _get_agent()
    agent.reset()
    return jsonify({"ok": True})


@app.route("/api/config", methods=["GET"])
def api_config():
    return jsonify({
        "retrieval": asdict(_CONFIG.retrieval),
        "escalation": asdict(_CONFIG.escalation),
        "generation": asdict(_CONFIG.generation),
    })


def main():
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=True)


if __name__ == "__main__":
    main()

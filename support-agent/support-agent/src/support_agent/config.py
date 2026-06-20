"""
Central configuration for the support agent.

All thresholds and behavior switches live here (or can be overridden via
config.json) so escalation criteria and persona behavior are configurable
without touching code, as required by the assignment spec.
"""
from __future__ import annotations

import json
import os
from dataclasses import dataclass, field, asdict
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_DATA_DIR = PROJECT_ROOT / "data"
DEFAULT_INDEX_DIR = PROJECT_ROOT / "index"
DEFAULT_CONFIG_PATH = PROJECT_ROOT / "config.json"


@dataclass
class RetrievalConfig:
    top_k: int = 4
    # Cosine similarity score (0-1) below which a retrieved chunk is
    # considered too weak to use as grounding evidence.
    min_relevance_score: float = 0.12
    chunk_size_chars: int = 900
    chunk_overlap_chars: int = 150


@dataclass
class EscalationConfig:
    """All escalation triggers are toggleable and tunable here."""
    enabled: bool = True

    # Trigger 1: retrieval failed / low confidence
    escalate_on_no_relevant_info: bool = True
    no_match_score: float = 0.08            # below => "no relevant info at all"
    escalate_on_low_confidence: bool = True
    low_confidence_threshold: float = 0.15  # below => "low confidence" escalation

    # Trigger 2: repeated dissatisfaction
    escalate_on_repeated_dissatisfaction: bool = True
    max_unresolved_turns: int = 2  # unresolved turns before forced escalation
    frustration_escalation_score: float = 0.7  # 0-1 cumulative frustration score

    # Trigger 3: sensitive topics (always escalate regardless of confidence)
    escalate_on_sensitive_topics: bool = True
    sensitive_keywords: list[str] = field(default_factory=lambda: [
        # Billing / financial
        "refund", "chargeback", "dispute", "fraud", "unauthorized charge",
        "double charged", "billing error", "invoice dispute",
        # Legal / compliance
        "lawsuit", "sue you", "suing", "legal action", "subpoena", "gdpr", "ccpa",
        "data deletion request", "right to be forgotten", "attorney", "lawyer",
        # Account / security sensitive
        "account compromised", "hacked", "unauthorized access",
        "suspicious login", "account takeover", "locked out permanently",
        "change account owner", "transfer ownership",
        # Contract / enterprise
        "cancel contract", "terminate contract", "enterprise agreement",
        "custom sla", "contract terms", "negotiate pricing",
    ])

    # Trigger 4: explicit human request
    escalate_on_explicit_request: bool = True
    human_request_phrases: list[str] = field(default_factory=lambda: [
        "speak to a human", "talk to a person", "talk to a human",
        "real person", "human agent", "human representative",
        "speak to someone", "talk to someone", "escalate this",
        "supervisor", "manager please",
    ])

    # Trigger 5: explicit dollar amount above threshold mentioned in a
    # billing context escalates regardless of other factors.
    billing_dispute_dollar_threshold: float = 500.0


@dataclass
class PersonaConfig:
    personas: list[str] = field(default_factory=lambda: [
        "technical_expert", "frustrated_user", "business_executive",
    ])
    default_persona: str = "general_user"


@dataclass
class GenerationConfig:
    model: str = "claude-sonnet-4-6"
    max_tokens: int = 900
    temperature: float = 0.3


@dataclass
class AppConfig:
    data_dir: Path = DEFAULT_DATA_DIR
    index_dir: Path = DEFAULT_INDEX_DIR
    retrieval: RetrievalConfig = field(default_factory=RetrievalConfig)
    escalation: EscalationConfig = field(default_factory=EscalationConfig)
    persona: PersonaConfig = field(default_factory=PersonaConfig)
    generation: GenerationConfig = field(default_factory=GenerationConfig)

    @staticmethod
    def load(path: Path | str | None = None) -> "AppConfig":
        """Load config from JSON file if present, else return defaults.
        Unknown/missing fields fall back to dataclass defaults so the file
        can be partial.
        """
        cfg = AppConfig()
        p = Path(path) if path else DEFAULT_CONFIG_PATH
        if p.exists():
            try:
                raw: dict[str, Any] = json.loads(p.read_text())
            except json.JSONDecodeError:
                return cfg
            if "data_dir" in raw:
                cfg.data_dir = Path(raw["data_dir"])
            if "index_dir" in raw:
                cfg.index_dir = Path(raw["index_dir"])
            if "retrieval" in raw:
                cfg.retrieval = RetrievalConfig(**{**asdict(cfg.retrieval), **raw["retrieval"]})
            if "escalation" in raw:
                cfg.escalation = EscalationConfig(**{**asdict(cfg.escalation), **raw["escalation"]})
            if "persona" in raw:
                cfg.persona = PersonaConfig(**{**asdict(cfg.persona), **raw["persona"]})
            if "generation" in raw:
                cfg.generation = GenerationConfig(**{**asdict(cfg.generation), **raw["generation"]})
        return cfg

    def save(self, path: Path | str | None = None) -> None:
        p = Path(path) if path else DEFAULT_CONFIG_PATH
        data = {
            "data_dir": str(self.data_dir),
            "index_dir": str(self.index_dir),
            "retrieval": asdict(self.retrieval),
            "escalation": asdict(self.escalation),
            "persona": asdict(self.persona),
            "generation": asdict(self.generation),
        }
        p.write_text(json.dumps(data, indent=2))

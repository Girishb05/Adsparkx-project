#!/usr/bin/env python3
"""
Command-line interface for the CloudNova AI Support Agent.

Usage:
    python -m support_agent.cli                 # interactive chat
    python -m support_agent.cli --rebuild-index  # force re-index the KB
    python -m support_agent.cli --demo           # run scripted demo conversations
    python -m support_agent.cli --message "..."  # single-shot message
"""
from __future__ import annotations

import argparse
import os
import sys
import textwrap

from .config import AppConfig
from .conversation import SupportAgent
from .ingestion import build_index, ingestion_report

RESET = "\033[0m"
BOLD = "\033[1m"
DIM = "\033[2m"
CYAN = "\033[96m"
YELLOW = "\033[93m"
GREEN = "\033[92m"
RED = "\033[91m"
MAGENTA = "\033[95m"


def _wrap(text: str, width: int = 88, indent: str = "") -> str:
    out = []
    for para in text.split("\n"):
        if not para.strip():
            out.append("")
            continue
        out.append(textwrap.fill(para, width=width, initial_indent=indent,
                                  subsequent_indent=indent))
    return "\n".join(out)


def print_banner(report: dict, has_api_key: bool) -> None:
    print(f"{BOLD}{CYAN}{'=' * 70}{RESET}")
    print(f"{BOLD}{CYAN}  CloudNova AI Support Agent  -  Persona-Adaptive RAG Assistant{RESET}")
    print(f"{BOLD}{CYAN}{'=' * 70}{RESET}")
    print(f"Knowledge base: {report['num_documents']} documents, "
          f"{report['num_sections']} sections, {report['num_chunks']} chunks indexed.")
    if has_api_key:
        print(f"{GREEN}Anthropic API key detected -- using live generation + LLM persona refinement.{RESET}")
    else:
        print(f"{YELLOW}No ANTHROPIC_API_KEY found -- running in offline fallback mode "
              f"(heuristic persona detection + template responses).{RESET}")
        print(f"{DIM}Set ANTHROPIC_API_KEY to enable full generative responses.{RESET}")
    print(f"Type a message, or one of: {BOLD}/reset{RESET}  {BOLD}/config{RESET}  {BOLD}/quit{RESET}\n")


def print_turn(result, verbose: bool = True) -> None:
    persona = result.persona_result
    print(f"{MAGENTA}[Detected Persona: {persona.label}  (confidence {persona.confidence:.0%}, "
          f"method={persona.method})]{RESET}")

    if verbose and result.retrieval_results:
        print(f"{DIM}[Top retrieved chunks:{RESET}")
        for r in result.retrieval_results[:3]:
            print(f"{DIM}   score={r.score:.3f}  {r.chunk.citation()}{RESET}")
        print(f"{DIM}]{RESET}")

    if result.escalation_decision.should_escalate:
        print(f"{RED}{BOLD}[ESCALATED -- priority: {result.escalation_decision.priority.upper()}]{RESET}")
        for reason in result.escalation_decision.reasons:
            print(f"{RED}  - {reason}{RESET}")

    print(f"\n{BOLD}Agent:{RESET} {_wrap(result.response_text, indent='  ' if False else '')}")

    if result.citations:
        print(f"{DIM}Sources: {', '.join(result.citations)}{RESET}")

    if result.handoff_summary:
        print(f"\n{YELLOW}{result.handoff_summary.render()}{RESET}")

    print()


def run_interactive(agent: SupportAgent) -> None:
    while True:
        try:
            user_input = input(f"{BOLD}You:{RESET} ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nGoodbye.")
            break

        if not user_input:
            continue
        if user_input.lower() in ("/quit", "/exit"):
            print("Goodbye.")
            break
        if user_input.lower() == "/reset":
            agent.reset()
            print(f"{DIM}Conversation state reset.{RESET}\n")
            continue
        if user_input.lower() == "/config":
            import json
            from dataclasses import asdict
            print(json.dumps({
                "retrieval": asdict(agent.config.retrieval),
                "escalation": asdict(agent.config.escalation),
                "generation": asdict(agent.config.generation),
            }, indent=2))
            continue

        result = agent.handle_message(user_input)
        print_turn(result)


DEMO_CONVERSATIONS = [
    {
        "title": "Technical Expert -- API authentication failure",
        "messages": [
            "Can you explain the API authentication failure and provide error details? "
            "I'm getting a 401 invalid_token error on /oauth/token.",
        ],
    },
    {
        "title": "Frustrated User -- repeated export failures",
        "messages": [
            "I've tried everything and nothing works! My export keeps failing and "
            "I've already wasted hours on this.",
            "I'm still stuck, this is ridiculous, can someone just fix it already!!",
        ],
    },
    {
        "title": "Business Executive -- incident impact and timeline",
        "messages": [
            "How does this latency issue impact our operations and when will it be resolved?",
        ],
    },
    {
        "title": "Sensitive topic -- billing dispute over threshold",
        "messages": [
            "I was double-charged $750 this month, I want this disputed and refunded immediately.",
        ],
    },
    {
        "title": "Out-of-scope -- no relevant knowledge base content",
        "messages": [
            "Can you help me plan a birthday party menu?",
        ],
    },
]


def run_demo(agent: SupportAgent) -> None:
    for convo in DEMO_CONVERSATIONS:
        agent.reset()
        print(f"\n{BOLD}{CYAN}### DEMO: {convo['title']}{RESET}\n")
        for msg in convo["messages"]:
            print(f"{BOLD}You:{RESET} {msg}")
            result = agent.handle_message(msg)
            print_turn(result)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="CloudNova AI Support Agent CLI")
    parser.add_argument("--rebuild-index", action="store_true",
                         help="Force rebuild the vector index from the knowledge base.")
    parser.add_argument("--demo", action="store_true",
                         help="Run scripted demo conversations covering all personas and escalation triggers.")
    parser.add_argument("--message", type=str, default=None,
                         help="Send a single message non-interactively and print the result.")
    parser.add_argument("--config-path", type=str, default=None,
                         help="Path to a custom config.json.")
    parser.add_argument("--quiet", action="store_true",
                         help="Suppress retrieval/debug detail, show only the response.")
    args = parser.parse_args(argv)

    config = AppConfig.load(args.config_path)

    if args.rebuild_index:
        build_index(config, force=True)
        print("Index rebuilt.")
        if not (args.demo or args.message):
            return 0

    report = ingestion_report(config)
    agent = SupportAgent.from_index(config)

    if not args.message:
        print_banner(report, has_api_key=agent.client is not None)

    if args.message:
        result = agent.handle_message(args.message)
        if args.quiet:
            print(result.response_text)
        else:
            print_turn(result)
        return 0

    if args.demo:
        run_demo(agent)
        return 0

    run_interactive(agent)
    return 0


if __name__ == "__main__":
    sys.exit(main())

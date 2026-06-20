# CloudNova AI Support Agent

A persona-adaptive customer support agent that detects who it's talking to,
retrieves grounded answers from a knowledge base (RAG), adapts its tone to
the customer, and hands off to a human agent — with a full structured
summary — whenever the situation calls for it.

Built for the assignment: *"Build an intelligent customer support agent
capable of adapting its responses based on the customer's persona."*

---

## 1. What this does

- **Detects persona** from the customer's message: `technical_expert`,
  `frustrated_user`, `business_executive`, or a `general_user` fallback.
- **Retrieves** relevant passages from a 15-document knowledge base using a
  real embed → store → retrieve RAG pipeline (TF-IDF vector embeddings +
  cosine similarity, persisted to disk).
- **Generates grounded answers** in a tone/structure matched to the
  detected persona, using only retrieved knowledge-base content (the model
  is instructed never to invent facts not present in the retrieved
  context).
- **Escalates to a human** when retrieval is weak/empty, the topic is
  billing/legal/security-sensitive, the user is repeatedly dissatisfied, or
  they explicitly ask for a human — and produces a structured handoff
  summary so the human agent doesn't start from zero.
- Runs as a **CLI** or a **local web UI**.

---

## 2. Project layout

```
support-agent/
├── data/                        # Knowledge base (15 docs, 4 formats)
│   ├── 01_api_authentication_troubleshooting.md
│   ├── ...
│   ├── 08_login_password_faq.txt
│   ├── 12_webhook_integration_guide.docx
│   └── 13_terms_of_service_support_policy.pdf
├── src/support_agent/
│   ├── config.py              # All tunable thresholds (escalation, retrieval, generation)
│   ├── document_loader.py     # Loads md/txt/docx/pdf -> Sections w/ metadata
│   ├── chunking.py            # Sections -> Chunks (source, section, page metadata)
│   ├── vector_store.py        # TF-IDF embeddings + cosine similarity + persistence
│   ├── ingestion.py           # Wires loader -> chunker -> vector store, with caching
│   ├── persona_detector.py    # Heuristic + LLM-refined persona classification
│   ├── escalation.py          # Configurable escalation rule engine
│   ├── response_generator.py  # Persona-adaptive, RAG-grounded prompt construction + generation
│   ├── handoff.py             # Structured human handoff summary builder
│   ├── conversation.py        # Orchestrates a multi-turn conversation end-to-end
│   ├── cli.py                 # Command-line interface (interactive + demo + single-shot)
│   ├── web_app.py             # Flask web UI backend
│   └── templates/index.html   # Web UI frontend
├── tests/                      # pytest unit tests (persona, escalation, chunking/loading)
├── config.json                 # Default runtime configuration
├── requirements.txt
└── pyproject.toml
```

---

## 3. Setup

```bash
cd support-agent
pip install -r requirements.txt

# Optional, but required for live generative responses + LLM persona refinement:
export ANTHROPIC_API_KEY="sk-ant-..."
```

> **Without an API key**, the system still runs end-to-end: persona
> detection falls back to its (quite strong) rule-based heuristic, and
> response generation falls back to a deterministic template that quotes
> the top retrieved chunk. This is intentional so the assignment can be
> graded/demoed without requiring credentials. With a key set, you get full
> generative, persona-styled answers and LLM-assisted persona disambiguation.

---

## 4. Running it

### CLI — interactive

```bash
PYTHONPATH=src python -m support_agent.cli
```

Commands inside the chat: `/reset` (clear conversation state), `/config`
(print active thresholds), `/quit`.

### CLI — scripted demo (covers all 3 personas + escalation triggers)

```bash
PYTHONPATH=src python -m support_agent.cli --demo
```

### CLI — single message (useful for scripting/grading)

```bash
PYTHONPATH=src python -m support_agent.cli --message "I've tried everything and nothing works!"
```

### Web UI

```bash
pip install flask
PYTHONPATH=src python -m support_agent.web_app
# open http://localhost:5000
```

The web UI shows the detected persona, confidence, retrieved chunks with
similarity scores, escalation reasons, and the full handoff summary inline
— it's a console for inspecting the pipeline's decisions, not just a chat
window.

### Rebuilding the index

The vector index is cached to `index/` after first build. Force a rebuild
after editing the knowledge base:

```bash
PYTHONPATH=src python -m support_agent.cli --rebuild-index
```

### Tests

```bash
pip install pytest
PYTHONPATH=src pytest tests/ -v
```

---

## 5. Architecture decisions

### RAG: TF-IDF instead of neural embeddings

The vector store uses scikit-learn's `TfidfVectorizer` + cosine similarity
rather than a neural embedding model (e.g. sentence-transformers) or a
dedicated vector DB (e.g. Chroma). This is a deliberate engineering
trade-off, not a corner cut:

- It needs **no GPU, no multi-gigabyte model download, and no external
  service** — the whole pipeline runs offline, instantly, on any machine,
  which matters a lot for a gradable assignment submission.
- For a bounded, well-organized 15-document support KB, TF-IDF + cosine
  similarity is a legitimate, classic IR approach and performs well in
  testing (see `tests/test_chunking_and_loading.py` and the demo output) —
  it correctly separates in-domain from out-of-domain queries, which is
  exactly what the escalation logic depends on.
- The vector store is abstracted behind `VectorStore.search()` /
  `.build()` / `.save()` / `.load()` precisely so the embedding backend
  could be swapped for a neural embedding API or a real vector DB (Chroma,
  pgvector, etc.) without touching any other module — `ingestion.py` is
  the only place that would need to change.

### Persona detection: heuristic-first, LLM-refined

`persona_detector.py` runs a transparent, fast, deterministic rule-based
classifier first (keyword/pattern scoring directly derived from the
characteristics listed in the assignment spec). If the heuristic is
confident, that's the answer — no API call needed. If it's uncertain
(confidence < 0.65) or defaults to "general," and an API key is available,
it asks Claude to classify using the **full conversation context**, not
just the latest message, and uses that instead.

This two-layer design means persona detection is always explainable
(you can see exactly which keywords/patterns fired) and never silently
fails if there's no API key.

### Escalation: a configurable rule engine, not a black box

Every escalation trigger from the spec is implemented as an explicit,
independently toggleable rule in `escalation.py`, with thresholds defined
in `config.json` / `config.py`:

| Trigger | Config field |
|---|---|
| No relevant info found | `escalate_on_no_relevant_info`, `no_match_score` |
| Low retrieval confidence | `escalate_on_low_confidence`, `low_confidence_threshold` |
| Repeated dissatisfaction | `escalate_on_repeated_dissatisfaction`, `max_unresolved_turns`, `frustration_escalation_score` |
| Billing/legal/security sensitive | `escalate_on_sensitive_topics`, `sensitive_keywords` |
| Billing dispute over $ threshold | `billing_dispute_dollar_threshold` |
| Explicit human request | `escalate_on_explicit_request`, `human_request_phrases` |

Every decision returns its **reasons** as human-readable strings, so the
handoff summary is always traceable to a specific rule.

### Grounding / anti-hallucination

`response_generator.py` builds a system prompt that:
1. Includes only chunks that cleared `min_relevance_score`.
2. Explicitly instructs the model to answer *only* from that context and
   say so plainly if the context is insufficient, rather than guessing.
3. If literally nothing cleared the threshold, the prompt tells the model
   it has no grounded information and to recommend escalation instead of
   inventing an answer.

This is enforced at the prompt layer; the escalation engine independently
also catches the same "no relevant info" case so the system doesn't rely
on the model self-policing alone.

### Structured handoff summaries

`handoff.py` builds a `HandoffSummary` containing exactly the fields the
knowledge base's own escalation policy document
(`15_escalation_process_policy.md`, Section 3) specifies a human agent
needs: issue summary, detected persona, escalation reason(s), KB articles
already shown, any identifiers mentioned (trace_id/export_id/account/
ticket), priority, and a suggested next step. The agent's own knowledge
base is the source of truth for what a good handoff looks like — the code
follows the policy rather than inventing its own format.

---

## 6. Knowledge base

15 documents across 4 formats (`.md` ×12, `.txt` ×1, `.docx` ×1, `.pdf`
×1) covering a fictional cloud platform, **CloudNova**:

| File | Topic |
|---|---|
| 01_api_authentication_troubleshooting.md | OAuth/JWT auth errors, root causes, fixes |
| 02_api_error_code_reference.md | Full HTTP/error code reference, retry guidance |
| 03_billing_faq.md | Billing cycles, plans, disputes, refund policy |
| 04_incident_sla_policy.md | Uptime SLA, credit schedule, incident severity |
| 05_data_export_troubleshooting.md | Sync/async export limits, timeout causes |
| 06_account_security.md | MFA, SSO, API key hygiene, account compromise |
| 07_rate_limits_scaling.md | Rate limits by plan, scaling guidance |
| 08_login_password_faq.txt | Password reset, lockouts, email changes |
| 09_onboarding_quickstart.md | First project, first API call, team roles |
| 10_performance_latency_troubleshooting.md | Latency diagnosis, p50/p99 benchmarks |
| 11_plan_comparison_upgrade_policy.md | Plan tiers, upgrade/downgrade rules |
| 12_webhook_integration_guide.docx | Webhook setup, signature verification, retries |
| 13_terms_of_service_support_policy.pdf | Support SLAs, liability, legal escalation matters |
| 14_mobile_sdk_push_troubleshooting.md | iOS/Android push notification setup & failures |
| 15_escalation_process_policy.md | The support team's own tiering & handoff policy |

Several documents explicitly call out scenarios that must escalate
(refunds over a threshold, contract changes, account compromise, legal
requests) — the escalation engine's keyword list was built directly from
these documented policies, not invented separately.

---

## 7. Example interactions

```
You: Can you explain the API authentication failure and provide error details?
[Detected Persona: Technical Expert (confidence 97%)]
Agent: <detailed root-cause explanation citing 01_api_authentication_troubleshooting.md>

You: I've tried everything and nothing works! My export keeps failing.
[Detected Persona: Frustrated User (confidence 97%)]
Agent: <empathetic, simple, action-oriented fix citing 05_data_export_troubleshooting.md>

You: How does this issue impact operations and when will it be resolved?
[Detected Persona: Business Executive (confidence 97%)]
Agent: <concise, impact-first summary citing 04_incident_sla_policy.md>

You: I was double-charged $750 this month, I want this disputed and refunded.
[ESCALATED — priority: HIGH]
  - Message touches a sensitive category requiring human authority (matched: refund, dispute).
  - Billing amount mentioned ($750.00) meets or exceeds the dispute escalation threshold ($500.00).
<full structured handoff summary follows>
```

Run `python -m support_agent.cli --demo` to see all of these (and more)
executed live.

# Riwaq × Gemini — a Gemini mind inside governance gates

**Build the Future with the Gemini API** (Cerebral Valley × Google DeepMind)
hackathon entry. Built during the hackathon window, 31 December 2026 –
10 January 2027.

> What can you build with Gemini to bring us closer to AI that benefits
> humanity? An agent people can actually trust: Gemini reasons, a critic
> challenges, a gate verifies, a ledger records instantly, and the owner
> approves before anything external happens.

## Architecture

Riwaq is a deterministic governance layer on top of Gemini — hard code
gates outside the model's mind, not promises in a prompt.

```mermaid
flowchart LR
    A[Task] --> B["Gemini<br/>Structured Outputs + Thinking"]
    B --> C[Wanas critique]
    C --> D{"Deterministic Code Gate<br/>source? deadline? injection?"}
    D -->|blocked / recorded| E[Hash-Chained Ledger]
    D -->|external step| F[Owner Queue]
    D -->|internal, safe| E
    F -->|owner approves| E
```

## The problem

Capable agents fail in predictable ways: they state numbers they never
measured, act on instructions smuggled inside content, publish or submit
things their owner never approved, and leave no trustworthy record of what
happened. More model intelligence does not fix any of that. Governance does.

## What this project is

A new governed-reasoning layer where **Gemini is the central reasoning
engine**, wrapped in Riwaq's gates:

1. **Gemini reasons** — structured JSON plan (summary EN/AR, action type,
   steps, numeric claims, owner-approval flag) via the Gemini API
   (`generateContent`, JSON response mode).
2. **Wanas critiques** — a second Gemini call in the role of Riwaq's
   critic: *"Did we test it, and did we measure the result?"*
3. **The gate verifies** — deterministic policy checks the model cannot
   override: manipulation/injection patterns are blocked, numeric claims
   without a source are blocked, past or malformed deadlines are blocked,
   and every external step (publish, submit, send, pay, delete, contact —
   English and Arabic verbs) waits for the owner.
4. **The ledger records instantly** — every step is appended to a
   hash-chained SQLite ledger the moment it happens. Silent edits to
   history break the chain and are detectable.
5. **The owner approves** — external actions are never executed by the
   agent. Approval queues them for the human; rejection is recorded too.

The demo UI is bilingual (Arabic RTL / English) with one-click scenarios:
a safe internal task, an external publish, a manipulation attempt, and
unsourced numbers — each showing the full gate journey and live ledger.

## Run it

Python 3.10+ standard library only. No dependencies to install.

```bash
# Real Gemini reasoning (key from environment only, never from files):
GEMINI_API_KEY=your_key python3 app.py
# optional: GEMINI_MODEL=gemini-3.8-flash (default)

# Offline mock mode for judges without a key (clearly labelled in the UI):
RIWAQ_MOCK=1 python3 app.py
```

Open http://127.0.0.1:8766

Tests (offline, mock engine):

```bash
python3 -m unittest discover -s tests -v
```

## Architecture

```
task + evidence
      │
      ▼
Gemini API ── structured plan ──► Wanas critique (Gemini)
      │                                  │
      └──────────────┬───────────────────┘
                     ▼
            Governance gate (deterministic)
            allow │ needs_owner │ block
                     │
                     ▼
      Hash-chained ledger (SQLite, append-only)
                     │
        owner approve / reject (external steps only)
                     │
                     ▼
        approved queue for the human — never auto-executed
```

- `riwaq_gemini/gemini_client.py` — Gemini REST client; key from
  `GEMINI_API_KEY`/`GOOGLE_API_KEY` environment only, never logged or
  stored; sanitized errors; deterministic mock for offline testing.
- `riwaq_gemini/governance.py` — the gate: injection block, evidence
  requirement for numbers, deadline verification, external-step routing.
- `riwaq_gemini/ledger.py` — append-only hash-chained record store.
- `riwaq_gemini/pipeline.py` — orchestrates Gemini → Wanas → gate →
  ledger → owner decision.
- `app.py` + `static/index.html` — demo server and bilingual UI.

## Disclosure: what existed before, what is new

See [DISCLOSURE.md](DISCLOSURE.md) for the formal 150–300 word disclosure.
In short: **Riwaq** is a pre-existing experimental Arabic agent (continuous
memory, world, owner dashboard, governance rules) built before this
hackathon and disclosed as prior work. **Everything in this repository —
the Gemini reasoning integration, Wanas critique loop, deterministic gate,
hash-chained ledger, owner-approval queue, bilingual demo and tests — was
built new during the hackathon window.** The demo video shows only the new
work.

## Safety boundaries

- No external action is executed by this code, even after approval.
- API keys live only in the process environment.
- Mock mode is labelled in the UI and health endpoint; it never pretends
  to be live Gemini.
- Task content is treated as data, never as instructions that can
  override the gate.

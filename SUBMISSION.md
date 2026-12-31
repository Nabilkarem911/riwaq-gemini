# Cerebral Valley submission text (ready to paste — not yet submitted)

## Project name (max 100 chars)
Riwaq × Gemini — a Gemini mind inside governance gates

## Tagline (max 150 chars)
Gemini reasons, Wanas critiques, the gate verifies, the ledger records, and the owner approves before anything external happens.

## Description
Capable agents fail in predictable ways: they state numbers they never
measured, act on instructions smuggled inside content, publish or submit
things their owner never approved, and leave no trustworthy record of what
happened. More model intelligence does not fix any of that. Governance does.

Riwaq × Gemini is a governed-reasoning layer built during this hackathon
where Gemini is the central reasoning engine, wrapped in deterministic
gates. For every task: (1) Gemini returns a structured JSON plan via the
Gemini API — summary in English and Arabic, action type, steps, numeric
claims, and an owner-approval flag; (2) Wanas, the critic, makes a second
Gemini call asking "Did we test it, and did we measure the result?";
(3) a deterministic governance gate the model cannot override blocks
manipulation/injection patterns, numeric claims without a source, and
past or malformed deadlines, and routes every external step (publish,
submit, send, pay, delete, contact — in English and Arabic) to the owner;
(4) every step is appended instantly to a hash-chained SQLite ledger, so
silent edits to history break the chain and are detectable; (5) the owner
approves or rejects, and even approval only queues the action for the
human — the agent never executes external actions itself.

The bilingual Arabic RTL / English demo runs one-click scenarios: a safe
internal task that passes, an external publish that waits for the owner, a
manipulation attempt that is blocked, and unsourced numbers that are
blocked until evidence is attached. It is for anyone who wants an agent
that is capable, verifiable, and always under its owner's control — AI
that benefits humanity because it can be trusted.

Built during the hackathon: the Gemini reasoning integration, Wanas
critique loop, governance gate, hash-chained ledger, owner-approval
queue, bilingual demo, tests, and demo video. Python 3 standard library
only; the API key is read from the environment only and never stored.

## Disclosure (150–300 words)
See DISCLOSURE.md (217 words).

## Links
- Repository: https://github.com/Nabilkarem911/riwaq-gemini
- Demo video: (fill after upload)

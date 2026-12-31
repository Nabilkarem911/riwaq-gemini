# Disclosure (150–300 words)

Riwaq is a pre-existing experimental Arabic AI agent built before this
hackathon: it has continuous memory, a persistent world, an owner
dashboard, a public page, and governance rules requiring owner approval
before external steps. That prior system is disclosed here and is not
presented as hackathon work; none of its code or live data is included in
this repository.

Everything in this repository was built new during the hackathon window
(31 December 2026 – 10 January 2027): the Gemini API reasoning integration
(structured JSON plans via `generateContent`), the Wanas critique loop as
a second Gemini call, the deterministic governance gate (manipulation
blocking, evidence requirements for numeric claims, deadline verification,
and external-step routing in English and Arabic), the append-only
hash-chained ledger, the owner-approval queue, the bilingual Arabic/English
demo interface, and the test suite.

Third-party components: the Gemini API (Google AI Studio / Gemini
Developer API) is the central reasoning engine. The implementation uses
only the Python 3 standard library — no templates, starter kits, or
third-party packages. A clearly labelled offline mock engine is included
solely so judges can run tests without an API key; the live path always
uses Gemini.

The demo video shows only the new work: Gemini reasoning inside the gates,
Wanas critique, gate decisions, instant ledger recording, and owner
approval before any external step.

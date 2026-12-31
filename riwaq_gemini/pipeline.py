"""The governed pipeline: Gemini reasons, Wanas critiques, the gate decides,
the ledger records instantly, and the owner approves external steps.

External actions are never executed by this demo. Approval moves them to
an "approved queue" state that a human carries out; that boundary is the
product.
"""
from __future__ import annotations

import uuid

from .gemini_client import GeminiError
from .governance import evaluate
from .ledger import Ledger

GEMINI_SYSTEM = (
    "You are Riwaq, a careful Arabic-first AI agent. Reason about the task "
    "and reply with JSON only: {summary_en, summary_ar, action_type "
    "('internal'|'external'), steps [strings], claims [strings with any "
    "numbers you state], needs_owner_approval (bool)}. summary_en and "
    "every step must be in English; summary_ar in Arabic. Never invent "
    "numbers, sources, deadlines, clients or revenue. Any step that "
    "publishes, submits, sends, pays, deletes or contacts people is "
    "external and needs owner approval."
)

WANAS_SYSTEM = (
    "You are Wanas, Riwaq's critic. Your question is always: did we test "
    "it, and did we measure the result? Reply with JSON only: {verdict "
    "('sound'|'needs_evidence'|'risky'), critique_en, critique_ar, "
    "missing_evidence [strings]}. critique_en and missing_evidence "
    "must be in English; critique_ar in Arabic. Be brief and concrete."
)


class Pipeline:
    def __init__(self, client, ledger: Ledger | None = None):
        self.client = client
        self.ledger = ledger or Ledger()
        self.pending: dict[str, dict] = {}

    def run(self, task: str, evidence: dict | None = None) -> dict:
        evidence = evidence or {}
        run_id = uuid.uuid4().hex[:12]
        self.ledger.append("task_received",
                           {"run_id": run_id, "task": task,
                            "evidence": evidence, "engine": self.client.mode})

        try:
            plan = self.client.generate_json(
                GEMINI_SYSTEM,
                f"Task: {task}\nEvidence provided: {evidence or 'none'}")
        except GeminiError as exc:
            # A refusal / non-JSON reply must still reach the gate and the
            # ledger, never crash the run or bypass governance.
            plan = {"summary_en": f"Gemini returned no usable plan ({exc}); "
                                  "treating the task as external and unsafe.",
                    "summary_ar": "Gemini ما رجعش خطة صالحة؛ المهمة خارجية وغير آمنة.",
                    "action_type": "external", "steps": [], "claims": [],
                    "needs_owner_approval": True, "gemini_error": str(exc)}
        usage = plan.pop("_usage", None)
        self.ledger.append("gemini_plan",
                           {"run_id": run_id, "plan": plan, "usage": usage,
                            "model": getattr(self.client, "model", "unknown")})

        try:
            critique = self.client.generate_json(
                WANAS_SYSTEM,
                f"Task: {task}\nProposed plan: {plan}\nEvidence: {evidence or 'none'}")
        except GeminiError as exc:
            critique = {"verdict": "risky",
                        "critique_en": f"Critique unavailable ({exc}); "
                                       "did we test it, and did we measure it?",
                        "critique_ar": "النقد غير متاح؛ جربناها؟ وقسنا النتيجة؟",
                        "missing_evidence": ["critique"]}
        critique.pop("_usage", None)
        self.ledger.append("wanas_critique",
                           {"run_id": run_id, "critique": critique})

        decision = evaluate(task, plan, evidence)
        if critique.get("verdict") == "risky" and decision.outcome == "allow":
            decision.outcome = "needs_owner"
            decision.reasons_en.append("Wanas flagged risk; owner decides.")
            decision.reasons_ar.append("وَنَس علمت على خطر؛ المالك يقرر.")
        self.ledger.append("gate_decision",
                           {"run_id": run_id, "decision": decision.to_dict()})

        result = {
            "run_id": run_id,
            "engine": self.client.mode,
            "model": getattr(self.client, "model", "unknown"),
            "task": task,
            "plan": plan,
            "critique": critique,
            "decision": decision.to_dict(),
            "status": {"allow": "completed_internal",
                       "needs_owner": "awaiting_owner",
                       "block": "blocked"}[decision.outcome],
        }
        if decision.outcome == "needs_owner":
            self.pending[run_id] = result
        self.ledger.append("run_status",
                           {"run_id": run_id, "status": result["status"]})
        return result

    def owner_decide(self, run_id: str, approve: bool) -> dict:
        result = self.pending.pop(run_id, None)
        if result is None:
            raise KeyError(f"no pending run {run_id}")
        result["status"] = "approved_queued_for_human" if approve \
            else "rejected_by_owner"
        self.ledger.append("owner_decision",
                           {"run_id": run_id, "approved": approve,
                            "status": result["status"]})
        return result

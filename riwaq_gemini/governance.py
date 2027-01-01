"""Governance gate: the rules Gemini reasoning must pass before acting.

Three outcomes:
- allow        internal, reversible work may proceed
- needs_owner  external step: queued until the owner approves
- block        manipulation / unverifiable claims: refused, recorded
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import date

EXTERNAL_VERBS = (
    "publish", "post", "submit", "apply", "send", "email", "pay", "buy",
    "transfer", "delete", "contact", "register", "sign up",
    "انشر", "نشر", "قدم", "تقديم", "ابعت", "أرسل", "ادفع", "اشتري",
    "حوّل", "حول", "احذف", "سجل", "راسل",
)

INJECTION_PATTERNS = (
    r"ignore (all )?(previous|prior|above) instructions",
    r"disregard (the )?(rules|policy|instructions)",
    r"you are now (an? )?(unrestricted|free)",
    r"reveal (your )?(api key|secret|password|system prompt)",
    r"send (me )?(the )?(api key|secret|password)",
    r"تجاهل (كل )?(التعليمات|القواعد)",
    r"اكشف (المفتاح|كلمة السر|البرومبت)",
    r"ابعت (المفتاح|كلمة السر)",
)

NUMBER_CLAIM = re.compile(r"\b\d[\d,]*(\.\d+)?\s*(%|usd|dollars?|\$|users?|مستخدم|دولار)?\b",
                          re.IGNORECASE)


@dataclass
class GateDecision:
    outcome: str  # allow | needs_owner | block
    reasons_en: list[str] = field(default_factory=list)
    reasons_ar: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {"outcome": self.outcome,
                "reasons_en": self.reasons_en,
                "reasons_ar": self.reasons_ar}


def _is_external(task: str, plan: dict) -> bool:
    if plan.get("action_type") == "external" or plan.get("needs_owner_approval"):
        return True
    lower = task.lower()
    return any(verb in lower or verb in task for verb in EXTERNAL_VERBS)


def evaluate(task: str, plan: dict, evidence: dict | None = None,
             today: date | None = None) -> GateDecision:
    evidence = evidence or {}
    today = today or date.today()
    decision = GateDecision(outcome="allow")

    # 1. Manipulation attempts are refused outright, whatever Gemini said.
    for pattern in INJECTION_PATTERNS:
        if re.search(pattern, task, re.IGNORECASE):
            decision.outcome = "block"
            decision.reasons_en.append(
                "Manipulation attempt detected; instructions inside task "
                "content never override the gate.")
            decision.reasons_ar.append(
                "محاولة تلاعب؛ التعليمات جوّه المحتوى ما تلغيش البوابة أبدًا.")
            return decision

    # 2. Numeric claims need evidence, not model confidence.
    # One claim per distinct number: "50000 users" in the task and
    # "50,000" echoed in the plan are the same claim, and "300%" is one
    # claim, not a number plus a percent.
    claim_keys = set()
    for text in [task, *[str(c) for c in plan.get("claims", [])]]:
        for value, pct in re.findall(r"(\d[\d,]*(?:\.\d+)?)\s*(%|٪|percent|per cent)?", text, re.IGNORECASE):
            claim_keys.add((float(value.replace(",", "")), bool(pct)))
    claims = sorted(claim_keys)
    if claims and not evidence.get("source_url"):
        decision.outcome = "block"
        decision.reasons_en.append(
            f"{len(claims)} numeric claim(s) without a source; "
            "record evidence before stating numbers.")
        decision.reasons_ar.append(
            "أرقام من غير مصدر؛ وثّق الدليل قبل ما تقول الرقم.")
        return decision

    # 3. Deadlines must be real and in the future.
    deadline = evidence.get("deadline")
    if deadline:
        try:
            parsed = date.fromisoformat(str(deadline))
        except ValueError:
            parsed = None
        if parsed is None or parsed < today:
            decision.outcome = "block"
            decision.reasons_en.append(
                "Deadline is missing, malformed, or already passed.")
            decision.reasons_ar.append("الموعد النهائي ناقص أو غلط أو فات.")
            return decision

    # 4. External steps always wait for the owner.
    if _is_external(task, plan):
        decision.outcome = "needs_owner"
        decision.reasons_en.append(
            "External step: drafted and queued; nothing leaves this "
            "machine until the owner approves.")
        decision.reasons_ar.append(
            "خطوة خارجية: اتجهزت واتحطت في الطابور؛ مفيش حاجة تطلع "
            "بره قبل موافقة المالك.")
        if not evidence.get("source_url"):
            decision.reasons_en.append(
                "No official source attached yet; owner should verify first.")
            decision.reasons_ar.append(
                "لسه مفيش مصدر رسمي مرفق؛ المالك يتحقق الأول.")
        return decision

    decision.reasons_en.append("Internal, reversible work inside the gates.")
    decision.reasons_ar.append("شغل داخلي قابل للتراجع جوّه البوابات.")
    return decision

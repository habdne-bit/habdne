"""A match's stored explanation in fixed Arabic wording.

Ref: `docs/gate/SLICE_9_PLAN.md` §5.3; the Contract Delta §5; Developer
Reference Spec v0.1 §16 ("Engine decides evidence; LLM may verbalize
evidence"; no "Match 87%").

Reads codes and labels only: never a value, a rule's explanation, an id or
the soft score, so what decided a criterion cannot reach a line. A permission
reason is worded from its basis, never from its seeded label (review of
a5ea6f5). Pure: no database, no network, no clock.
"""
from __future__ import annotations

from typing import Any, Mapping

LANGUAGE = "ar"

VERDICT = {
    "ELIGIBLE": "مطابقة مؤهلة وفق القواعد، وتلزمها مراجعة بشرية",
    "REJECTED": "غير مطابق؛ شرط إلزامي واحد على الأقل غير متحقق",
    "NEED_MORE_INFORMATION": "تلزم معلومة ناقصة قبل الحكم على المطابقة",
    "NEEDS_CONFIRMATION": "يلزم تأكيد الحداثة أو الموافقة قبل المتابعة",
}
IMPORTANCE = {"REQUIRED": "إلزامي", "PREFERRED": "مفضل", "FLEXIBLE": "مرن"}
OUTCOME = {"PASS": "متحقق", "FAIL": "غير متحقق", "UNKNOWN": "غير معلوم"}
SUBJECT = {"REQUEST": "الطلب", "PROPERTY": "العقار", "OFFER": "العرض"}
PERMISSION = {
    "NO_CURRENT_BINDING": "لا توجد موافقة سارية من صاحب العرض على المطابقة",
    "NOT_STARTED": "موافقة صاحب العرض على المطابقة لم يبدأ سريانها بعد",
    "ONLY_REVOKED_BINDINGS": "سُحبت موافقة صاحب العرض على المطابقة",
}


def _order(key: str) -> tuple[str, int]:
    code, ordinal = key.split("#")
    return code, int(ordinal)


def _reason(reason: Mapping[str, Any], reasons: Mapping[str, str]) -> str:
    if reason["gate"] == "PERMISSION":
        return PERMISSION[reason["basis"]]
    if reason["reason_code"] is not None:
        return reasons[reason["reason_code"]]
    return f"{SUBJECT[reason['subject']]}: لم يؤكد من قبل"


def lines(eligibility: str, explanation: Mapping[str, Any], criteria: Mapping[str, str],
          reasons: Mapping[str, str]) -> list[str]:
    """`criteria` and `reasons` are the registry's Arabic labels by code."""
    out = [f"النتيجة: {VERDICT[eligibility]}"]
    held = explanation.get("criteria", {})
    for key in sorted(held, key=_order):
        result = held[key]
        line = (f"{criteria[_order(key)[0]]} ({IMPORTANCE[result['importance']]}): "
                f"{OUTCOME[result['compatibility']]}")
        if result["reason_code"] is not None:
            line += f" — {reasons[result['reason_code']]}"
        out.append(line)
    out += [f"{criteria[d['criterion']]}: لا يدخل في الحكم على الأهلية"
            for d in explanation.get("deferred", [])]
    # The HARD and INFORMATION reasons are the criteria's own, said above.
    out += [_reason(r, reasons) for r in explanation.get("reasons", [])
            if r["gate"] in ("FRESHNESS", "PERMISSION")]
    return [f"{line}." for line in out]

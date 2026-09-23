"""Deterministic policy checks. Unknown inputs never become a pass."""
from collections import Counter

RULES = (("cgpa", "min_cgpa", ">="), ("marks_10", "min_10th", ">="),
         ("marks_12", "min_12th", ">="), ("active_backlogs", "max_active_backlogs", "<="))
IMMUTABLE = frozenset({"marks_10", "marks_12", "past_semester_marks", "historical_outcomes"})


def evaluate(student, criteria):
    if criteria is None:
        return {"status": "UNKNOWN", "reasons": [], "missing": ["company criteria"]}
    reasons, missing = [], []
    for field, cutoff, op in RULES:
        actual, required = student.get(field), criteria.get(cutoff)
        if actual is None or required is None:
            missing.append(field)
        elif (actual < required if op == ">=" else actual > required):
            reasons.append({"factor": field, "actual": actual, "required": required,
                            "operator": op, "immutable": field in IMMUTABLE})
    for field, key in (("branch", "branches"), ("batch", "batches")):
        allowed = criteria.get(key) or []
        actual = student.get(field)
        if allowed and actual is None:
            missing.append(field)
        elif allowed and str(actual).strip().upper() not in {str(v).strip().upper() for v in allowed}:
            reasons.append({"factor": field, "actual": actual, "required": allowed,
                            "operator": "in", "immutable": True})
    if criteria.get("additional_criteria"):
        missing.append("additional criteria require manual verification")
    return {"status": "BLOCKED" if reasons else "UNKNOWN" if missing else "ELIGIBLE",
            "reasons": reasons, "missing": missing}


def lockout(results):
    counts = Counter(r["status"] for r in results)
    reasons = Counter(reason["factor"] for r in results for reason in r["reasons"])
    total = len(results)
    return {"total_companies": total, "eligible_companies": counts["ELIGIBLE"],
            "blocked_companies": counts["BLOCKED"], "unknown_companies": counts["UNKNOWN"],
            "lockout_index": round(counts["BLOCKED"] / total * 100, 2) if total else None,
            "is_complete": counts["UNKNOWN"] == 0, "reason_distribution": dict(reasons),
            "denominator": "All configured company-role opportunities; branch and batch restrictions count as blocks."}


def recommendations(student, company_results, criteria_by_id):
    actions = []
    if any(r["factor"] in IMMUTABLE for c in company_results for r in c["reasons"]):
        actions.append({"factor": "company_targeting", "priority": "HIGH",
                        "message": "Target recruiters without board-percentage restrictions, including startup, off-campus and internship-to-PPO pathways."})
    if student.get("active_backlogs", 0):
        changed = {**student, "active_backlogs": 0}
        unlocked = sum(c["status"] == "BLOCKED" and evaluate(changed, criteria_by_id.get(c["id"]))["status"] == "ELIGIBLE" for c in company_results)
        actions.append({"factor": "active_backlogs", "priority": "HIGH", "target_value": 0,
                        "additional_companies": unlocked,
                        "message": f"Clear active backlogs to unlock {unlocked} additional company-role opportunities under current criteria."})
    if any(c["status"] == "UNKNOWN" for c in company_results):
        actions.append({"factor": "data_completeness", "priority": "MEDIUM",
                        "message": "Complete missing profile data or verify additional company criteria before relying on eligibility totals."})
    return actions

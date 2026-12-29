"""Review a vendor intake against a small, fictional company policy."""
import argparse
import json
from pathlib import Path

DEFAULT_CASE = Path(__file__).with_name("sample_vendor.json")
CONTROLS = {
    "security_review_complete": "Obtain a completed security review.",
    "data_processing_agreement_signed": "Obtain a signed data processing agreement.",
    "retention_schedule_documented": "Document the data retention schedule.",
}
MAX_EVIDENCE_SOURCE_LENGTH = 200
MAX_EVIDENCE_EXCERPT_LENGTH = 1000


def _normalize_evidence(control, observed):
    if observed is None or type(observed) is bool:
        return observed, None, None
    if not isinstance(observed, dict):
        raise ValueError(f"{control} must be true, false, or null.")

    expected_fields = {"value", "source", "excerpt"}
    if set(observed) != expected_fields:
        raise ValueError(f"{control} evidence objects must contain value, source, and excerpt only.")

    value = observed["value"]
    if type(value) is not bool:
        raise ValueError(f"{control}.value must be true or false.")

    source = observed["source"]
    if not isinstance(source, str) or not source.strip():
        raise ValueError(f"{control}.source must be a non-empty string.")
    source = source.strip()
    if len(source) > MAX_EVIDENCE_SOURCE_LENGTH:
        raise ValueError(f"{control}.source must be at most {MAX_EVIDENCE_SOURCE_LENGTH} characters.")

    excerpt = observed["excerpt"]
    if not isinstance(excerpt, str) or not excerpt.strip():
        raise ValueError(f"{control}.excerpt must be a non-empty string.")
    excerpt = excerpt.strip()
    if len(excerpt) > MAX_EVIDENCE_EXCERPT_LENGTH:
        raise ValueError(f"{control}.excerpt must be at most {MAX_EVIDENCE_EXCERPT_LENGTH} characters.")

    return value, source, excerpt


def review(case):
    if not isinstance(case, dict):
        raise ValueError("The case must be a JSON object.")
    vendor = case.get("vendor")
    if not isinstance(vendor, str) or not vendor.strip():
        raise ValueError("Provide a non-empty vendor name.")
    processes_data = case.get("processes_personal_data")
    if type(processes_data) is not bool:
        raise ValueError("processes_personal_data must be true or false.")
    evidence = case.get("evidence", {})
    if not isinstance(evidence, dict):
        raise ValueError("evidence must be a JSON object.")

    if any(not isinstance(control, str) for control in evidence):
        raise ValueError("Evidence control names must be strings.")
    unknown = evidence.keys() - CONTROLS.keys()
    if unknown:
        raise ValueError("Unknown evidence controls: " + ", ".join(sorted(unknown)))
    normalized_evidence = {
        control: _normalize_evidence(control, observed)
        for control, observed in evidence.items()
    }

    plan = list(CONTROLS) if processes_data else ["security_review_complete"]
    findings = []
    for control in plan:
        observed, source, excerpt = normalized_evidence.get(control, (None, None, None))
        status = {True: "met", False: "not_met", None: "missing"}[observed]
        findings.append({
            "control": control,
            "evidence": observed,
            "evidence_source": source,
            "evidence_excerpt": excerpt,
            "status": status,
            "follow_up": None if observed is True else CONTROLS[control],
        })

    needs_follow_up = any(item["status"] != "met" for item in findings)
    return {
        "vendor": vendor.strip(),
        "review_status": "follow_up_required" if needs_follow_up else "ready_for_human_review",
        "findings": findings,
    }

def _unique_object(pairs):
    """Reject ambiguous JSON objects instead of silently replacing evidence."""
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate JSON key: {key}")
        result[key] = value
    return result


def _reject_constant(value):
    raise ValueError(f"Invalid JSON number: {value}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("case", nargs="?", type=Path, default=DEFAULT_CASE)
    args = parser.parse_args()
    try:
        case = json.loads(args.case.read_text(encoding="utf-8-sig"),
                          object_pairs_hook=_unique_object, parse_constant=_reject_constant)
        report = review(case)
    except (OSError, ValueError) as error:
        parser.exit(2, f"error: {error}\n")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()


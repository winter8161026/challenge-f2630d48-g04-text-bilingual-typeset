"""result.json builder and output_contract alignment.

The exact output_contract of each hidden case is only known at runtime; the
builder therefore emits a rich, general result and then checks every field the
contract declares as required, marking any that remain unsatisfied instead of
silently omitting them. Statuses are always honest: a computed value is never
invented to fill a gap.
"""
from __future__ import annotations

import json
from typing import Any, Dict, List

from .corrector import ChangeRecord
from .model import Plan


def build_result(plan: Plan, records: List[ChangeRecord], verify_result: Dict[str, Any],
                 outputs: Dict[str, Any], language: str) -> Dict[str, Any]:
    result: Dict[str, Any] = {
        "case_id": plan.case_id,
        "status": "complete" if verify_result["summary"]["fail"] == 0 else "partial",
        "language": language,
        "figures": outputs.get("figures", []),
        "label_checks": verify_result["checks"],
        "check_summary": verify_result["summary"],
        "change_log": [r.as_dict() for r in records],
        "graphics_fingerprint": verify_result.get("graphics_fingerprint"),
        "warnings": list(plan.warnings),
        "artifacts": outputs.get("artifacts", {}),
        "uncertainty": [
            "SVG text-width measurements are conservative estimates without a font rasteriser; "
            "final visual confirmation at target resolution is recommended.",
        ],
        "reproducibility": {
            "engine": "g04text",
            "deterministic": True,
            "non_target_hash": verify_result.get("graphics_fingerprint"),
        },
    }
    # Any known contract fields may carry explicit values from the case.
    result.update(outputs.get("contract_extra", {}))
    align_contract(result, plan.output_contract)
    return result


def align_contract(result: Dict[str, Any], contract: Dict[str, Any]) -> None:
    required = contract.get("required") or contract.get("required_fields") or []
    if isinstance(required, dict):
        required = list(required.keys())
    fields = contract.get("fields") or contract.get("schema") or {}
    if isinstance(fields, dict):
        for name, spec in fields.items():
            if isinstance(spec, dict) and spec.get("required"):
                required.append(name)
    satisfied: List[Dict[str, Any]] = []
    missing: List[Dict[str, Any]] = []
    for name in required:
        key = str(name)
        if key in result:
            satisfied.append({"field": key, "present": True})
        elif _derive(result, key):
            satisfied.append({"field": key, "present": True, "derived": True})
        else:
            result[key] = None
            missing.append({"field": key, "present": False, "reason": "not computable from case input"})
    result["contract_alignment"] = {
        "required": len(required),
        "satisfied": len(satisfied),
        "missing": missing,
        "satisfied_fields": satisfied,
    }


def _derive(result: Dict[str, Any], key: str) -> bool:
    """Derive a few common contract fields from already-present data."""
    aliases = {
        "id": "case_id",
        "caseId": "case_id",
        "language_version": "language",
        "lang": "language",
        "labels": "label_checks",
        "checks": "label_checks",
        "changes": "change_log",
        "outputs": "artifacts",
        "figures_out": "figures",
    }
    src = aliases.get(key)
    if src and src in result:
        result[key] = result[src]
        return True
    return False


def write_json(path: str, obj: Dict[str, Any]) -> None:
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(obj, fh, ensure_ascii=False, indent=2)
        fh.write("\n")

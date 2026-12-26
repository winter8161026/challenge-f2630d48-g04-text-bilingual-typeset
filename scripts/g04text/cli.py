"""Command-line orchestration for g04text.

Entry point used by the agent (see SKILL.md):

    python scripts/g04text.py correct /input/case.json --work /app/work --out /app/output

The pipeline is deterministic and honest:
  1. discover the case plan from case.json (tolerant field names);
  2. for each editable SVG figure: fingerprint graphics, correct text, lay out
     long labels, verify, and write the updated SVG;
  3. write result.json (case_id + contract fields), change_log.jsonl,
     verification.json and a human-readable report.
Raster-only figures sent to this SVG entry are recorded with a clear "fallback"
status. Use the companion ``scripts/figfix.py`` raster workflow (inspect/scan/
apply/audit) to produce and verify an actual image; complex regions may additionally
use the localized image-model path documented in SKILL.md.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from typing import Any, Dict, List

from . import __version__, svgtext, typesetter
from .contract import build_result, write_json
from .corrector import apply_corrections
from .model import Plan, discover_plan, load_case
from .verifier import graphics_fingerprint, verify


def _p(path: str) -> str:
    return os.path.normpath(path)


def correct_case(case_path: str, work_dir: str, out_dir: str) -> Dict[str, Any]:
    case = load_case(case_path)
    base_dir = os.path.dirname(os.path.abspath(case_path))
    os.makedirs(work_dir, exist_ok=True)
    os.makedirs(out_dir, exist_ok=True)

    plan = discover_plan(case, base_dir)
    outputs: Dict[str, Any] = {"figures": [], "artifacts": {}}
    all_records: List[Dict[str, Any]] = []
    all_verifications: List[Dict[str, Any]] = []
    figure_statuses: List[Dict[str, Any]] = []

    for fig in plan.figures:
        fig_path = fig.path if os.path.isabs(fig.path) else os.path.join(base_dir, fig.path)
        if not os.path.exists(fig_path):
            figure_statuses.append({"path": fig.path, "status": "missing",
                                    "detail": "input file not found"})
            outputs["figures"].append({"path": fig.path, "status": "missing"})
            continue

        if fig.fmt == "svg" or fig_path.lower().endswith(".svg"):
            try:
                tree = svgtext.parse_svg(fig_path)
            except Exception as exc:  # noqa: BLE001
                figure_statuses.append({"path": fig.path, "status": "unreadable",
                                        "detail": str(exc)})
                outputs["figures"].append({"path": fig.path, "status": "unreadable"})
                continue
            root = tree.getroot()
            gfx_before = graphics_fingerprint(root)
            records = apply_corrections(root, plan)
            _layout_pass(root, plan, records)
            ver = verify(plan, root, records, gfx_before)
            out_name = _out_name(fig.path)
            out_path = os.path.join(out_dir, out_name)
            tree.write(out_path, encoding="unicode")
            all_records.extend(r.as_dict() for r in records)
            all_verifications.append({"figure": fig.path, "output": out_name, "verification": ver})
            figure_statuses.append({"path": fig.path, "output": out_name,
                                    "status": "complete" if ver["summary"]["fail"] == 0 else "partial",
                                    "summary": ver["summary"]})
            outputs["figures"].append({
                "path": fig.path,
                "output": out_name,
                "format": "svg",
                "status": figure_statuses[-1]["status"],
                "check_summary": ver["summary"],
            })
        else:
            status = "fallback_raster"
            figure_statuses.append({"path": fig.path, "status": status,
                                    "detail": "raster input requires scripts/figfix.py inspect/scan/apply/audit; this SVG entry does not edit pixels"})
            outputs["figures"].append({"path": fig.path, "status": status})

    # Write per-case evidence.
    if all_records:
        write_json(os.path.join(out_dir, "change_log.json"), {"records": all_records})
    write_json(os.path.join(out_dir, "verification.json"), {
        "case_id": plan.case_id,
        "figures": all_verifications,
        "warnings": plan.warnings,
    })

    result = build_result(plan, _records(plan, all_records), _merge_verify(all_verifications),
                          outputs, plan.language)
    result["engine_version"] = __version__
    result["figures"] = outputs["figures"]
    result["artifacts"] = {
        "result_json": "result.json",
        "change_log": "change_log.json" if all_records else None,
        "verification": "verification.json",
    }
    # A zero-failure verification summary only covers figures that the
    # deterministic engine could actually edit.  Raster/missing/unreadable
    # figures produce no checks at all, so they must NOT let the overall
    # status fall through to "complete".  Keep per-figure statuses intact,
    # lower the aggregate status, and make the required follow-up explicit.
    if not figure_statuses:
        result["status"] = "partial"
        result["manual_followup_required"] = True
        warnings_now = list(result.get("warnings") or [])
        msg = "no figure could be discovered/processed from the case input; no corrected figure was produced."
        if msg not in warnings_now:
            warnings_now.append(msg)
        result["warnings"] = warnings_now
    not_complete = [f for f in figure_statuses if f.get("status") != "complete"]
    if not_complete:
        result["status"] = "partial"
        result["manual_followup_required"] = True
        warnings_now = list(result.get("warnings") or [])
        uncertainty_now = list(result.get("uncertainty") or [])
        raster_paths = []
        for fs in not_complete:
            path = fs.get("path", "?")
            st = fs.get("status", "unknown")
            if st == "fallback_raster":
                raster_paths.append(path)
                msg = (
                    "raster figure %s was sent to the SVG-only entry; "
                    "no updated image was produced. Run scripts/figfix.py "
                    "inspect/scan/apply/audit as documented in SKILL.md and "
                    "verify text, language, layout and non-target pixels." % path
                )
                if msg not in warnings_now:
                    warnings_now.append(msg)
            elif st == "missing":
                msg = "figure %s is missing; no output could be produced for it." % path
                if msg not in warnings_now:
                    warnings_now.append(msg)
            elif st == "unreadable":
                msg = "figure %s could not be read as SVG (%s)." % (path, fs.get("detail", "parse error"))
                if msg not in warnings_now:
                    warnings_now.append(msg)
            elif st == "partial":
                msg = "figure %s has failed verification checks." % path
                if msg not in warnings_now:
                    warnings_now.append(msg)
        if raster_paths:
            note = (
                "Raster inputs were sent to the SVG-only entry and no updated image was "
                "produced for them; overall status is partial. Run the figfix raster "
                "workflow in SKILL.md and re-verify text, language, layout and non-target "
                "pixels before claiming completion."
            )
            if note not in uncertainty_now:
                uncertainty_now.append(note)
        result["warnings"] = warnings_now
        result["uncertainty"] = uncertainty_now
    write_json(os.path.join(out_dir, "result.json"), result)
    _write_report(out_dir, plan, figure_statuses, result)
    return result


def _records(plan: Plan, all_records: List[Dict[str, Any]]) -> List:
    from .corrector import ChangeRecord
    # Rebuild minimal ChangeRecord list for build_result's change_log field.
    out = []
    for d in all_records:
        r = ChangeRecord(d["edit_index"], d["locator"], d["element_id"], d["before"],
                         d["after"], d["language"], d["lines"])
        out.append(r)
    return out


def _merge_verify(all_verifications: List[Dict[str, Any]]) -> Dict[str, Any]:
    if not all_verifications:
        return {"checks": [], "summary": {"total": 0, "pass": 0, "fail": 0, "warn": 0, "skipped": 0},
                "graphics_fingerprint": {}}
    checks = []
    totals = {"pass": 0, "fail": 0, "warn": 0, "skipped": 0}
    fingerprints: Dict[str, str] = {}
    for v in all_verifications:
        checks.extend(v["verification"]["checks"])
        s = v["verification"]["summary"]
        for k in totals:
            totals[k] += s.get(k, 0)
        fp = v["verification"].get("graphics_fingerprint")
        if fp:
            fingerprints[v["figure"]] = fp
    totals["total"] = len(checks)
    return {"checks": checks, "summary": totals, "graphics_fingerprint": fingerprints}


def _layout_pass(root, plan: Plan, records) -> None:
    """Conservative fit for labels that exceed the canvas; no destructive moves."""
    min_x, min_y, width, height = typesetter.canvas_bounds(root)
    max_w = width * 0.95
    for rec in records:
        if rec.element_id is None:
            continue
        elems = svgtext.find_by_locator(root, {"type": "id", "value": rec.element_id})
        if not elems:
            continue
        elem = elems[0]
        edit = plan.edits[rec.edit_index] if rec.edit_index < len(plan.edits) else None
        size = _font_size(elem, edit)
        text = svgtext.text_content(elem)
        if svgtext.estimate_text_width(text, size) <= max_w:
            continue
        decision = typesetter.fit_text(elem, text, size, max_w, keep_on_line=(edit.keep_on_line if edit else True))
        if decision["font_size"] != size:
            elem.set("font-size", _fmt(decision["font_size"]))
        if decision.get("wrapped") and len(decision["lines"]) > 1:
            svgtext.add_lines(elem, decision["lines"], decision["font_size"] * 1.2)


def _font_size(elem, edit) -> float:
    import re
    raw = elem.get("font-size") or (edit.font_size if edit else None)
    if raw is None:
        m = re.search(r"font-size\s*:\s*([\d.]+)", elem.get("style", "") or "")
        if m:
            raw = m.group(1)
    try:
        return float(raw)
    except (TypeError, ValueError):
        return 12.0


def _fmt(v) -> str:
    return ("%g" % v) if isinstance(v, float) else str(v)


def _out_name(path: str) -> str:
    base = os.path.basename(path)
    stem, ext = os.path.splitext(base)
    return "%s.corrected%s" % (stem, ext or ".svg")


def _write_report(out_dir: str, plan: Plan, statuses: List[Dict[str, Any]], result: Dict[str, Any]) -> None:
    lines = [
        "# g04text run report",
        "",
        "- case_id: %s" % plan.case_id,
        "- language: %s" % plan.language,
        "- status: %s" % result.get("status"),
        "- edits: %d" % len(plan.edits),
        "",
        "## figures",
    ]
    for s in statuses:
        lines.append("- %(path)s -> %(status)s" % s)
    lines += [
        "",
        "## warnings",
    ]
    for w in plan.warnings:
        lines.append("- %s" % w)
    if not plan.warnings:
        lines.append("- (none)")
    with open(os.path.join(out_dir, "report.md"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="g04text", description="G04 text correction & bilingual typesetting")
    sub = parser.add_subparsers(dest="command", required=True)
    c = sub.add_parser("correct", help="correct one case")
    c.add_argument("case_json", help="path to /input/case.json")
    c.add_argument("--work", default="/app/work", help="working directory")
    c.add_argument("--out", default="/app/output", help="output directory")
    sub.add_parser("version", help="print version")
    return parser


def main(argv=None) -> int:
    parser = build_arg_parser()
    args = parser.parse_args(argv)
    if args.command == "version":
        print(__version__)
        return 0
    if args.command == "correct":
        result = correct_case(args.case_json, args.work, args.out)
        print(json.dumps({"case_id": result["case_id"], "status": result["status"],
                          "check_summary": result["check_summary"]}, ensure_ascii=False))
        return 0
    return 2


if __name__ == "__main__":
    sys.exit(main())

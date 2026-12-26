"""Verification: exact text match, language version, layout, non-target diff.

Each check returns a status of "pass" / "fail" / "warn" / "skipped" plus an
explanation. The verifier never invents scientific wording; it only compares
the rendered figure against the authoritative text already present in the case
input.
"""
from __future__ import annotations

import hashlib
from typing import Any, Dict, List

from . import svgtext
from .corrector import ChangeRecord, normalise
from .model import Plan
from .typesetter import canvas_bounds, detect_overlaps


def sha256(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def graphics_fingerprint(root) -> str:
    """Hash of the figure with all text/tspan elements removed."""
    return sha256(svgtext.clone_without_text(root))


def verify(plan: Plan, root, records: List[ChangeRecord],
           graphics_before: str) -> Dict[str, Any]:
    checks: List[Dict[str, Any]] = []
    text_elems = [e for e in svgtext.iter_elements(root) if svgtext.is_text(e)]

    # 1. Exact text match per edit.
    resolved_edits = [(i, r) for i, r in enumerate(records) if r.after is not None]
    for i, rec in resolved_edits:
        target = rec.after
        matches = svgtext.find_by_locator(root, rec.locator)
        if not matches:
            checks.append(_check("text_exact", "fail",
                "edit %d: no element matched locator %r" % (i, rec.locator)))
            continue
        rendered = normalise(svgtext.text_content(matches[0]))
        expected = normalise(target)
        # Bilingual/long text may be laid out as multiple tspans without an
        # inter-line space; accept the newline-joined form too.
        expected_joined = normalise(target.replace("\n", ""))
        ok = rendered == expected or rendered == expected_joined
        checks.append(_check("text_exact", "pass" if ok else "fail",
            "edit %d: rendered %r vs expected %r" % (i, rendered, expected)))

    # 2. Language version present on every target (bilingual -> both lines).
    for i, edit in enumerate(plan.edits):
        t = edit.text_for(plan.language)
        if t is None:
            checks.append(_check("language_version", "fail",
                "edit %d: no wording for language %r" % (i, plan.language)))
        elif plan.language == "bilingual":
            zh, en = edit.text.get("zh"), edit.text.get("en")
            if zh and en:
                checks.append(_check("language_version", "pass",
                    "edit %d: bilingual lines present (zh + en)" % i))
            else:
                checks.append(_check("language_version", "warn",
                    "edit %d: bilingual requested but only one language provided" % i))

    # 3. Layout: canvas overflow.
    min_x, min_y, width, height = canvas_bounds(root)
    overflow = 0
    for e in text_elems:
        x, y, w, h = svgtext.get_bbox(e)
        if x < min_x - 1 or y < min_y - 1 or x + w > min_x + width + 1 or y + h > min_y + height + 1:
            overflow += 1
    checks.append(_check("layout_overflow", "pass" if overflow == 0 else "fail",
        "%d text elements extend beyond the canvas/viewBox" % overflow))

    # 4. Layout: text-on-text overlap.
    overlaps = detect_overlaps(text_elems)
    checks.append(_check("layout_overlap", "pass" if not overlaps else "fail",
        "%d overlapping text pairs detected" % len(overlaps)))

    # 5. Font floor.
    too_small = 0
    for e in text_elems:
        try:
            size = float(e.get("font-size") or _style_size(e))
            if size < 6.0:
                too_small += 1
        except (TypeError, ValueError):
            pass
    checks.append(_check("font_floor", "pass" if too_small == 0 else "warn",
        "%d text elements below the 6px readability floor" % too_small))

    # 6. Non-target graphics unchanged.
    graphics_after = graphics_fingerprint(root)
    unchanged = graphics_before == graphics_after
    checks.append(_check("non_target_unchanged", "pass" if unchanged else "fail",
        "graphics fingerprint %s" % ("identical" if unchanged else "DIFFERS")))

    summary = {
        "total": len(checks),
        "pass": sum(1 for c in checks if c["status"] == "pass"),
        "fail": sum(1 for c in checks if c["status"] == "fail"),
        "warn": sum(1 for c in checks if c["status"] == "warn"),
        "skipped": sum(1 for c in checks if c["status"] == "skipped"),
    }
    return {"checks": checks, "summary": summary, "graphics_fingerprint": graphics_after}


def _check(name: str, status: str, detail: str) -> Dict[str, Any]:
    return {"name": name, "status": status, "detail": detail}


def _style_size(e) -> str:
    import re
    m = re.search(r"font-size\s*:\s*([\d.]+)", e.get("style", "") or "")
    return m.group(1) if m else ""

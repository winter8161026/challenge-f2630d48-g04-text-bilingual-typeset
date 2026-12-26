"""Deterministic self-test for g04text (pure standard library).

Run from the package root:

    python scripts/selftest.py

Exit code 0 means every assertion passed. These are LOCAL SYNTHETIC checks only;
they do not reflect the platform's hidden cases or its official score.
"""
from __future__ import annotations

import base64
import json
import os
import shutil
import sys
import tempfile
import uuid
import xml.etree.ElementTree as ET

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from g04text.cli import correct_case  # noqa: E402
from g04text import svgtext  # noqa: E402

NS = "http://www.w3.org/2000/svg"


def svg(*body: str, width: int = 300, height: int = 200) -> str:
    return (
        '<?xml version="1.0" encoding="utf-8"?>\n'
        '<svg xmlns="%s" width="%d" height="%d" viewBox="0 0 %d %d">\n'
        '<rect id="frame" x="0" y="0" width="300" height="200" fill="#fff"/>\n'
        '<path id="axis" d="M10 180 L290 180 M10 20 L10 180" stroke="#000"/>\n'
        '%s\n</svg>\n'
    ) % (NS, width, height, width, height, "\n".join(body))


def run(case: dict, files: dict) -> dict:
    tmp = os.path.join(tempfile.gettempdir(), "g04-selftest-" + uuid.uuid4().hex[:12])
    os.makedirs(tmp, exist_ok=True)
    os.makedirs(os.path.join(tmp, "inputs"), exist_ok=True)
    for name, content in files.items():
        with open(os.path.join(tmp, name), "w", encoding="utf-8") as fh:
            fh.write(content)
    case_path = os.path.join(tmp, "case.json")
    with open(case_path, "w", encoding="utf-8") as fh:
        json.dump(case, fh, ensure_ascii=False)
    out = os.path.join(tmp, "out")
    work = os.path.join(tmp, "work")
    try:
        result = correct_case(case_path, work, out)
        result["_out_dir"] = out
        result["_tmp"] = tmp
        return result
    except Exception:
        shutil.rmtree(tmp, ignore_errors=True)
        raise


def read_text(root_path: str, elem_id: str) -> str:
    tree = ET.parse(root_path)
    for e in svgtext.iter_elements(tree.getroot()):
        if svgtext.is_text(e) and e.get("id") == elem_id:
            return svgtext.text_content(e)
    return ""


def test_typo_and_symbol():
    fig = svg(
        '<text id="lbl-disease" x="20" y="30" font-size="12">Cacner</text>',
        '<text id="lbl-dose" x="20" y="50" font-size="12">5 uL</text>',
    )
    case = {
        "case_id": "G04-SYN-001",
        "language": "en",
        "figures": [{"path": "inputs/fig.svg", "format": "svg"}],
        "edits": [
            {"target": "lbl-disease", "text": {"en": "Cancer"}},
            {"target": "lbl-dose", "text": {"en": "5 \u00b5L"}},
        ],
    }
    r = run(case, {"inputs/fig.svg": fig})
    out_svg = os.path.join(r["_out_dir"], "fig.corrected.svg")
    assert read_text(out_svg, "lbl-disease") == "Cancer", read_text(out_svg, "lbl-disease")
    assert read_text(out_svg, "lbl-dose") == "5 \u00b5L"
    # graphics fingerprint must be unchanged
    with open(os.path.join(r["_out_dir"], "verification.json"), encoding="utf-8") as fh:
        ver = json.load(fh)
    checks = {c["name"]: c for c in ver["figures"][0]["verification"]["checks"]}
    assert checks["non_target_unchanged"]["status"] == "pass", checks["non_target_unchanged"]
    assert checks["text_exact"]["status"] == "pass", checks["text_exact"]
    shutil.rmtree(r["_tmp"], ignore_errors=True)


def test_bilingual_two_lines():
    fig = svg('<text id="lbl-temp" x="20" y="40" font-size="14">\u6e29\u5ea6</text>')
    case = {
        "case_id": "G04-SYN-002",
        "language": "bilingual",
        "figures": [{"path": "inputs/fig.svg", "format": "svg"}],
        "edits": [{"target": "lbl-temp", "text": {"zh": "\u6e29\u5ea6", "en": "Temperature"}}],
    }
    r = run(case, {"inputs/fig.svg": fig})
    out_svg = os.path.join(r["_out_dir"], "fig.corrected.svg")
    rendered = read_text(out_svg, "lbl-temp")
    assert "\u6e29\u5ea6" in rendered and "Temperature" in rendered, rendered
    shutil.rmtree(r["_tmp"], ignore_errors=True)


def test_long_label_wraps():
    long_en = "This is an extremely long label that cannot fit on one line"
    fig = svg('<text id="lbl-long" x="10" y="20" font-size="20">short</text>')
    case = {
        "case_id": "G04-SYN-003",
        "language": "en",
        "figures": [{"path": "inputs/fig.svg", "format": "svg"}],
        "edits": [{"target": "lbl-long", "text": {"en": long_en}, "keep_on_line": False}],
    }
    r = run(case, {"inputs/fig.svg": fig})
    out_svg = os.path.join(r["_out_dir"], "fig.corrected.svg")
    rendered = read_text(out_svg, "lbl-long")
    assert "line" in rendered  # still contains the words (wrapped, not truncated)
    shutil.rmtree(r["_tmp"], ignore_errors=True)


def test_missing_wording_honest():
    fig = svg('<text id="lbl-x" x="10" y="20">old</text>')
    case = {
        "case_id": "G04-SYN-004",
        "language": "en",
        "figures": [{"path": "inputs/fig.svg", "format": "svg"}],
        "edits": [{"target": "lbl-x", "text": {"zh": "\u65b0"}}],  # no EN wording
    }
    r = run(case, {"inputs/fig.svg": fig})
    with open(os.path.join(r["_out_dir"], "result.json"), encoding="utf-8") as fh:
        res = json.load(fh)
    assert res["case_id"] == "G04-SYN-004"
    # language_version check must fail (no EN wording provided)
    checks = {c["name"]: c for c in res["label_checks"]}
    assert checks["language_version"]["status"] == "fail", checks["language_version"]
    shutil.rmtree(r["_tmp"], ignore_errors=True)


def test_contract_alignment():
    fig = svg('<text id="lbl-a" x="10" y="20">a</text>')
    case = {
        "case_id": "G04-SYN-005",
        "language": "zh",
        "figures": [{"path": "inputs/fig.svg", "format": "svg"}],
        "edits": [{"target": "lbl-a", "text": {"zh": "\u7532"}}],
        "output_contract": {"required": ["case_id", "status", "custom_metric"]},
    }
    r = run(case, {"inputs/fig.svg": fig})
    with open(os.path.join(r["_out_dir"], "result.json"), encoding="utf-8") as fh:
        res = json.load(fh)
    assert "custom_metric" in res  # marked missing (None) but present
    assert res["contract_alignment"]["satisfied"] == 2
    assert len(res["contract_alignment"]["missing"]) == 1
    shutil.rmtree(r["_tmp"], ignore_errors=True)


def test_raster_fallback_not_complete():
    """Raster-only input must NOT be reported as complete: no image was edited."""
    tmp = os.path.join(tempfile.gettempdir(), "g04-selftest-" + uuid.uuid4().hex[:12])
    os.makedirs(os.path.join(tmp, "inputs"), exist_ok=True)
    # Valid 1x1 PNG; the deterministic SVG engine cannot update its pixels.
    png = base64.b64decode(
        "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAusB9Wl2nD4AAAAASUVORK5CYII="
    )
    with open(os.path.join(tmp, "inputs", "fig.png"), "wb") as fh:
        fh.write(png)
    case = {
        "case_id": "G04-SYN-006",
        "language": "en",
        "figures": [{"path": "inputs/fig.png", "format": "raster"}],
        "edits": [{"target": "lbl", "text": {"en": "Correct"}}],
    }
    with open(os.path.join(tmp, "case.json"), "w", encoding="utf-8") as fh:
        json.dump(case, fh, ensure_ascii=False)
    out = os.path.join(tmp, "out")
    work = os.path.join(tmp, "work")
    try:
        correct_case(os.path.join(tmp, "case.json"), work, out)
        with open(os.path.join(out, "result.json"), encoding="utf-8") as fh:
            res = json.load(fh)
        assert res["status"] == "partial", res["status"]
        assert res["figures"][0]["status"] == "fallback_raster"
        assert res.get("manual_followup_required") is True
        assert any("raster" in str(w).lower() for w in res.get("warnings", [])), res.get("warnings")
        assert any("raster" in str(u).lower() for u in res.get("uncertainty", [])), res.get("uncertainty")
        # No new image is claimed or emitted for the raster-only figure.
        assert not any(name.endswith(".svg") for name in os.listdir(out)), os.listdir(out)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def test_empty_case_not_complete():
    """No discoverable figure must be a partial, not a zero-check complete."""
    tmp = os.path.join(tempfile.gettempdir(), "g04-selftest-" + uuid.uuid4().hex[:12])
    os.makedirs(tmp, exist_ok=True)
    case = {"case_id": "G04-SYN-007", "language": "en", "figures": [], "edits": []}
    with open(os.path.join(tmp, "case.json"), "w", encoding="utf-8") as fh:
        json.dump(case, fh, ensure_ascii=False)
    out = os.path.join(tmp, "out")
    work = os.path.join(tmp, "work")
    try:
        correct_case(os.path.join(tmp, "case.json"), work, out)
        with open(os.path.join(out, "result.json"), encoding="utf-8") as fh:
            res = json.load(fh)
        assert res["status"] == "partial", res["status"]
        assert res.get("manual_followup_required") is True
        assert any("no figure" in str(w).lower() for w in res.get("warnings", [])), res.get("warnings")
        assert not any(name.endswith(".svg") for name in os.listdir(out)), os.listdir(out)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def main() -> int:
    tests = [
        ("typo_and_symbol", test_typo_and_symbol),
        ("bilingual_two_lines", test_bilingual_two_lines),
        ("long_label_wraps", test_long_label_wraps),
        ("missing_wording_honest", test_missing_wording_honest),
        ("contract_alignment", test_contract_alignment),
        ("raster_fallback_not_complete", test_raster_fallback_not_complete),
        ("empty_case_not_complete", test_empty_case_not_complete),
    ]
    passed = failed = 0
    for name, fn in tests:
        try:
            fn()
            print("PASS %s" % name)
            passed += 1
        except Exception as exc:  # noqa: BLE001
            print("FAIL %s: %s" % (name, exc))
            failed += 1
    print("passed=%d failed=%d total=%d" % (passed, failed, passed + failed))
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())

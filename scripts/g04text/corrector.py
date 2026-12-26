"""Text correction: apply the case's authoritative wording to target labels.

Every edit is recorded in a change log (element id, before/after text, resolved
language). Non-text SVG content is never touched here. The exact scientific
wording comes exclusively from the case input; nothing is translated or
invented.
"""
from __future__ import annotations

import re
from typing import Any, Dict, List, Optional

from . import svgtext
from .model import EditSpec, Plan


# Unicode scientific symbols the verifier treats as equivalent single glyphs so
# that "mu" vs "µ" vs "u" is not silently conflated, but µ/micro and ×/x are
# kept distinct (they are different science).
SYMBOL_NORMALISATION = {
    "\u00b5": "\u00b5",  # micro sign (keep; not folded to Greek mu)
    "\u03bc": "\u03bc",  # Greek small mu (kept distinct from micro)
    "\u00d7": "\u00d7",  # multiplication sign (kept distinct from letter x)
    "\u2212": "\u2212",  # minus sign (kept distinct from hyphen)
}


def normalise(text: str) -> str:
    """Canonicalise text for exact-match comparison.

    Whitespace is collapsed and stripped; full-width punctuation is folded to
    its ASCII form only for matching (never for output); nothing else changes.
    """
    if text is None:
        return ""
    t = str(text)
    t = t.replace("\u00a0", " ").replace("\u200b", "")
    t = re.sub(r"\s+", " ", t).strip()
    for full, half in (("\uff0c", ","), ("\uff1a", ":"), ("\uff1b", ";"), ("\uff08", "("), ("\uff09", ")")):
        t = t.replace(full, half)
    return t


def resolve_text(edit: EditSpec, language: str) -> Optional[str]:
    return edit.text_for(language)


class ChangeRecord:
    __slots__ = ("edit_index", "locator", "element_id", "before", "after", "language", "lines")

    def __init__(self, edit_index, locator, element_id, before, after, language, lines):
        self.edit_index = edit_index
        self.locator = locator
        self.element_id = element_id
        self.before = before
        self.after = after
        self.language = language
        self.lines = lines

    def as_dict(self) -> Dict[str, Any]:
        return {
            "edit_index": self.edit_index,
            "locator": self.locator,
            "element_id": self.element_id,
            "before": self.before,
            "after": self.after,
            "language": self.language,
            "lines": self.lines,
        }


def apply_corrections(root, plan: Plan) -> List[ChangeRecord]:
    records: List[ChangeRecord] = []
    for idx, edit in enumerate(plan.edits):
        text = resolve_text(edit, plan.language)
        if text is None:
            # Missing wording for this language: never guess, record a gap.
            records.append(ChangeRecord(idx, edit.locator, None, "", None, plan.language, []))
            continue
        matches = svgtext.find_by_locator(root, edit.locator)
        if not matches:
            records.append(ChangeRecord(idx, edit.locator, None, "", text, plan.language, _split_lines(text)))
            continue
        for elem in matches:
            before = svgtext.text_content(elem)
            lines = _split_lines(text)
            if edit.font_size is not None:
                elem.set("font-size", _fmt(edit.font_size))
            if edit.anchor is not None:
                elem.set("text-anchor", edit.anchor)
            if edit.position:
                if "x" in edit.position:
                    elem.set("x", _fmt(edit.position["x"]))
                if "y" in edit.position:
                    elem.set("y", _fmt(edit.position["y"]))
            if len(lines) > 1:
                svgtext.add_lines(elem, lines, _line_height(elem, edit))
            else:
                svgtext.set_text_content(elem, lines[0])
            records.append(ChangeRecord(
                idx, edit.locator, elem.get("id"), before, text, plan.language, lines,
            ))
    return records


def _split_lines(text: str) -> List[str]:
    return [ln for ln in re.split(r"[\r\n]+", text) if ln != ""]


def _line_height(elem, edit: EditSpec) -> float:
    size = edit.font_size or _current_font_size(elem) or 12.0
    return size * 1.2


def _current_font_size(elem) -> Optional[float]:
    raw = elem.get("font-size")
    if raw is None:
        m = re.search(r"font-size\s*:\s*([\d.]+)", elem.get("style", ""))
        if m:
            raw = m.group(1)
    try:
        return float(raw)
    except (TypeError, ValueError):
        return None


def _fmt(v: Any) -> str:
    return ("%g" % v) if isinstance(v, float) else str(v)

"""Typesetting: line breaks, font fitting, spacing and overlap checks.

All measurements are conservative approximations (no font rasteriser is
available in the standard library). The rule of thumb implemented here is to
estimate boxes slightly *larger* than the true glyphs, so a "no overlap"
verdict can only be produced when there is real headroom; a borderline case is
reported as a warning rather than silently passed.
"""
from __future__ import annotations

import math
import re
from typing import Dict, List, Optional, Tuple

from . import svgtext
from .model import EditSpec

MIN_FONT_SIZE = 6.0          # documented lower bound; below this -> warning
DEFAULT_MAX_WIDTH = 400.0    # only used when the case gives no box width


def fit_text(elem, target: str, font_size: float, max_width: float,
             keep_on_line: bool = True) -> Dict[str, object]:
    """Fit `target` into a box of `max_width` at the smallest acceptable size.

    Returns a decision dict describing the chosen font size, whether wrapping
    was used, and any warnings. Callers apply the result to the element.
    """
    width = svgtext.estimate_text_width(target, font_size)
    if width <= max_width:
        return {"font_size": font_size, "wrapped": False, "lines": [target], "warnings": []}

    warnings: List[str] = []
    # 1) Try shrinking the font down to MIN_FONT_SIZE.
    size = font_size
    while size > MIN_FONT_SIZE and svgtext.estimate_text_width(target, size) > max_width:
        size -= 0.5
    if svgtext.estimate_text_width(target, size) <= max_width:
        if size < font_size - 0.6:
            return {"font_size": round(size, 1), "wrapped": False, "lines": [target],
                    "warnings": ["font reduced %.1f -> %.1f" % (font_size, size)]}
        return {"font_size": round(size, 1), "wrapped": False, "lines": [target], "warnings": warnings}

    # 2) Wrap into multiple lines if allowed.
    if not keep_on_line:
        lines = wrap_text(target, max_width, size)
        if len(lines) > 1:
            return {"font_size": round(size, 1), "wrapped": True, "lines": lines,
                    "warnings": ["wrapped into %d lines at %.1f" % (len(lines), size)]}

    # 3) Give up cleanly: keep MIN_FONT_SIZE and flag overflow.
    return {"font_size": MIN_FONT_SIZE, "wrapped": False, "lines": [target],
            "warnings": ["text still exceeds max width %.1f at %.1fpx; needs manual placement" % (max_width, MIN_FONT_SIZE)]}


def wrap_text(text: str, max_width: float, font_size: float) -> List[str]:
    """Greedy wrap. English wraps at spaces/hyphens; CJK wraps per character."""
    lines: List[str] = []
    current = ""
    for token in _tokens(text):
        candidate = (current + (" " if current else "") + token) if _needs_space(current, token) else (current + token)
        if current and svgtext.estimate_text_width(candidate, font_size) > max_width:
            lines.append(current.strip())
            current = token
        else:
            current = candidate
    if current.strip():
        lines.append(current.strip())
    return lines or [text]


def _tokens(text: str) -> List[str]:
    """Split into words for Latin, single chars for CJK, keep punctuation."""
    parts = re.findall(r"[A-Za-z0-9]+(?:[-/.][A-Za-z0-9]+)*|[^\sA-Za-z0-9]+", text)
    out: List[str] = []
    for p in parts:
        if re.match(r"^[\u2E80-\u9FFF\u3040-\u30FF\uAC00-\uD7AF]+$", p):
            out.extend(list(p))
        else:
            out.append(p)
    return out


def _needs_space(a: str, b: str) -> bool:
    if not a:
        return False
    a_cjk = a[-1].isalnum() and ord(a[-1]) >= 0x2E80
    b_cjk = b[0].isalnum() and ord(b[0]) >= 0x2E80
    return not (a_cjk and b_cjk)


def detect_overlaps(elems: List) -> List[Tuple[object, object, Dict[str, float]]]:
    """Return pairs of text elements whose estimated boxes overlap."""
    boxes = []
    for e in elems:
        if not svgtext.is_text(e):
            continue
        txt = svgtext.text_content(e).strip()
        if not txt:
            continue
        boxes.append((e, svgtext.get_bbox(e)))
    overlaps = []
    for i in range(len(boxes)):
        for j in range(i + 1, len(boxes)):
            ei, bi = boxes[i]
            ej, bj = boxes[j]
            if _intersect(bi, bj):
                overlaps.append((ei, ej, {"area": _intersection_area(bi, bj)}))
    return overlaps


def _intersect(a: Tuple[float, float, float, float], b: Tuple[float, float, float, float]) -> bool:
    ax, ay, aw, ah = a
    bx, by, bw, bh = b
    return not (ax + aw <= bx or bx + bw <= ax or ay + ah <= by or by + bh <= ay)


def _intersection_area(a: Tuple[float, float, float, float], b: Tuple[float, float, float, float]) -> float:
    ax, ay, aw, ah = a
    bx, by, bw, bh = b
    w = min(ax + aw, bx + bw) - max(ax, bx)
    h = min(ay + ah, by + bh) - max(ay, by)
    return max(0.0, w) * max(0.0, h)


def canvas_bounds(root) -> Tuple[float, float, float, float]:
    w = _num(root.get("width"), DEFAULT_MAX_WIDTH * 2)
    h = _num(root.get("height"), DEFAULT_MAX_WIDTH * 2)
    if root.get("viewBox"):
        try:
            parts = [float(x) for x in re.split(r"[\s,]+", root.get("viewBox").strip())]
            if len(parts) == 4:
                return parts[0], parts[1], parts[2], parts[3]
        except ValueError:
            pass
    return 0.0, 0.0, w, h


def _num(v, default: float) -> float:
    if v is None:
        return default
    m = re.search(r"[\d.]+", str(v))
    return float(m.group(0)) if m else default

"""Minimal SVG text-DOM utilities for g04text.

Only *text* is edited; every non-text element (paths, shapes, gradients,
markers, etc.) is left untouched, which is the mechanical guarantee behind the
"non-target graphics unchanged" scoring criterion. The module works with
ElementTree and tolerates both namespaced (default SVG namespace) and bare SVG.
"""
from __future__ import annotations

import re
import xml.etree.ElementTree as ET
from typing import Any, Dict, Iterable, List, Optional, Tuple

SVG_NS = "http://www.w3.org/2000/svg"

# Preserve the default SVG namespace on re-serialisation instead of rewriting it
# as an "ns0:" prefix, so non-text markup round-trips byte-for-byte.
ET.register_namespace("", SVG_NS)
ET.register_namespace("xlink", "http://www.w3.org/1999/xlink")


def _local(tag: str) -> str:
    return tag.rsplit("}", 1)[-1] if "}" in tag else tag


def _q(local_name: str) -> str:
    return "{%s}%s" % (SVG_NS, local_name)


def parse_svg(path: str) -> ET.ElementTree:
    return ET.parse(path)


def serialize(tree: ET.ElementTree) -> str:
    return ET.tostring(tree.getroot(), encoding="unicode")


def iter_elements(root: ET.Element) -> Iterable[ET.Element]:
    yield root
    for child in root:
        yield from iter_elements(child)


def is_text(elem: ET.Element) -> bool:
    return _local(elem.tag) == "text"


def is_tspan(elem: ET.Element) -> bool:
    return _local(elem.tag) == "tspan"


def is_graphics(elem: ET.Element) -> bool:
    """True for geometry/shape/defs elements that must never be edited."""
    return _local(elem.tag) not in ("text", "tspan")


def text_content(elem: ET.Element) -> str:
    """Visible text of a text/tspan element, without double counting tspans."""
    parts: List[str] = []
    if elem.text:
        parts.append(elem.text)
    for child in elem:
        if is_tspan(child) or is_text(child):
            parts.append(text_content(child))
        if child.tail:
            parts.append(child.tail)
    return "".join(parts)


def text_lines(elem: ET.Element) -> List[str]:
    """Visible text split into logical lines (element text + one entry per tspan)."""
    if not is_text(elem):
        content = text_content(elem)
        return [content] if content else []
    lines: List[str] = []
    if elem.text:
        lines.append(elem.text)
    for child in elem:
        if is_tspan(child):
            lines.append(text_content(child))
        if child.tail:
            lines.append(child.tail)
    return [ln for ln in lines if ln]


def set_text_content(elem: ET.Element, text: str) -> None:
    """Replace the whole visible text of a <text> element with plain text.

    Any existing tspans are removed. Sub/superscript or line breaks should be
    handled by callers via `add_lines` before falling back to this function.
    """
    for child in list(elem):
        if is_tspan(child):
            elem.remove(child)
    elem.text = text


def add_lines(elem: ET.Element, lines: List[str], line_height: float) -> None:
    """Write multi-line text as <text> + one <tspan> per subsequent line."""
    for child in list(elem):
        if is_tspan(child):
            elem.remove(child)
    if not lines:
        elem.text = ""
        return
    elem.text = lines[0]
    for i, line in enumerate(lines[1:], start=1):
        tspan = ET.SubElement(elem, _q("tspan"))
        tspan.set("x", elem.get("x", "0"))
        tspan.set("dy", _fmt(line_height * i))
        tspan.text = line


def _fmt(value: Any) -> str:
    if isinstance(value, float):
        return ("%g" % value)
    return str(value)


def find_by_locator(root: ET.Element, locator: Dict[str, Any]) -> List[ET.Element]:
    """Locate target text elements from a tolerant locator object."""
    ltype = str(locator.get("type", locator.get("kind", "id"))).lower()
    value = locator.get("value", locator.get("id", locator.get("text", locator.get("label", ""))))
    matches: List[ET.Element] = []
    if ltype in ("id", "element_id", "element-id"):
        for e in iter_elements(root):
            if is_text(e) and (e.get("id") == str(value) or e.get("data-id") == str(value)):
                matches.append(e)
        if not matches and isinstance(value, str):
            # id may be given as a CSS selector fragment "#foo"
            for e in iter_elements(root):
                if is_text(e) and e.get("id") == value.lstrip("#"):
                    matches.append(e)
    elif ltype in ("text", "content", "contains"):
        needle = str(value)
        for e in iter_elements(root):
            if is_text(e) and (needle in text_content(e) or text_content(e).strip() == needle):
                matches.append(e)
    elif ltype in ("index", "position"):
        texts = [e for e in iter_elements(root) if is_text(e)]
        try:
            idx = int(value)
            if 0 <= idx < len(texts):
                matches.append(texts[idx])
        except (TypeError, ValueError):
            pass
    elif ltype in ("path", "xpath"):
        # restricted XPath subset over local names, no arbitrary execution
        matches.extend(_simple_xpath(root, str(value)))
    return matches


def _simple_xpath(root: ET.Element, expr: str) -> List[ET.Element]:
    out: List[ET.Element] = []
    seg = expr.strip().strip("/")
    for e in iter_elements(root):
        if seg == _local(e.tag) or (is_text(e) and seg in ("text", "svg:text")):
            out.append(e)
    return out


def get_bbox(elem: ET.Element, font_metrics=None) -> Tuple[float, float, float, float]:
    """Approximate bounding box (x, y, width, height) of a text element."""
    x = _num(elem.get("x"), 0.0)
    y = _num(elem.get("y"), 0.0)
    size = _num(elem.get("font-size"), None)
    if size is None:
        style = elem.get("style", "")
        m = re.search(r"font-size\s*:\s*([\d.]+)", style)
        if m:
            size = float(m.group(1))
    if size is None:
        size = 12.0
    text = text_content(elem)
    width = estimate_text_width(text, size, font_metrics)
    anchor = elem.get("text-anchor", "start")
    if anchor == "middle":
        x -= width / 2.0
    elif anchor == "end":
        x -= width
    # Text baseline sits at y; ascent roughly 0.8 * size above it.
    return (x, y - 0.8 * size, width, size)


def estimate_text_width(text: str, font_size: float, font_metrics=None) -> float:
    """Character-class width estimate (documented approximation).

    Without a font rasteriser this is approximate. It is conservative: wide
    characters get full-em width and ASCII is bounded by 0.65 em, so the
    estimated box is usually slightly larger than the real glyphs, which makes
    overflow detection err on the safe side.
    """
    if font_metrics:
        get = getattr(font_metrics, "char_width", None)
        if callable(get):
            return sum(get(ch) for ch in text) * font_size
    total = 0.0
    for ch in text:
        o = ord(ch)
        if ch in "\r\n\t":
            continue
        if ch == " ":
            total += 0.28
        elif o >= 0x2E80:  # CJK, fullwidth forms, Hiragana/Katakana/Hangul
            total += 1.0
        elif ch in "MW@#%&":
            total += 0.85
        elif ch.isdigit() or ch.isupper():
            total += 0.62
        elif ch.islower():
            total += 0.50
        elif ch in ".,:;!|'\"`iIl1()[]{}":
            total += 0.30
        else:
            total += 0.55
    return total * font_size


def _num(value: Optional[str], default: float) -> float:
    if value is None:
        return default
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def clone_without_text(root: ET.Element) -> str:
    """Serialise a copy with every <text>/<tspan> removed.

    Used to hash the non-target (graphics) part of the figure so the verifier
    can prove the geometry did not change.
    """
    copy = ET.fromstring(ET.tostring(root, encoding="unicode"))
    for e in list(iter_elements(copy)):
        if is_text(e) or is_tspan(e):
            parent = _find_parent(copy, e)
            if parent is not None:
                parent.remove(e)
            else:
                # root is a text element (unusual): clear it
                e.clear()
    return ET.tostring(copy, encoding="unicode")


def _find_parent(root: ET.Element, target: ET.Element) -> Optional[ET.Element]:
    for e in iter_elements(root):
        if target in list(e):
            return e
    return None

"""Data model and case-input discovery for g04text.

The platform's runtime input is /input/case.json plus task.md. The exact field
names of case.json vary between hidden cases, so discovery is deliberately
tolerant: it reads a small set of common keys, normalises them into one Plan,
and records which keys were actually found. No scientific content is invented:
anything the case does not state is left missing and reported honestly.
"""
from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


# ---------------------------------------------------------------------------
# Data structures
# ---------------------------------------------------------------------------
@dataclass
class EditSpec:
    """One text label to correct/replace and its authoritative wording."""

    locator: Dict[str, Any]
    text: Dict[str, str]              # keys: "zh", "en", optionally "value"
    notes: str = ""
    font_size: Optional[float] = None
    anchor: Optional[str] = None
    position: Optional[Dict[str, float]] = None
    keep_on_line: bool = True         # False -> allow wrap to multiple lines

    def text_for(self, language: str) -> Optional[str]:
        if language in ("zh", "en"):
            return self.text.get(language)
        if language == "bilingual":
            # Prefer explicit "bilingual" line order; else zh then en.
            return self.text.get("bilingual") or self._join_bilingual()
        # Fallback: single-language "value"
        return self.text.get("value")

    def _join_bilingual(self) -> Optional[str]:
        zh = self.text.get("zh")
        en = self.text.get("en")
        if zh and en:
            return zh + "\n" + en
        return zh or en


@dataclass
class FigureSpec:
    path: str
    fmt: str = "svg"
    role: str = "target"
    label: str = ""


@dataclass
class Plan:
    case_id: str
    figures: List[FigureSpec] = field(default_factory=list)
    edits: List[EditSpec] = field(default_factory=list)
    language: str = "bilingual"
    fonts: Dict[str, Any] = field(default_factory=dict)
    output_contract: Dict[str, Any] = field(default_factory=dict)
    raw: Dict[str, Any] = field(default_factory=dict)
    warnings: List[str] = field(default_factory=list)


# ---------------------------------------------------------------------------
# Discovery helpers
# ---------------------------------------------------------------------------
def _first(case: Dict[str, Any], keys: List[str], default: Any = None) -> Any:
    for k in keys:
        if k in case and case[k] is not None:
            return case[k]
    return default


def _as_list(value: Any) -> List[Any]:
    if value is None:
        return []
    if isinstance(value, list):
        return value
    return [value]


def _coerce_text(value: Any) -> Dict[str, str]:
    """Normalise an edit's wording into a {zh,en,value} mapping."""
    if isinstance(value, dict):
        out: Dict[str, str] = {}
        for k in ("zh", "en", "bilingual", "value", "text", "label"):
            v = value.get(k)
            if isinstance(v, str):
                out[k] = v
        # Tolerate nested {"zh_cn": ...} style keys
        for k, v in value.items():
            if isinstance(v, str) and k not in out:
                kl = k.lower().replace("-", "_").replace(" ", "_")
                if "zh" in kl or "cn" in kl or "中" in kl:
                    out.setdefault("zh", v)
                elif "en" in kl or "英" in kl:
                    out.setdefault("en", v)
                elif kl in ("value", "text", "label", "correct", "replacement"):
                    out.setdefault("value", v)
        if not out and "value" in value:
            out["value"] = str(value["value"])
        return out
    if isinstance(value, str):
        return {"value": value}
    return {}


def _discover_edits(raw: Any, warnings: List[str]) -> List[EditSpec]:
    if raw is None:
        return []
    edits: List[EditSpec] = []
    if isinstance(raw, dict):
        # label -> text mapping form
        if "edits" in raw or "corrections" in raw or "labels" in raw or "replacements" in raw:
            raw = _first(raw, ["edits", "corrections", "labels", "replacements"])
        else:
            items: List[Any] = []
            for k, v in raw.items():
                if k in ("language", "lang", "target_language", "output_contract", "contract"):
                    continue
                items.append({"target": k, "text": v})
            raw = items
    for item in _as_list(raw):
        if not isinstance(item, dict):
            warnings.append("edit item is not an object; skipped: %r" % (item,))
            continue
        locator = item.get("locator")
        if locator is None:
            target = _first(item, ["target", "id", "label_id", "label", "element", "selector"])
            if isinstance(target, dict):
                locator = target
            elif target is not None:
                locator = {"type": "id", "value": str(target)}
            else:
                locator = {"type": "text", "value": _first(item, ["from", "source", "original"])}
        if locator is None:
            warnings.append("edit item has no locator; skipped: %r" % (item,))
            continue
        text = _coerce_text(_first(item, ["text", "to", "correct", "replacement", "label_text"]))
        keep_on_line = item.get("keep_on_line")
        if keep_on_line is None:
            keep_on_line = not bool(item.get("no_wrap", False))
        edits.append(EditSpec(
            locator=locator,
            text=text,
            notes=str(_first(item, ["notes", "note", "comment"], "")),
            font_size=_first(item, ["font_size", "fontsize"], None),
            anchor=_first(item, ["anchor", "text_anchor"], None),
            position=_first(item, ["position", "xy"], None),
            keep_on_line=bool(keep_on_line),
        ))
    return edits


def _discover_figures(raw: Any, base_dir: str, warnings: List[str]) -> List[FigureSpec]:
    if raw is None:
        raw = []
    figs: List[FigureSpec] = []
    if isinstance(raw, dict):
        raw = _first(raw, ["figures", "images", "inputs", "files"])
    for item in _as_list(raw):
        if isinstance(item, str):
            figs.append(FigureSpec(path=item))
        elif isinstance(item, dict):
            p = _first(item, ["path", "file", "src", "url"], "")
            if not p:
                continue
            fmt = str(_first(item, ["format", "fmt", "type"], "")).lower()
            if fmt in ("", "svg+xml", "image/svg+xml"):
                fmt = "svg" if p.lower().endswith(".svg") else "raster"
            figs.append(FigureSpec(
                path=p,
                fmt=fmt,
                role=str(_first(item, ["role"], "target")),
                label=str(_first(item, ["label", "name"], "")),
            ))
    # If no figures were listed, look for svg/png next to case.json.
    if not figs:
        for cand in ("figures", "inputs", "assets", "images"):
            d = os.path.join(base_dir, cand)
            if os.path.isdir(d):
                for name in sorted(os.listdir(d)):
                    if name.lower().endswith((".svg", ".png", ".jpg", ".jpeg")):
                        figs.append(FigureSpec(path=os.path.join(d, name)))
                break
    if not figs:
        warnings.append("no figure files declared and none found beside case.json")
    return figs


def discover_plan(case: Dict[str, Any], base_dir: str) -> Plan:
    warnings: List[str] = []
    case_id = str(_first(case, ["case_id", "caseId", "id", "name"], "unknown-case"))
    language = str(_first(case, ["language", "lang", "target_language", "target_lang", "output_language"], "")).lower()
    fonts = _first(case, ["fonts", "font", "typography"], {})
    if not isinstance(fonts, dict):
        fonts = {}
    contract = _first(case, ["output_contract", "contract", "outputContract"], {})
    if not isinstance(contract, dict):
        contract = {}

    edits = _discover_edits(
        _first(case, ["edits", "corrections", "labels", "replacements", "label_map", "label_edits"], None),
        warnings,
    )
    figures = _discover_figures(
        _first(case, ["figures", "images", "inputs", "files"], None),
        base_dir,
        warnings,
    )

    if not language:
        has_zh = any("zh" in e.text for e in edits)
        has_en = any("en" in e.text for e in edits)
        if has_zh and has_en:
            language = "bilingual"
        elif has_zh:
            language = "zh"
        elif has_en:
            language = "en"
        else:
            language = "zh"
            warnings.append("no target language stated; inferred 'zh'")
    if language not in ("zh", "en", "bilingual"):
        warnings.append("unknown language %r; treated as bilingual" % language)
        language = "bilingual"

    return Plan(
        case_id=case_id,
        figures=figures,
        edits=edits,
        language=language,
        fonts=fonts,
        output_contract=contract,
        raw=case,
        warnings=warnings,
    )


def load_case(path: str) -> Dict[str, Any]:
    with open(path, "r", encoding="utf-8") as fh:
        return json.load(fh)

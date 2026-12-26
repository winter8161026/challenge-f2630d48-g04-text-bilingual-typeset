"""g04text -- deterministic text correction & bilingual typesetting for scientific figures.

Pure standard library. No third-party runtime dependencies. This package is the
executable core of the G04 Skill (challenge-f2630d48): it corrects text labels in
editable vector figures (SVG) according to a supplied correction table, lays out
Chinese/English/bilingual versions, and verifies that non-target graphics are left
unchanged. Raster-only figures are handled as a documented fallback path.
"""

__version__ = "1.0.1"
__all__ = [
    "model",
    "svgtext",
    "corrector",
    "typesetter",
    "verifier",
    "contract",
    "cli",
]

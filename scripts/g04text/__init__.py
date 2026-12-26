"""g04text -- deterministic text correction & bilingual typesetting for scientific figures.

Pure standard library for SVG. The companion ``scripts/figfix.py`` adds deterministic
raster text surgery using Pillow and NumPy. This package is the executable core of
the G04 Skill (challenge-f2630d48): it corrects text labels according to supplied
authoritative wording, lays out Chinese/English/bilingual versions, and verifies
that non-target graphics or pixels are left unchanged.
"""

__version__ = "1.1.0"
__all__ = [
    "model",
    "svgtext",
    "corrector",
    "typesetter",
    "verifier",
    "contract",
    "cli",
]

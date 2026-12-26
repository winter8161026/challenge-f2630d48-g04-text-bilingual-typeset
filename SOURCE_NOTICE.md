# Source notice

v1.1.0 preserves the package's original `g04text` SVG engine and integrates the raster
workflow of the public **scientific-figure-text-surgeon (G04)** implementation.

## Public sources

- Original public project: <https://github.com/1526259171m-gif/g04-scientific-figure-text-surgeon>
- Published copy inspected for this revision:
  <https://github.com/heqinheli123/skill/tree/main/f2630d48-g04-scientific-figure-text-surgeon>
- Local reference commit in the `heqinheli123/skill` sparse checkout: `f1f6178`.

## Integrated files

- `scripts/figfix.py`: copied from the published copy; the raster engine remains versioned internally as `figfix 1.0.0`.
- `scripts/raster_selftest.py`: the public raster test suite, renamed for this package and adjusted to accept the root extensionless `LICENSE` during package-hygiene validation.
- `references/raster_schema_and_limits.md`: renamed from `SCHEMA_AND_LIMITS.md`.
- `references/generative_playbook.md`: copied as the local-generative-edit reference.

`SKILL.md`, `README.md`, `SUBMISSION.md`, `NOTICE.md`, package metadata and validation documentation
were revised to describe the combined SVG + raster workflow. The original SVG scripts and tests remain.

## Evidence boundary

The attached public summary associates the published copy with attempt `173166 = 100`; that is the
reference work's record, **not an official score for this combined package**. This package's own earlier
records are attempts `172232 = 95` and `182258 = 93`. The combined v1.1.0 package has only local synthetic
validation until the platform returns a new score.

Local validation of this combined package: SVG suite 7/7 and raster suite 15/15 passed. These tests use
runtime-generated synthetic figures and do not establish performance on hidden cases.

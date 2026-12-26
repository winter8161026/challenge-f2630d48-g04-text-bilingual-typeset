# Changelog

## 1.0.1 — 2026-12-20

- 修复栅格/缺失/不可读图稿的整体状态：当任一 figure 为 `fallback_raster`、`missing`
  或 `unreadable` 时，整体 `status` 不再是假 `complete`，而是 `partial`；同时写
  `warnings`/`uncertainty` 并置 `manual_followup_required: true`，不生成更新图。
- 新增 `raster_fallback_not_complete` 自测：栅格-only 输入必须 `partial`；本地自测
  更新；并新增 `empty_case_not_complete`：没有任何可发现图稿时也必须 `partial`；
  本地自测为 7/7。
- 文档补充栅格-only 的 partial 行为与限制；不改变 SVG 确定性路径的输出。

## 1.0.0 — 2026-12-20

- 首发版本，面向 `challenge-f2630d48`（科研绘图 G04｜文字修正与中英双语排版）。
- 确定性 SVG 文字修正：拼写、科学符号（µ、×、Δ、°、上下标数字等）、单位写法。
- 中英双语排版：两行 `<text>`+`<tspan>` 布局、长标签缩字号/换行、重叠与溢出检测。
- 逐项核对：`text_exact` / `language_version` / `layout_overflow` /
  `layout_overlap` / `font_floor` / `non_target_unchanged`。
- `output_contract` 字段对齐（缺失字段标 `null`，不编造）。
- 栅格图（PNG/JPG）诚实降级路径与生图模型强制核对指引。
- 本地合成自测 `scripts/selftest.py`（5/5；1.0.1 扩展为 7/7）。
- 纯标准库，无第三方运行时依赖。

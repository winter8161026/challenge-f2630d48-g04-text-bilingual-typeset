# Changelog

## 1.1.0 — 2026-12-26

- 参考公开 `scientific-figure-text-surgeon` 的位图路径，新增 `scripts/figfix.py`：PNG/JPG 不再只能
  走“生图后人工核对”的降级说明，而可通过 `inspect/scan/apply/audit` 生成真实 `figure.png`、
  `labels_check.json` 与合同对齐的 `result.json`。来源与复用范围见 `SOURCE_NOTICE.md`。
- 位图主路径加入：权威文字与 OCR 定位分离、逐标签紧框/编辑台账、中英及双语语言锁、真实字体与
  CJK/希腊字母/上下标回退、平衡折行与字号搜索、局部背景重建、框外像素零改动审计、篡改/溢出/语言
  冲突负向拦截。
- 保留原有 SVG 引擎与 7 项自测；`SKILL.md` 改为按真实输入选择 SVG 或位图路径，不再把 PNG/JPG
  一概描述为无法确定性编辑。复杂纹理/曲线穿字仍走局部生成式路径并诚实记录未验证项。
- 新增 `scripts/raster_selftest.py`、`references/raster_schema_and_limits.md`、
  `references/generative_playbook.md`；包级版本更新为 1.1.0。
- 官方历史仅作基线：attempt 172232 = 95，attempt 182258 = 93（相同作品加 GitHub 链接的重交）。
  本版本尚未获得官方分数，本地自测不代表平台结果。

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

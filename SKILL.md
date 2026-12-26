---
name: g04-text-bilingual-typeset
description: >-
  Correct text labels in scientific figures (typos, missing scientific symbols,
  non-standard units) and produce Chinese / English / bilingual versions from a
  supplied correction table, while keeping every non-target graphic, color and
  relationship unchanged. Use for editable SVG figures (deterministic path) and
  for raster figures (image-model path with mandatory verification). Never
  translate scientific terms, never shorten wording by dropping qualifiers, and
  never change the required language version.
---

# G04 文字修正与中英双语排版

本 Skill 面向科研图片文字标签的**修正**与**中英双语排版**：按照案例给出的
准确文字或中英对照表替换标签，保持文字准确、语言版本正确、排版清楚易读，
同时保证除目标文字标签外的图形、颜色和指示关系完全不变。

## 何时使用

- 案例输入为 `/input/case.json` 和 `task.md`，其中有原图、目标标签及其位置、
  准确的替换文字或中英对照表、字体要求、目标语言版本和 `output_contract`。
- 输入图为**可编辑矢量图（SVG）**时，走确定性脚本路径（首选，见下）。
- 输入图为**栅格图（PNG/JPG）**时，走生图模型路径，并做强制核对（见「栅格降级路径」）。

## 铁律（先读，再动手）

1. **只用给定文字**。不得自行翻译科学术语，不得为了缩短长度删掉科学限定语，
   不得把案例要求英文的标签改成中文（反之亦然）。
2. **只改目标标签**。除案例指定的文字元素外，路径、形状、颜色、渐变、图例线、
   箭头、指示关系一律不动。
3. **语言版本严格**。案例要求 zh / en / bilingual 之一，只输出该版本，不额外多出未要求的版本。
4. **如实汇报**。找不到目标标签、缺少某语言措辞、栅格图无法确定性编辑等，都要
   在 result.json 与报告里如实写明，不捏造成功。
5. **不得写入凭据**。任何交付文件不得含账号、密码、令牌或 API Key。

## 标准工作流（SVG 确定性路径）

### 第一步：读题

读取 `/input/case.json` 与 `task.md`，确认：

- `case_id`；
- 目标语言版本（zh / en / bilingual）；
- 图文件路径与格式（SVG / PNG / JPG）；
- 每条编辑的目标标签定位方式（元素 `id`、原文字内容、或序号）与**准确替换文字/中英对照表**；
- 字体要求（字号、字体族、对齐方式、位置约束）；
- `output_contract` 要求的 `result.json` 字段。

脚本对 `case.json` 的字段名做了容错（`edits`/`corrections`/`labels`、
`language`/`target_language`、`figures`/`images`/`inputs` 等常见写法都能识别），
但**科学措辞必须以案例原文为准**，脚本不会自己补造。

### 第二步：运行确定性脚本

在包根目录（脚本位于 `scripts/`）执行：

```bash
python scripts/g04text.py correct /input/case.json --work /app/work --out /app/output
```

脚本会：

1. 解析 SVG，**先**对「非文字部分」做指纹哈希（用于证明图形未被改动）；
2. 按对照表对每个目标 `<text>` 元素做精确替换（含 Unicode 科学符号 µ、°、×、Δ、
   上下标数字等）；bilingual 时写两行（`<text>` + `<tspan>`）；
3. 对超出画布宽度的长标签做保守排版（先缩字号、必要时换行，字号下限 6px，
   低于下限只告警不硬改）；
4. 逐项核对（见下）并写出更新后的 SVG；
5. 写出 `result.json`、`change_log.json`、`verification.json`、`report.md`。

输出文件名约定为 `<原文件名>.corrected.svg`，写入 `/app/output`。

### 第三步：核对（脚本已自动做，人工复核结果）

核对项与判据：

| 核对项 | 判据 |
|---|---|
| `text_exact` | 渲染文字（规范化空白/全角标点后）与案例给定文字逐字一致 |
| `language_version` | 输出语言版本与案例要求一致；bilingual 时中英两行都在 |
| `layout_overflow` | 文字框不超出画布 / viewBox |
| `layout_overlap` | 文字与文字之间估计框不相交 |
| `font_floor` | 字号不低于 6px 可读下限（低于则告警） |
| `non_target_unchanged` | 去除全部文字后的图形指纹前后一致 |

`result.json` 的 `label_checks` 与 `check_summary` 含逐项结果。**若出现 `fail`
或 `warn`，不要直接交差**：读 `report.md`/`verification.json` 定位，按下面规则修正。

### 第四步：修复 layout 失败（按顺序）

1. **重叠（overlap）**：把后一个标签沿 y 方向下移一个行高（约 `font-size × 1.2`），
   或缩短标签占用宽度（换行）。移动后重跑脚本确认不再重叠且未超出画布。
2. **溢出（overflow）**：若案例给了标签框/宽度约束，用 `typesetter.fit_text`
   在约束内缩字号或换行；若没有约束，把字号降到可读下限仍放不下，则如实标注
   「需人工放置」并在 `uncertainty` 说明，不硬塞。
3. **字号过小**：优先换行而非无限缩字号；两行仍不够时保留原字号并标注限制。

以上修改都只动文字元素及其 `x/y/font-size/text-anchor`，不得动图形元素。

### 第五步：写 result.json

`result.json` 必须含 `case_id`，并满足案例 `output_contract` 声明的全部字段。
脚本已生成一份通用结构（`status`、`language`、`figures`、`label_checks`、
`check_summary`、`change_log`、`graphics_fingerprint`、`warnings`、`uncertainty`、
`reproducibility`、`contract_alignment` 等），并对 `output_contract.required`
逐项对齐：能推导的推导，不能推导的以 `null` 标注并记入 `contract_alignment.missing`，
**绝不编造数值**。

## 栅格降级路径（PNG/JPG）

确定性 SVG 编辑器无法编辑栅格像素。此时：

1. 用生图模型按「目标标签 + 准确文字 + 语言版本 + 字体要求」重绘/覆盖文字区域；
2. **必须**人工或借助 OCR 逐字核对生成结果与给定文字一致（生图模型常写错拼写、符号、单位）；
3. 核对语言版本、排版无重叠无遮挡、非目标区域视觉一致；
4. 脚本对栅格-only 输入的运行会如实给出整体 `status=partial`、
   `figures[].status=fallback_raster`、`manual_followup_required=true`、warnings 与
   uncertainty，且**不会生成更新图，不能当成完成**；必须按上述生图模型路径生成并
   逐字核对后，才能把该图状态更新为完成（否则保持 partial）。

若案例原图本身就是 SVG，**不要**为了省事转成栅格再走生图模型——那会损失文字精度。

## 输出文件清单

- `/app/output/<原图>.corrected.svg`：更新后的矢量图（每张输入图一张）；
- `/app/output/result.json`：`case_id` + `output_contract` 全部字段 + 核对结果；
- `/app/output/change_log.json`：每条编辑的前后文字与定位；
- `/app/output/verification.json`：逐图核对明细；
- `/app/output/report.md`：人读摘要。

## 不处理的情况（能力边界）

- 不自行决定科学术语翻译（只接受给定对照表）；
- 不做曲线、色阶、图例内容等图形本身的改绘；
- 不做 SVG 转 PDF/位图的高保真光栅化导出（若案例要求 PNG 预览且环境有渲染器，另行处理并如实说明）；
- 不修复语义层面的科学错误（如把「错误结论」的文字改「正确」，那是数据问题，不在本题范围）。

## 交付约束（提交包层面）

提交目录只含文本文件（.md/.txt/.json/.yaml/.toml/.csv/.tex/.py/.sh/.js/.html/.css/.svg/LICENSE），
不含 pdf/docx/pptx/png 等二进制；脚本运行产生的图像产物不受此限。

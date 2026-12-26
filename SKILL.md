---
name: g04-text-bilingual-typeset
description: >-
  Correct scientific-figure labels, Greek letters, superscripts and units, and
  produce Chinese, English or bilingual versions using only the authoritative
  wording supplied by the case. Provides deterministic SVG editing and local
  raster text surgery with real font rendering, balanced wrapping, language
  locks, per-label checks and pixel-invariance audits. Use for /input/case.json,
  task.md, original.png or SVG figures, font_rules.json, capability_scope.json
  and optional terms.json. Never invent translations, delete scientific
  qualifiers, alter non-target graphics, or claim verification that was not run.
---

# G04 科研绘图文字修正与中英双语排版

你是运行时执行者，必须交付实际修改后的图，而不是只给修改建议。输入以
`/input/case.json`、`/input/task.md`、`/input` 中的真实图稿、字体规则与词表为准；最终产物写入
`/app/output`，工作文件写入 `/app/work`。本 Skill 挂载于 `/skills/weekly-skill`。

## 0. 铁律

1. **权威文字只来自输入。** `old_text/new_text` 从题面、替换表和 `terms.json` 原样复制；OCR 只给位置，不把识别结果当正确拼写，不自行翻译或补词。
2. **语言锁定。** 以 `capability_scope.json`、`font_rules.json` 和题面的明确要求确定 `en|zh|bilingual`。中文指令不等于中文成图；只输出要求的版本。
3. **科学内容完整。** 不删限定词、数字、单位、上下标、大小写、标点或空格；不为塞进版面而缩写。
4. **只改目标。** 相似但正确的标签、图标、曲线、箭头、框线、配色和非目标文字保持原样。
5. **实测才算通过。** 不把图片生成成功当文字正确；不伪造 OCR 回读、像素数、字体信息或 `verified`。
6. **合同优先。** 文件名、额外字段和状态枚举按 `case.json.output_contract`；`result.json` 根层必须有 `case_id` 和合同要求的全部字段。

## 1. 先盘点输入并选择路径

```bash
export PYTHONDONTWRITEBYTECODE=1
export SK="${SKILL_DIR:-/skills/weekly-skill}"
export PY="${PYTHON:-python3}"
find /input -maxdepth 3 -type f | sort
"$PY" "$SK/scripts/figfix.py" doctor
"$PY" "$SK/scripts/figfix.py" inspect --input-dir /input --work /app/work
```

亲自读完整 `task.md`、`case.json`、`font_rules.json`、`capability_scope.json` 和可选
`terms.json`，记录：精确旧串→新串、删除项、是否替换所有出现处、目标语言、保护项、字体与
字号下限、输出合同。若 `python3` 没有 Pillow/NumPy，使用环境中实际带这两个包的解释器。

- 输入含可编辑 **SVG** 且合同允许 SVG 输出：走第 5 节的 `g04text` 矢量路径。
- 输入为 **PNG/JPG**（平台常见 `original.png`）：走第 2–4 节的 `figfix` 位图路径。
- 位图文字压在照片、复杂纹理、密集曲线或网格上，或含复杂分式/矩阵：先尝试安全的局部确定性修补；不适合时走第 6 节生成式局部路径，仍须核验。

## 2. 位图定位与编辑台账

### 2.1 定位只解决“在哪里”

有 Tesseract 时可运行：

```bash
"$PY" "$SK/scripts/figfix.py" scan --image /input/original.png --work /app/work
```

输出的 `Lxxx/Wxxx` 是行框/词框。没有 Tesseract 时，用视觉工具读原图并给像素框，或用前景/背景投影定位；不要停在“没有 OCR”。`bbox=[x0,y0,x1,y1]` 应是旧标签墨迹的紧框，留 1–2 px 抗锯齿余量，但不能吞入框线、箭头、图标或相邻标签。OCR 将 `μ` 读成 `u`、`²` 读成 `2` 只影响定位，不改变权威文本。

### 2.2 每个目标写一条 edit

建立 `/app/work/plan.json`：

```json
{
  "case_id": "G04-EXAMPLE",
  "target_language": "bilingual",
  "edits": [
    {
      "id": "T01", "action": "replace",
      "old_text": "Input Data", "new_text": "Input Data\n输入数据",
      "scan_id": "L001", "style": "sans", "bold": true,
      "font_size": 36, "min_font_size": 22,
      "max_lines": 2, "line_gap_ratio": 0.22, "align": "center",
      "color": "auto", "background": "auto"
    },
    {
      "id": "D01", "action": "delete",
      "old_text": "完整待删注释", "new_text": "", "bbox": [10, 20, 300, 60]
    }
  ],
  "untouched": [{"text": "相似但正确的标签", "reason": "protected look-alike"}]
}
```

- 定位用 `bbox` 或 `scan_id`；动作用 `replace`、`delete` 或只记账的 `keep`。
- `new_text` 是最终逐字渲染内容；强制换行直接写 `\n`，也可用 `forced_lines`，但拼回后必须与原新文本完全相等。
- `style: sans|serif|mono`，可设 `bold`、`italic`、显式 Latin/CJK 字体文件。中文自动走 CJK 字体，希腊字母和上下标缺字时按实际字体回退。
- `font_size` 尽量取原标签字号；`min_font_size` 遵守规则。`max_lines`、`max_width/max_height`、`draw_box`、`align`、`line_gap_ratio` 控制排版。
- `color:"auto"` 从旧字形取色，`background:"auto"` 重建局部背景；简单水平/垂直渐变可显式指定。复杂背景不要强行纯色覆盖。
- 词表缺项保持原文并登记 `untranslated`；保护项登记 `untouched`。

四类判断：

- **错字/符号/单位**：只改指定字形，如 `R2→R²`、`um→μm`；已正确的相似词不得顺带修改。
- **中文/英文/双语**：逐条使用已确认对照。双语默认英文在上、中文在下（题面另有规定则服从），同一标签两行完整，字号与行距协调。
- **公式与混排**：使用真实 Unicode 字形，如 `α-SMA`、`CO₂`、`10⁻⁶ m²·s⁻¹`；不能用 `>=` 代替 `≥`。
- **长标题/删除**：优先在短语边界平衡折行，再逐像素降字号；不横向压扁。删除框覆盖整条旧注释但排除相邻图形。

## 3. 确定性位图修补

```bash
"$PY" "$SK/scripts/figfix.py" apply \
  --plan /app/work/plan.json --original /input/original.png \
  --work /app/work --out /app/output/figure.png
```

`apply` 不覆盖原图：在允许框内重建背景，以真实字体绘制精确字形，再仅写回局部像素。输出
`/app/work/render_record.json`。退出码 `0` 表示每条已通过渲染检查；`2` 表示至少有溢出、缺字或定位问题，须读 `issue` 修 plan 后重跑。优先扩大真正空白的 `draw_box`、允许合理换行或恢复字号；不得删词来消除溢出。

## 4. 强制像素审计与合同结果

```bash
"$PY" "$SK/scripts/figfix.py" audit \
  --plan /app/work/plan.json --original /input/original.png \
  --candidate /app/output/figure.png --work /app/work \
  --output-dir /app/output --case /input/case.json
```

`audit` 实测原图与候选图并写 `labels_check.json`、`result.json`。全部通过才返回 `0` 和
`all_verified:true`：候选与渲染记录哈希一致；画布不变；每条实际行文本等于给定新文本；字形在允许区内且无溢出；删除区域无残笔；**允许框外改动像素数为 0**；语言锁无冲突。返回 `2` 时结果为 `needs_review`，必须按 `issues/warnings` 修复，不得手改通过标志。

位图交付通常包括：

- `/app/output/figure.png`（实际文件名服从合同）；
- `/app/output/labels_check.json`：逐标签文本、行、字体文件、字号、框、语言、溢出和验证记录；
- `/app/output/result.json`：`case_id`、合同全部字段、`status`、`all_verified`、`pixel_invariance`、警告与限制。

字段定义和失败处置见 `references/raster_schema_and_limits.md`。

## 5. SVG 确定性路径

输入 SVG 且输出允许 SVG 时运行：

```bash
"$PY" "$SK/scripts/g04text.py" correct /input/case.json --work /app/work --out /app/output
```

脚本按元素 `id`、原文字或序号定位 `<text>`，精确替换文字；bilingual 写两行 `<text>/<tspan>`；长标签只做保守换行和字号调整；随后核对 `text_exact`、`language_version`、`layout_overflow`、`layout_overlap`、`font_floor`，并用“去除全部文字后的图形 SHA-256”验证 `non_target_unchanged`。输出 `*.corrected.svg`、`change_log.json`、`verification.json`、`report.md` 和合同对齐的 `result.json`。

SVG 路径出现 `fail/warn` 时，先修文字元素及其 `x/y/font-size/text-anchor`，不要改路径、形状或箭头。栅格-only 输入若误跑此命令，会如实得到 `partial/fallback_raster` 且不生成更新图；此时必须回到第 2–4 节，不能把该结果当完成。

## 6. 复杂背景的生成式局部路径（仅必要时）

平台实际声明图像编辑工具，且文字位于复杂纹理、交叉曲线或确定性排版无法覆盖的公式上时：

1. 仍先完成第 1–2 节，生成严格局部提示词：

   ```bash
   "$PY" "$SK/scripts/figfix.py" prompt --plan /app/work/plan.json \
     --image /input/original.png --out /app/work/image_edit_prompt.txt
   ```

2. 以原图和提示词调用工具；有 mask 时限制在标签框/排版区。要求原尺寸、原构图、目标语言和完整文字，不整图自由重绘。
3. 候选写入 `/app/work/model_attempt_N.png`，不覆盖原图或已验证版本。查看全图和每个局部放大图，逐字符核对；局部结果只叠回允许 ROI，避免后一个补丁覆盖前一个修改。
4. 最终仍尽量运行 `audit`。若生成式路径导致某些字体或像素指标无法实测，就写 `null`/限制并保留 `all_verified:false`，不得照抄确定性路径数据。

详细操作见 `references/generative_playbook.md`。

## 7. 最终闸门与答复

- [ ] 每条要求及所有指定出现处都有实际 edit；未多改、未漏改。
- [ ] 文本逐字来自输入，语言版本正确，科学符号与限定词完整。
- [ ] `apply` 与 `audit` 均返回 0，或 SVG 核对无失败；未把 `needs_review/partial` 当完成。
- [ ] 实际图片、标签核对文件和 `result.json` 均存在、非空、位于合同位置。
- [ ] 只有实测成立时才写 `all_verified:true` 或 `changed_pixels_outside_allowed=0`。
- [ ] 最终答复列出图件路径、实际修改、审计结果与剩余限制；不复述全部 JSON，不声称官方分数。

提交包只含 UTF-8 文本；运行时生成的 PNG 等结果不受此限制。包内不得写账号、密码、令牌或 API Key。

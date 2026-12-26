# 输入输出契约（input/output contract）

本包有两条确定性路径，先按实际图稿类型选择：

- **SVG**：`g04text.py correct /input/case.json --work /app/work --out /app/output`，合同发现规则见下文。
- **PNG/JPG**：`figfix.py inspect/scan/apply/audit`，使用 `/app/work/plan.json` 中的逐标签 `bbox/scan_id`、权威 `new_text` 和 `target_language`；输出 `figure.png`、`labels_check.json`、`result.json`。完整字段见 `raster_schema_and_limits.md`。

两条路径都以运行时 `case.json`、`task.md` 和 `output_contract` 为准，不自行补造科学内容。位图常见输入还包括 `original.png`、`font_rules.json`、`capability_scope.json`、可选 `terms.json`；`inspect` 负责盘点，但 Agent 必须亲自读题面和词表。

## 输入 `/input/case.json`

```json
{
  "case_id": "G04-EXAMPLE-001",
  "language": "bilingual",
  "figures": [
    {"path": "inputs/fig.svg", "format": "svg", "role": "target"}
  ],
  "edits": [
    {
      "target": "lbl-disease",
      "text": {"zh": "癌症", "en": "Cancer"},
      "notes": "spelling fix",
      "font_size": 12,
      "anchor": "start",
      "keep_on_line": true
    }
  ],
  "fonts": {"family": "sans-serif", "min_size": 6},
  "output_contract": {"required": ["case_id", "status", "figures"]}
}
```

### 字段容错映射

| 语义 | 识别到的键 |
|---|---|
| 案例 id | `case_id` / `caseId` / `id` / `name` |
| 目标语言 | `language` / `lang` / `target_language` / `output_language` |
| 图列表 | `figures` / `images` / `inputs` / `files` |
| 编辑列表 | `edits` / `corrections` / `labels` / `replacements` / `label_map` |
| 输出契约 | `output_contract` / `contract` / `outputContract` |

`edits` 既可为数组（每项含 `target` 与 `text`），也可为「标签名 → 文字」的映射；
`text` 既可为字符串（各语言通用），也可为 `{"zh":…,"en":…}` 对照表。

### 定位方式（locator）

| type | 含义 |
|---|---|
| `id` | 按 SVG 元素 `id` 精确匹配（也可写 `#id`） |
| `text` / `contains` | 按当前文字内容匹配（含子串） |
| `index` | 按文档中第 N 个 `<text>` 元素（0 起） |

若某条编辑找不到目标元素，脚本记录为 `text_exact: fail`，不静默跳过。

## 输出 `/app/output/result.json`

```json
{
  "case_id": "G04-EXAMPLE-001",
  "status": "complete | partial",
  "language": "bilingual",
  "figures": [
    {"path": "inputs/fig.svg", "output": "fig.corrected.svg", "format": "svg",
     "status": "complete", "check_summary": {"pass": 6, "fail": 0}}
  ],
  "label_checks": [{"name": "text_exact", "status": "pass", "detail": "..."}],
  "check_summary": {"total": 6, "pass": 6, "fail": 0, "warn": 0, "skipped": 0},
  "change_log": [{"edit_index": 0, "element_id": "lbl-disease",
                  "before": "Cacner", "after": "Cancer", "language": "en", "lines": ["Cancer"]}],
  "graphics_fingerprint": "<sha256>",
  "warnings": [],
  "artifacts": {"result_json": "result.json", "change_log": "change_log.json", "verification": "verification.json"},
  "uncertainty": ["..."],
  "reproducibility": {"engine": "g04text", "deterministic": true, "non_target_hash": "<sha256>"},
  "contract_alignment": {"required": 3, "satisfied": 3, "missing": []}
}
```

### `output_contract` 对齐

脚本读取 `output_contract.required`（或 `required_fields`、`fields.*.required`）逐项检查：
- 已存在的字段 → `satisfied`；
- 可由现有字段推导的常见别名（如 `id→case_id`、`lang→language`、`labels→label_checks`、
  `changes→change_log`、`outputs→artifacts`）→ 推导并记 `satisfied`；
- 无法推导的 → 以 `null` 占位并记入 `contract_alignment.missing`，**不编造数值**。

## 输出文件清单

### SVG 路径

| 文件 | 说明 |
|---|---|
| `*.corrected.svg` | 每张 SVG 输入图一份，仅文字被修改 |
| `result.json` | 主结果（含 `case_id` 与契约字段） |
| `change_log.json` | 每条编辑的前后文字、语言、定位、行数 |
| `verification.json` | 逐图核对明细与 `warnings` |
| `report.md` | 人读摘要（case/language/status/figures/warnings） |

### 位图路径

| 文件 | 说明 |
|---|---|
| `figure.png`（或合同指定路径） | 保持原画布的局部修改位图 |
| `labels_check.json` | 每条 edit 的权威文本、实际渲染行、字体文件、字号、各类框、语言、溢出、像素审计与 `verified` |
| `result.json` | `case_id`、合同根层字段、`status`、`all_verified`、`edit_method`、`pixel_invariance`、警告与限制 |
| `/app/work/render_record.json` | 本次真实渲染记录与候选哈希，供 audit 防止替换候选 |

位图 `audit` 只有实际验证全部通过才返回 0 并写 `all_verified:true`；失败返回 2、状态
`needs_review`，仍保留真实报告。`pixel_audit.changed_pixels_outside_allowed` 必须为 0 才能声明
非目标区域逐像素不变。生成式局部路径无法实测的指标写 `null`，不得复用确定性路径的数值。

# 输入输出契约（input/output contract）

本文件描述 `g04text` 脚本对运行期输入 `/input/case.json` 与输出
`/app/output/result.json` 的处理约定。平台隐藏案例的字段名可能与下列示例有出入，
脚本做了容错发现（discovery），但**科学内容以案例原文为准，脚本绝不补造**。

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

| 文件 | 说明 |
|---|---|
| `*.corrected.svg` | 每张 SVG 输入图一份，仅文字被修改 |
| `result.json` | 主结果（含 `case_id` 与契约字段） |
| `change_log.json` | 每条编辑的前后文字、语言、定位、行数 |
| `verification.json` | 逐图核对明细与 `warnings` |
| `report.md` | 人读摘要（case/language/status/figures/warnings） |

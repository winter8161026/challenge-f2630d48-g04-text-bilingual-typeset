# 示例运行报告（合成，非正式）

> 来自 `python scripts/g04text.py correct examples/minimal_case/case.json` 的实际输出，
> 仅作接口演示，不冒充平台正式案例。

## g04text run report

- case_id: G04-EXAMPLE-001
- language: bilingual
- status: complete
- edits: 2

### figures

- inputs/fig.svg -> complete

### warnings

- (none)

### 修正后的标签（来自 change_log.json）

| 元素 | 前 | 后 |
|---|---|---|
| lbl-disease | Cacner | 癌症 / Cancer |
| lbl-dose | 5 uL | 5 微升 / 5 µL |

未在编辑列表中的 `lbl-note` 以及全部图形元素保持不变（`non_target_unchanged: pass`）。

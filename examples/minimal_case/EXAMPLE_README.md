# 示例案例（合成，非正式案例）

> 本目录是一个**人工合成的最小示例**，仅用于演示 `g04text` 的调用方式与输出接口。
> 它不是平台的正式隐藏案例，不冒充正式结果。

## 内容

- `case.json`：一个双语修正案例（拼写错误 `Cacner→Cancer`、单位 `uL→µL`），
  目标语言 `bilingual`，要求 `output_contract` 含 `case_id/status/figures/label_checks`。
- `inputs/fig.svg`：含 3 个文字标签与若干图形元素的原图。

## 运行

在包根目录：

```bash
python scripts/g04text.py correct examples/minimal_case/case.json \
  --work /tmp/g04-work --out /tmp/g04-out
```

## 预期产物

- `fig.corrected.svg`：`lbl-disease` 变为「癌症 / Cancer」两行，`lbl-dose` 变为
  「5 微升 / 5 µL」两行，`lbl-note` 与全部图形保持不变；
- `result.json`：`status=complete`，`check_summary.pass=6`；
- `change_log.json`、`verification.json`、`report.md`。

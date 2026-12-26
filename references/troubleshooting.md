# 故障排查（troubleshooting）

Agent 在运行脚本后，按 `result.json` 的 `status` 与 `label_checks` 判断下一步。

## `text_exact: fail`

可能原因与处置：

1. **找不到目标元素**（`no element matched locator`）：检查 `case.json` 里的
   `target`/`id` 是否与 SVG 元素 `id` 一致；若案例用文字内容定位，确认原文字
   是否完全一致（含空白）。必要时在 `case.json` 补一个更明确的 locator 再重跑。
2. **渲染文字与给定文字不一致**：看 `detail` 里两侧字符串的差异——通常是案例
   给了多行/上下标而脚本写成了单行。核对 SKILL.md「科学符号与单位」与
   「双语」两节，按案例原文修正 `text`。

## `language_version: fail`

- 案例要求某语言，但该编辑的 `text` 缺少该语言措辞：这是**输入缺口**，不要自己
  翻译补上；在 `uncertainty` 里如实说明该语言措辞缺失。
- bilingual 要求但只给了一种语言：同上，如实标注。

## `layout_overlap` / `layout_overflow: fail`

- 按 `references/typesetting_rules.md`「修复顺序」调整文字元素的 `y`（下移）、
  换行或缩字号；只动文字元素，重跑脚本确认。

## `non_target_unchanged: fail`

- 说明脚本或 Agent 意外改了图形元素。回退到原始 SVG，重新只做文字替换。
- 若确认是 XML 序列化带来的无关差异（如命名空间前缀重排），检查脚本版本是否
  一致；正常情况该指纹必须不变。

## `font_floor: warn`

- 某标签被缩到 6px 以下：优先换行，其次保留字号并在 `uncertainty` 标注
  「该标签在可读下限下仍无法完整放置」。

## 栅格图

- 脚本对 PNG/JPG 只记 `fallback_raster`，不生成更新图：按 SKILL.md「栅格降级
  路径」用生图模型处理并逐字核对，不要装作确定性成功。

## 通用

- 运行脚本必须 `python scripts/g04text.py ...`，不要用 PowerShell 直接执行 `.py`。
- 设置 `PYTHONIOENCODING=utf-8` 以正确处理中文输出。
- 提交包内不要混入 `__pycache__`/`.pyc`（运行测试时设 `PYTHONDONTWRITEBYTECODE=1`）。

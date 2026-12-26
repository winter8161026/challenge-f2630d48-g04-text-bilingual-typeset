# g04text — 科研图片文字修正与中英双语排版 Skill

面向 Playground 题目 `challenge-f2630d48`（科研绘图 G04｜文字修正与中英双语排版）
的**可复用 Skill**。它指导 Agent 对科研图片中的文字标签做三件事：

1. **修正**：拼写错误、遗漏的科学符号、不规范的单位写法；
2. **替换**：把短标签换成案例给定的准确长标签；
3. **双语排版**：按给定的中英对照表产出中文 / 英文 / 双语版本，安排换行、字号、位置与间距。

同时保证除目标文字标签外的图形、颜色和指示关系完全不变。

## 入口

- `SKILL.md`：Agent 主入口（含合法 `name`/`description` YAML frontmatter），
  定义标准工作流、铁律、栅格降级路径与核对清单。
- `SUBMISSION.md`：提交说明（好任务 / 好作品 / 好效果三段）。
- `scripts/g04text.py`：确定性执行入口。
- `references/`：输入输出契约、文字修正规则、排版规则、验证与限制、故障排查。
- `examples/`：人工合成最小示例（明确标注非正式案例）。

## 快速开始

```bash
python scripts/g04text.py correct /input/case.json --work /app/work --out /app/output
```

本地自测（纯标准库，无需安装依赖）：

```bash
python scripts/selftest.py
```

## 设计要点

- **确定性优先**：可编辑 SVG 走确定性文字替换（精确、可复核），不依赖生图模型
  ——因为生图模型会破坏精确拼写与符号。
- **只改文字**：所有路径、形状、颜色、渐变、图例、箭头不被触碰；「非目标不变」
  由去除文字后的图形 SHA-256 前后一致证明。
- **诚实降级**：栅格图（PNG/JPG）无法确定性编辑，走 SKILL.md 的生图模型路径并
  强制逐字核对，结果如实标注 `fallback_raster`。
- **纯标准库**：仅 `xml.etree`、`hashlib`、`json`、`re` 等，Python ≥ 3.8。

## 限制

- 不自行翻译科学术语；只接受案例给定的准确文字 / 对照表。
- 文字宽度为无字体光栅化下的保守估计（见 `references/typesetting_rules.md`）。
- 本地自测 7/7 为合成样例，**不是**平台隐藏案例，也不是官方评分。
- 栅格-only 输入不会被确定性脚本改写：结果会如实为 `status=partial` / `figures[].status=fallback_raster`，并写 warnings/uncertainty；不生成更新图，需按 SKILL.md 的生图模型路径完成。

## 许可

见 `LICENSE`。

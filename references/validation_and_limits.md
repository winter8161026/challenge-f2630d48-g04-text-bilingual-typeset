# 验证与限制（validation and limits）

本文件说明脚本做了什么验证、什么是近似估计、什么是明确不处理的情况。
所有本地验证都是**合成样例**，不代表平台隐藏案例或官方分数。

## 已做的核对

| 核对项 | 方法 | 证据 |
|---|---|---|
| `text_exact` | 规范化后渲染文字 == 给定文字 | `label_checks[].detail` 含两侧字符串 |
| `language_version` | 逐编辑检查目标语言措辞存在；bilingual 检查中英两行 | 同上 |
| `layout_overflow` | 文字包围盒 vs 画布/viewBox | 计数 |
| `layout_overlap` | 文字包围盒两两相交判定 | 计数 |
| `font_floor` | 字号 ≥ 6px | 计数 |
| `non_target_unchanged` | 去文字后图形 SHA-256 前后一致 | `graphics_fingerprint` |
| `status_gate` | 任一 figure 非 `complete`（`fallback_raster`/`missing`/`unreadable`/`partial`）→ 整体 `status=partial`，写 warnings/uncertainty，不谎报完成 | `result.json` |

## 近似与依赖

- **文字宽度是估计值**：无字体光栅化，宽度按字符类表估计且偏大。真实渲染可能
  更窄；因此脚本的「无重叠」判定偏保守，但不保证在目标字体下像素级精确。
- **不依赖第三方库**：纯标准库（Python ≥3.8），`xml.etree`、`hashlib`、`json`、`re`。
- **只处理 SVG**：栅格图（PNG/JPG）确定性路径不适用，走 SKILL.md 的生图模型路径。
  对栅格-only 输入，脚本会输出 `status=partial`、`figures[].status=fallback_raster`、
  `manual_followup_required=true` 与 warnings/uncertainty，**不会生成更新图，也不会
  把空验证清单报成 complete**；必须由 Agent 按 SKILL.md 完成生图模型路径并重新核对。

## 明确不处理

- 不自行翻译科学术语；
- 不改绘图形（曲线、色阶、图例、箭头、指示线）；
- 不做 SVG → 高保真 PDF/位图导出（如需且环境有渲染器，另行处理并如实说明）；
- 不修复「文字本身写对了但科学结论错误」的语义问题。

## 本地验证结果

见 `references/validation_report.json`。当前本地自测：

- 拼写与科学符号替换（µL 单位）→ pass
- 双语两行 → pass
- 长标签换行 → pass
- 缺失语言措辞如实 fail → pass
- output_contract 字段对齐（缺项标 null 不编造）→ pass
- 栅格-only 输入 → `partial`（`fallback_raster`），没有假 complete → pass
- 没有任何可发现图稿的空 case → `partial`，没有假 complete → pass

以上 7 项为本地合成测试，**不是**平台隐藏案例，也不是官方评分。

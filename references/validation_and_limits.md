# 验证与限制（validation and limits）

本文件区分两条路径的实测能力与近似判断。所有本地验证均为合成样例，不代表平台隐藏案例或官方分数。

## SVG 路径

| 核对项 | 方法 | 证据 |
|---|---|---|
| `text_exact` | 规范化后渲染文字与给定文字比较 | `label_checks[].detail` |
| `language_version` | 检查目标语言措辞；bilingual 检查中英两行 | 同上 |
| `layout_overflow` / `layout_overlap` | 估计文字框与画布、其他文字框比较 | `verification.json` |
| `font_floor` | 字号不低于配置下限 | 同上 |
| `non_target_unchanged` | 去文字后的图形 SHA-256 前后一致 | `graphics_fingerprint` |
| `status_gate` | 缺图、不可读、栅格误跑或核对失败均为 `partial` | `result.json` |

SVG 文字宽度和重叠检测是无字体光栅化条件下的保守估计，不等于目标字体的像素级排版证明。

## 位图路径

`figfix.py apply` 用真实字体绘制权威文本并记录候选哈希；`audit` 重新读取原图、候选图和计划，核验：

- 候选与本次渲染记录一致，画布尺寸不变；
- 每条实际渲染行拼接等于 `new_text`，语言锁满足要求；
- 字形墨迹框非空、位于允许区，无溢出或缺字；
- 删除区域等于重建背景且确有旧墨变化；
- 允许框之外的 RGB 像素改动数为 0；
- 输出图片、`labels_check.json` 和 `result.json` 满足合同。

这些检查失败时退出 2，状态为 `needs_review`，不得手改 `verified`。生成式局部路径若未做真实 OCR/VLM
回读，`ocr_readback` 保持 `null`；未全验时 `all_verified:false`。

## 依赖与边界

- SVG 引擎只用 Python 标准库；位图引擎需要 Pillow 与 NumPy，Tesseract 仅作可选定位工具。
- 位图确定性背景重建适合纯色和简单线性渐变。照片、强纹理、复杂曲线/网格穿字、旋转文字需局部
  生成式修补或人工处理，纯色覆盖可能破坏下层图形。
- 复杂分式、矩阵、根式未必能用线性 Unicode 准确表达；缺字体、缺字形和透明背景需按实际环境处理。
- 不自行翻译术语，不改绘曲线、色阶、图例、箭头，不修复文字正确但科学结论错误的问题。

## 本地验证结果

v1.1.0 实际运行：

- `scripts/selftest.py`：SVG **7/7** 通过，覆盖错字与 µL、双语两行、长标签、缺失措辞、合同对齐、
  栅格误跑和空案例的诚实状态。
- `scripts/raster_selftest.py`：位图 **15/15** 通过，覆盖英文错字与相似词保护、确认词表转中文、
  双语两行、希腊字母/上下标/单位、英文与中文长标题、注释删除、中文转英文、字体与 OCR 缓存框、
  框外篡改拦截、溢出拦截、语言锁拦截、提示词及包卫生。

完整机器可读摘要见 `references/validation_report.json`。这些测试不证明隐藏案例表现，也不代表官方评分。

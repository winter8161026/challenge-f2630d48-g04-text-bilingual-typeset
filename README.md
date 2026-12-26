# g04text — 科研图片文字修正与中英双语排版 Skill

面向 Playground `challenge-f2630d48` 的可复用 Skill。按案例给定的准确文字或中英对照表修正
拼写、希腊字母、上下标与单位，制作中文、英文或双语版本，同时保持非目标图形和指示关系不变。

## 双引擎结构

| 输入 | 入口 | 实际交付与验证 |
|---|---|---|
| 可编辑 SVG | `scripts/g04text.py correct` | 修改目标 `<text>`，输出 `*.corrected.svg`；核对文字、语言、溢出、重叠、字号，并比较去文字后的图形 SHA-256 |
| PNG/JPG（常见 `original.png`） | `scripts/figfix.py inspect/scan/apply/audit` | 真实字体排字与局部像素修补，输出 `figure.png`、`labels_check.json`、`result.json`；核验逐标签文本、语言、框、溢出和框外零像素改动 |

权威文字只来自题面和术语表，OCR 仅用于定位。复杂纹理、曲线穿字或复杂公式可使用严格受限的局部
生成式路径，但未实测的指标必须留空或标为未验证。

## 入口与资源

- `SKILL.md`：Agent 执行规程、路径选择、编辑台账、审计与最终闸门。
- `scripts/g04text.py` + `scripts/g04text/`：纯标准库 SVG 引擎。
- `scripts/figfix.py`：Pillow + NumPy 位图引擎；Tesseract 可选，仅用于定位。
- `references/`：输入输出合同、SVG 规则、位图字段与限制、生成式局部编辑手册。
- `examples/`：明确标注为合成的 SVG 最小示例。
- `SOURCE_NOTICE.md`：公开参考实现及本包整合范围。

## 快速开始

SVG：

```bash
python scripts/g04text.py correct /input/case.json --work /app/work --out /app/output
```

位图：

```bash
export SK=/skills/weekly-skill
python3 "$SK/scripts/figfix.py" doctor
python3 "$SK/scripts/figfix.py" inspect --input-dir /input --work /app/work
# 读题面/规则/词表并建立 /app/work/plan.json；需要时先 scan 定位
python3 "$SK/scripts/figfix.py" apply --plan /app/work/plan.json \
  --original /input/original.png --work /app/work --out /app/output/figure.png
python3 "$SK/scripts/figfix.py" audit --plan /app/work/plan.json \
  --original /input/original.png --candidate /app/output/figure.png \
  --work /app/work --output-dir /app/output --case /input/case.json
```

实际文件名与 `result.json` 字段服从运行时 `output_contract`，不要照抄示例而覆盖合同。

## 本地自测

```bash
python scripts/selftest.py          # SVG：7 项，纯标准库
python scripts/raster_selftest.py   # 位图：15 项，需 Pillow + NumPy
```

当前版本两项套件均通过（7/7、15/15）。测试现场生成合成图并清理，不向提交包加入二进制文件；
这些结果不是平台隐藏案例或官方分数。

## 限制

- 不自行决定科学术语翻译，不删科学限定词，不改变要求的语言版本。
- SVG 的文字宽度与重叠检测仍是保守估计；位图路径使用真实字体，但受运行时字体可用性影响。
- 位图确定性背景重建适合纯色或简单渐变；照片、强纹理、复杂交叉线和旋转文字需要局部修补与视觉复核。
- 复杂分式、矩阵和扫描畸变不保证可由线性 Unicode 字形准确恢复。
- 官方历史分数只用于说明基线：attempt 172232 = 95，attempt 182258 = 93；v1.1.0 的官方分数以平台新回执为准。

## 许可与来源

本包原有 `g04text` 代码按 `LICENSE` 提供；整合的公开参考文件及其来源见 `SOURCE_NOTICE.md`，不将
参考作品的官方成绩记为本作品成绩。

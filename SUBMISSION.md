# SUBMISSION — g04text 1.1.0

本提交面向 Playground `challenge-f2630d48`（科研绘图 G04｜文字修正与中英双语排版）。

## 好任务

本 Skill 处理既有科研图稿的标签级修订：定点拼写/缩写错误、希腊字母/上下标/单位不规范、短标签替换为给定长标签，以及按已确认词表制作中文、英文或中英双语版本。典型输入为 SVG 或 PNG/JPG 原图、`case.json`、`task.md`、准确替换文字、字体规则、目标语言和 `output_contract`；位图案例还可能提供 `capability_scope.json`、`font_rules.json` 与 `terms.json`。

期望产出是实际更新的图、逐标签核对结果，以及根层含 `case_id` 和全部合同字段的 `result.json`。明确不自行决定术语翻译，不删科学限定语，不因中文指令把英文图稿翻译成中文，不重画曲线、配色、箭头或指示关系。

这一任务需要可执行流程，因为生图模型容易写错文字、符号和语言版本，整图重绘还会改变非目标结构；仅给排版建议无法保证交付。把权威文字、语言锁、局部定位、真实字体排字和非目标不变性变成机器核验，可以直接约束最终图稿。

## 好作品

v1.1.0 保留原有 SVG 引擎，并整合公开 `scientific-figure-text-surgeon` 的位图工作流，形成按输入类型选择的双引擎结构。公开来源和整合文件见 `SOURCE_NOTICE.md`，参考作品的分数不记为本作品成绩。

### SVG 路径

`python scripts/g04text.py correct /input/case.json --work /app/work --out /app/output`

脚本按元素 id、原文字或序号定位 `<text>`，精确替换 Unicode 文本；bilingual 写两行 `<text>/<tspan>`；长标签保守换行或调整字号；输出 `*.corrected.svg`、`change_log.json`、`verification.json`、`report.md` 和合同对齐的 `result.json`。`text_exact`、`language_version`、溢出、重叠、字号逐项核对，非目标图形通过去文字后的 SHA-256 前后一致验证。

### 位图路径

`scripts/figfix.py` 提供 `doctor/inspect/scan/apply/audit/prompt`：

1. **输入与语言锁**：读完整题面、合同、字体规则和词表，确定 `en|zh|bilingual`，只使用确认文字。
2. **定位与台账**：OCR 只给 `Lxxx/Wxxx` 框；也可用视觉/手动紧框。每条 edit 记录旧串、新串、动作、字体、字号、允许排版区、保护项和未翻译项。
3. **确定性修补**：`apply` 在允许区重建局部背景，以真实 Latin/CJK/符号字体渲染，执行平衡折行与字号搜索，仅写回局部像素。
4. **独立审计**：`audit` 比较原图和候选图，核对实际行文本、语言、框、溢出、删除、候选哈希及框外像素；通过才写 `all_verified:true`，否则返回 2 并保留 `needs_review`。
5. **复杂局部**：照片、纹理、曲线穿字或复杂公式可使用 `prompt` 生成严格局部编辑指令；模型结果仍需放大逐字回读，未实测指标写 `null`，不能照抄确定性审计结果。

位图交付 `figure.png`、`labels_check.json` 和 `result.json`；具体路径服从合同。详细字段见 `references/raster_schema_and_limits.md`，生成式边界见 `references/generative_playbook.md`。

## 好效果

本地实际执行了两套合成测试：

- SVG `scripts/selftest.py` **7/7**：错字和 µL、双语两行、长标签、缺失语言措辞、合同字段、栅格误跑及空案例的诚实状态。
- 位图 `scripts/raster_selftest.py` **15/15**：英文错字与相似词保护、确认词表转中文、双语两行、希腊字母/上下标/单位、中英文长标题、注释删除、中文转英文、字体覆盖、OCR 缓存框、像素篡改/溢出/语言锁负向拦截、提示词及包卫生。
- 最小 SVG 示例重新运行：`status=complete`，**8/8** 核对通过，输出 `fig.corrected.svg`。

位图自测实际生成并修改合成 PNG，验证允许框外像素零改动；负向测试确认框外篡改、无法放下的长文本和语言冲突会被拦截。测试环境为 Python 3.12.14、Pillow 12.3.0、NumPy 2.5.3。

本作品自己的官方历史为 attempt **172232 = 95**、**182258 = 93**。v1.1.0 尚未获得官方分数，上述本地计数不是平台成绩。参考公开目录的 100 分记录仅说明设计来源，不能转移给本包。

限制：SVG 排版仍是估计；位图背景重建主要适合纯色/简单渐变，复杂纹理、交叉图形、旋转文字和复杂公式可能失败；运行时字体决定部分符号可用性；本轮未调用在线生图模型，也未在隐藏案例上实测。

## 文件类型与凭证

提交包仅含 UTF-8 文本，无 PNG/PDF 等二进制或预生成答案；自测现场生成合成图并清理。包内不含账号、密码、令牌或 API Key。`GITHUB_URL.txt` 指向本作品公开仓库。

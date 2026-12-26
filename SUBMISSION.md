# SUBMISSION

本提交面向 Playground 题目 `challenge-f2630d48`（科研绘图 G04｜文字修正与中英双语排版）。

## 好任务

**面向哪类任务。** 科研图片的文字标签常有三类问题：①拼写错误、科学符号遗漏、
单位写法不规范（如 `Cacner`、`uL` 应为 `µL`）；②短标签需替换为案例给定的准确长标签；
③需要产出中文 / 英文 / 中英双语版本。本题要求把「核对文字与符号、安排换行与字号、
调整文字位置」整理成 AI 可遵循的步骤，使修改后的文字准确、完整、易读，同时保留
原有图形和逻辑关系。

**典型输入。** 原图（可编辑 SVG，或栅格图 PNG/JPG）、目标标签及其位置/对应对象说明、
准确的替换文字或已确认的中英对照表、字体要求、目标语言版本、`output_contract`。

**期望产出。** 更新后的图（仅要求语言版本）、逐标签核对结果、满足 `output_contract`
的 `result.json`。

**明确不处理。** 不自行翻译科学术语；不为了缩短而删科学限定语；不因提示词语言
擅自改动要求保持的语言版本；不改绘曲线、色阶、图例、箭头等图形；不做 SVG→
高保真 PDF/位图的确定性导出（如需且环境有渲染器则另行处理并如实说明）。

**为什么值得做。** 文字精度是本题可客观核验的核心，而生图模型恰好在此处最不可靠
（拼写、符号、单位常被写错）；用确定性矢量编辑处理文字、用「去除文字后的图形指纹」
证明非目标不变，能把「改对没有」变成可复核的判定，而不是「看起来像」的主观感受。

## 好作品

**整体分工。** 入口 `SKILL.md` 定义工作流与铁律；`scripts/g04text.py` 与
`scripts/g04text/` 是确定性执行引擎；`references/` 说明契约与规则；
`examples/` 提供合成最小示例；`scripts/selftest.py` 做本地自测。

**主要步骤（SVG 确定性路径）。**

1. **读题**：解析 `/input/case.json`（字段名容错），得到 case_id、语言版本、图列表、
   编辑列表（定位方式 + 准确文字/对照表）、字体要求与 `output_contract`。
2. **先取证**：对「去除全部文字后的图形」做 SHA-256 指纹，作为非目标不变的基线。
3. **精确替换**：按 locator 定位目标 `<text>`，只改该元素——替换文字（含 µ、×、Δ、°、
   上下标数字等 Unicode 符号）；bilingual 写两行 `<text>`+`<tspan>`。
4. **保守排版**：长标签超画布宽时先缩字号（下限 6px）、必要时换行；只动文字元素的
   `x/y/font-size/text-anchor`，不动图形。
5. **逐项核对**：`text_exact`（渲染文字逐字等于给定文字）、`language_version`、
   `layout_overflow`、`layout_overlap`、`font_floor`、`non_target_unchanged`
   （图形指纹前后一致）。
6. **写结果**：输出 `*.corrected.svg`、`result.json`（`case_id` + `output_contract`
   全字段，缺项标 `null` 不编造）、`change_log.json`、`verification.json`、`report.md`。

**栅格降级路径。** PNG/JPG 无法确定性编辑：按 `SKILL.md` 用生图模型重绘文字区域，
并**强制**逐字核对（拼写/符号/单位/语言版本/无遮挡），结果标注 `fallback_raster`
并写入 `uncertainty`，不冒充确定性成功。

**如何调用并复用。** `python scripts/g04text.py correct /input/case.json --work
/app/work --out /app/output`；新案例只需换 `case.json` 与图文件，脚本对字段名和
locator 形式做容错发现，不改动科学措辞。

## 好效果

**验证过什么。** 用合成样例跑了 `scripts/selftest.py`，7/7 通过：拼写与科学符号替换
（`uL→µL`）、双语两行、长标签换行、缺失语言措辞如实 fail、`output_contract` 字段对齐
（缺项标 null 不编造）、栅格-only 输入如实 `partial`（不谎报 complete）、无图可处理时如实 `partial`。最小示例 `examples/minimal_case/` 端到端运行
`status=complete`，8/8 核对通过，非目标图形指纹不变。

**方法。** 合成 SVG 由脚本内嵌构造，逐项断言输出 SVG 的文字内容、核对状态与指纹；
`non_target_unchanged` 用去除文字后的图形哈希比对，不依赖视觉目测。

**仍会失败或有限制。** ①文字宽度是无字体光栅化下的保守估计，真实字体下可能更窄，
因此「无重叠」判定偏保守、非像素级精确；②栅格图路径依赖生图模型，精度不如确定性
SVG；栅格-only 输入不会被确定性脚本改写——脚本返回整体 `status=partial`、`figures[].status=fallback_raster`，并写入 warnings/uncertainty，不生成更新后的图片，必须按 SKILL.md 完成生图模型路径并重新核对；③未取得平台隐藏案例与白板，无法声称对隐藏案例的表现，也不声称官方分数。
以上均已写入 `NOTICE.md` 与 `references/validation_and_limits.md`。

## 文件类型与凭证

提交包只含文本类文件（.md/.txt/.json/.yaml/.toml/.csv/.tex/.py/.sh/.js/.html/.css/.svg/LICENSE），
无二进制文档；任何文件均不写入账号、密码、令牌或 API Key。

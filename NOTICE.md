# NOTICE

- 本包是 Playground `challenge-f2630d48`（科研绘图 G04｜文字修正与中英双语排版）的参赛 Skill，仅含 UTF-8 文本，不含账号、密码、令牌或 API Key。
- 原有 `g04text` SVG 引擎依据根目录 `LICENSE` 提供。v1.1.0 整合的 `scripts/figfix.py`、位图自测和两份位图参考文档来自公开 `scientific-figure-text-surgeon` 实现，具体来源与改动见 `SOURCE_NOTICE.md`；这些文件不冒充本包原创。
- `references/validation_report.json` 中的 7/7、15/15 等数字均为本地合成测试结果，不是平台隐藏案例的官方评分。官方历史：attempt 172232 = 95，attempt 182258 = 93；v1.1.0 的分数以新平台回执为准。
- `examples/` 是人工合成材料，仅演示 SVG 接口，不是正式案例。位图自测在运行时生成合成图并清理，提交包不含图像二进制。
- SVG 文字宽度与重叠检测为近似；位图路径实测局部像素，但复杂纹理、曲线穿字、旋转文字、复杂公式和字体缺失仍可能失败，必须如实保留限制。
- 本包不包含平台隐藏案例、白板或预生成答案；运行时按案例输入现场生成结果。
